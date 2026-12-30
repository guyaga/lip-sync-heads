"""Step 1: when is every single sound said? Voice separation, then forced alignment of the words -> build/timing.json"""
import json, os, random, re
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, resample_poly, sosfiltfilt
from common import FPS, MODELS, die, ffmpeg, project, save_json

SR = 16000


def read_lyrics(path):
    """One line per phrase. "shown text || how it sounds" gives a pronunciation for languages the reader gets wrong (Hebrew and Arabic have no written vowels)."""
    if not Path(path).exists(): die(f'{path} is missing. Write the words there, one phrase per line.')
    L = [l.strip() for l in Path(path).read_text(encoding='utf8').splitlines() if l.strip() and not re.fullmatch(r'\[.*\]', l.strip())]
    return [(l.split('||')[0].strip(), l.split('||')[-1].strip(), '||' in l) for l in L]


def separate(path):
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    x, sr = sf.read(path, dtype='float32', always_2d=True); x = np.repeat(x, 2, 1) if x.shape[1] == 1 else x[:, :2]
    random.seed(0); torch.manual_seed(0); torch.set_num_threads(max(1, (os.cpu_count() or 4) - 2)); m = get_model('htdemucs'); m.eval(); w = torch.tensor(x.T); r = w.mean(0); n = (w - r.mean()) / (r.std() + 1e-8)
    with torch.no_grad(): s = apply_model(m, n[None], device='cpu', split=True, overlap=.25)[0] * r.std() + r.mean()
    return s[m.sources.index('vocals')].mean(0).numpy(), s[m.sources.index('drums')].mean(0).numpy(), sr


def logits(v16):
    import onnxruntime as ort
    o = ort.SessionOptions(); o.intra_op_num_threads = max(1, (os.cpu_count() or 4) - 2); S = ort.InferenceSession(str(MODELS / 'phonemes.onnx'), o, providers=['CPUExecutionProvider']); i = S.get_inputs()[0]; dt = np.float16 if '16' in i.type else np.float32
    a = (v16 - v16.mean()) / (v16.std() + 1e-7); hop = 320; C, P = 20 * SR, 2 * SR; out = []                  # 20 s windows with 2 s of context, so long songs fit in memory
    for s in range(0, len(a), C):
        lo, hi = max(0, s - P), min(len(a), s + C + P); seg = a[lo:hi]
        if len(seg) < 800: break
        L = S.run(None, {i.name: seg[None].astype(dt)})[0][0].astype(np.float32); k0 = (s - lo) // hop; out.append(L[k0:k0 + (min(len(a), s + C) - s) // hop if hi < len(a) else None])
    return np.concatenate(out), hop / SR


SIMPLE = {'sh': 'ʃ', 'ch': 'tʃ', 'kh': 'x', 'zh': 'ʒ', 'th': 'θ', 'ts': 'ts', 'tz': 'ts', 'ng': 'ŋ', 'ph': 'f', 'oo': 'uː', 'ee': 'iː', 'aa': 'aː', 'ay': 'aɪ', 'ai': 'aɪ', 'ey': 'eɪ', 'ei': 'eɪ', 'oy': 'ɔɪ', 'oi': 'ɔɪ', 'au': 'aʊ', 'a': 'a', 'e': 'ɛ', 'i': 'i', 'o': 'o', 'u': 'u', 'c': 'k', 'q': 'k', 'g': 'ɡ', 'j': 'dʒ', 'r': 'ʁ', 'y': 'j', 'x': 'k s', **{c: c for c in 'bdfhklmnpstvwz'}}


def simple(word):
    """Plain phonetic spelling, every letter always the same sound: shalom, khaverim, matzav."""
    w, o = re.sub(r'[^a-z]', '', word.lower()), []
    while w: k = w[:2] if w[:2] in SIMPLE else w[0]; o += SIMPLE[k].split(); w = w[len(k):]
    return ' '.join(o)


def phonemes(lines, lang, say_lang, vocab):
    import espeakng_loader
    from phonemizer.backend.espeak.wrapper import EspeakWrapper as E
    E.set_library(espeakng_loader.get_library_path()); E.set_data_path(espeakng_loader.get_data_path())
    from phonemizer import phonemize
    from phonemizer.separator import Separator
    seq, words = [], []
    for li, (_, say, custom) in enumerate(lines):
        base = len(words); ww = say.split(); words += [dict(line=li, w=w) for w in ww]
        for wi, x in enumerate([simple(w) for w in ww] if custom and say_lang == 'simple' else phonemize([say], language=say_lang if custom else lang, backend='espeak', separator=Separator(phone=' ', word='|'), strip=True)[0].split('|')):
            for p in re.sub(r'\([a-z-]+\)', '', x).split():
                for q in ([p] if p in vocab else [c for c in p if c in vocab]): seq.append((q, min(base + wi, len(words) - 1)))
    return seq, words


def align(lp, ids, blank):
    """Best path through the words in order. Whatever comes before the first and after the last sound is free, so an intro or an outro does no harm."""
    S = np.array([blank] + [i for x in ids for i in (x, blank)]); n = len(S); T = len(lp); D = np.full(n, -1e9); B = np.zeros((T, n), np.int8); best = (-1e18, 0); bad = np.r_[True, True, S[2:] == S[:-2]] | (S == blank)
    for t in range(T):
        c0 = D; c1 = np.r_[-1e9, D[:-1]]; c2 = np.r_[-1e9, -1e9, D[:-2]].copy(); c2[bad] = -1e9; C = np.stack([c0, c1, c2]); B[t] = C.argmax(0); D = C.max(0) + lp[t, S]; D[0] = 0.
        if D[1] < lp[t, S[1]]: D[1] = lp[t, S[1]]; B[t, 1] = 1
        if D[-2] > best[0]: best = (D[-2], t)
    j, t = n - 2, best[1]; path = np.full(T, -1)
    while t >= 0 and j > 0: path[t] = j; j -= int(B[t, j]); t -= 1
    return path


def tempo(drums, sr):
    """Beats per minute from the drums. A coarse comb finds the neighbourhood; then the pattern is matched against itself many beats later, which pins the value down far more exactly."""
    n = round(sr / 200); q = sr / n; e = np.sqrt(np.convolve(drums[:len(drums) // n * n].reshape(-1, n).astype(np.float64) ** 2 @ np.ones(n) / n, np.ones(3) / 3, 'same'))
    if e.max() < .02: return None
    on = np.maximum(0, np.diff(np.log(e + .02 * e.max()), prepend=0)); on[:6] = 0; on = np.convolve(on, np.hanning(7), 'same'); on -= on.mean(); m = 2 * len(on); F = np.fft.rfft(on, m); ac = np.fft.irfft(F * np.conj(F), m)[:len(on)]; ac /= np.maximum(len(on) - np.arange(len(on)), 1); at = lambda lag: np.interp(lag, np.arange(len(ac)), ac)
    near = lambda b, ks: float(np.mean([at(k * 60 * q / b) for k in ks if k * 60 * q / b < .75 * len(on)] or [0])); B = np.arange(70, 160, .25); sc = [near(x, (1, 2, 4, 8)) for x in B]; b = float(B[int(np.argmax(sc))]); b = b / 2 if b >= 140 and near(b / 2, (1, 2, 4, 8)) > .8 * max(sc) else b; far = [k for k in (4, 8, 12, 16, 20, 24, 28, 32) if k * 60 * q / b < .7 * len(on)] or [4]; C = np.arange(b - 1, b + 1, .02); S = np.array([near(x, far) for x in C]); best = float(C[S.argmax()]); r = round(best)
    return float(r) if abs(best - r) < .06 else round(best, 2)      # within the measuring error of a whole number


def main():
    P = project(); lines = read_lyrics(P['lyrics']); Path('build').mkdir(exist_ok=True); ffmpeg('-i', P['audio'], '-vn', '-ar', 44100, 'build/source.wav')
    if P.get('music', True): print('separating the voice from the music', flush=True); v, dr, sr = separate('build/source.wav')
    else: x, sr = sf.read('build/source.wav', dtype='float32', always_2d=True); v, dr = x.mean(1), None
    v = resample_poly(v, 160, 441).astype(np.float32); sf.write('build/voice16.wav', v, SR); print('finding every sound', flush=True); L, T = logits(v)
    vocab = json.loads((MODELS / 'phoneme_vocab.json').read_text(encoding='utf8')); M = L.max(1, keepdims=True); lp = L - M - np.log(np.exp(L - M).sum(1, keepdims=True)); lo, hi = (P.get('search') or [0, 1e9]); a = int(lo / T); b = min(len(lp), int(hi / T) + 1)
    seq, words = phonemes(lines, P.get('language', 'en-us'), P.get('say_language', 'simple'), vocab)
    if not seq: die('no sounds could be read from the lyrics.')
    ids = [vocab[p] for p, _ in seq]; path = align(lp[a:b], ids, vocab['<pad>']); R = []
    for k, (p, w) in enumerate(seq):
        f = np.flatnonzero(path == 2 * k + 1)
        if len(f): f = f + a; R.append(dict(p=p, w=w, t=float((f.mean() + .5) * T), conf=float(np.exp(lp[f, ids[k]].max()))))
    env = np.sqrt(np.convolve(sosfiltfilt(butter(4, [300, 5000], 'band', fs=SR, output='sos'), v) ** 2, np.ones(240) / 240, 'same'))
    for r in R:                                                         # P and B belong on the quietest instant beside their spike: that is when the lips are shut
        if r['p'][0] in 'pb': i0, i1 = max(0, int((r['t'] - .085) * SR)), int((r['t'] + .02) * SR); r['t'] = (i0 + int(env[i0:i1].argmin())) / SR
    for x, y in zip(R, R[1:]): y['t'] = max(y['t'], x['t'] + .025)
    line = lambda r: words[r['w']]['line']; first, last = R[0]['t'], R[-1]['t']; bpm = P.get('bpm') or (tempo(dr, sr) if dr is not None else None); start = P.get('start'); end = P.get('end')
    lev = lambda t: float(env[max(0, int((t - .012) * SR)):int((t + .012) * SR) + 1].mean()) if 0 <= t * SR < len(env) else 0.
    if start is None: start = float(min(np.arange(max(0, first - .20), max(.01, first - .05), .01), key=lambda t: (round(lev(t), 3), -t)))        # quiet, and as late as possible
    if end is None:
        if P.get('loop') and bpm: bar = 240 / bpm; end = start + max(1, round((last - start + .1) / bar)) * bar        # whole bars, so the beat carries on when the reel repeats
        else: end = min(len(v) / SR, last + (.30 if P.get('loop') else .55))
    N = round((end - start) * FPS); end = start + N / FPS; x, sr = sf.read('build/source.wav', always_2d=True); x = np.repeat(x, 2, 1) if x.shape[1] == 1 else x[:, :2]; i = int(start * sr); c = x[i:i + int(round(N / FPS * sr))].copy(); r = int(.006 * sr); w = np.linspace(0, 1, r)[:, None]; c[:r] *= w; c[-r:] *= w[::-1]; sf.write('build/cut.wav', c, sr)
    cuts = []
    for li in range(1, len(lines)):
        p = [r['t'] for r in R if line(r) < li]; q = [r['t'] for r in R if line(r) == li]
        if p and q:
            wide = q[0] - p[-1] > .6; want = p[-1] + .55 * (q[0] - p[-1]) if wide else q[0] - .08             # in a real pause, cut early enough to see the next face react
            g = np.arange(p[-1] + .22, q[0] - .10, .01) if wide else np.arange(max(p[-1] + .02, q[0] - .30), max(p[-1] + .03, q[0] - .03), .01); cuts.append(round(float(min(g, key=lambda t: (round(lev(t), 2 if wide else 3), abs(t - want))) - start), 3))
        else: cuts.append(None)
    h = SR // FPS; loud = [float(np.sqrt(np.mean(v[max(0, int((start + f / FPS) * SR - h)):int((start + f / FPS) * SR + h)] ** 2) + 1e-12)) for f in range(N)]
    for r in R: r['t'] = round(r['t'] - start, 3); r['conf'] = round(r['conf'], 3)
    save_json('build/timing.json', dict(start=round(start, 3), end=round(end, 3), frames=N, bpm=bpm, lines=[l[0] for l in lines], cuts=cuts, sounds=R, words=words, loud=loud))
    print(f'section used: {start:.2f} to {end:.2f} s ({N / FPS:.2f} s), tempo {bpm or "none"}'); weak = 0
    for li, l in enumerate(lines): q = [r for r in R if line(r) == li]; c = np.mean([r['conf'] for r in q]) if q else 0; weak += c < .15; print(f"  line {li + 1}: {q[0]['t'] if q else 0:6.2f} to {q[-1]['t'] if q else 0:6.2f} s  match {c:.2f} {'<- LOW, check the words' if c < .15 else ''}  {l[0]}")
    out = [r for r in R if r['t'] > N / FPS + .05 or r['t'] < -.05]
    if out: print(f'WARNING: {len(out)} sounds fall outside the section; set "start" and "end" in project.json.')
    if weak: print('WARNING: a low match means the words sung are not the words written, or the section is wrong. Fix that first: nothing later can repair it.')
    if P.get('loop'): print(f'voice level at the loop point: {max(lev(start), lev(end)):.4f} (under 0.01 is a clean cut)')
