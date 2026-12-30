"""Step 2: sound timings -> a performance for each head (mouth, expressions, nods, looks, blinks) -> build/headN.npz and build/heads.json, then a check of the lips."""
import hashlib, re
from pathlib import Path
import numpy as np, soundfile as sf
import mouth as M, rig as R
from common import FPS, die, load_json, project, save_json

ft = lambda f: (f + .5) / FPS
SM = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))
OPEN = {'A', 'AE', 'E', 'UH', 'O'}
SPECIAL = {'ɑːɹ': [('A', 1), ('R', .8)], 'ɔːɹ': [('O', 1), ('R', .8)], 'oːɹ': [('O', 1), ('R', .8)], 'ɛɹ': [('E', 1), ('R', .7)], 'ɪɹ': [('I', .7), ('R', .7)], 'ʊɹ': [('U', .7), ('R', .7)], 'eɪ': [('E', 1), ('I', .9)], 'aɪ': [('A', .95), ('I', .85)], 'ai': [('A', .95), ('I', .85)], 'aʊ': [('A', 1), ('U', .85)], 'au': [('A', 1), ('U', .85)], 'oʊ': [('O', 1), ('U', .9)], 'əʊ': [('UH', .9), ('U', .9)], 'ɔɪ': [('O', 1), ('I', .85)], 'ɔø': [('O', 1), ('I', .8)], 'eʊ': [('E', 1), ('U', .85)], 'əl': [('L', .7)], 'pf': [('F', 1)], 'ts': [('S', .8)], 'dz': [('S', .75)]}
SOUND = {}
for names, step in (('p b m', ('M', 1)), ('f v ʋ', ('F', 1)), ('a ɑ ɒ ɐ̃ ä', ('A', 1)), ('æ', ('AE', 1)), ('e ɛ', ('E', 1)), ('ʌ ɜ', ('UH', .95)), ('ɐ', ('UH', .75)), ('ə ɘ', ('UH', .6)), ('i', ('I', 1)), ('ɪ ɨ ᵻ', ('I', .75)), ('o ɔ', ('O', 1)), ('ø œ', ('O', .9)), ('u ɯ', ('U', 1)), ('y', ('U', .95)), ('ʊ ʏ', ('U', .75)), ('w ɥ', ('U', .95)), ('ɹ ɚ ɻ', ('R', .8)), ('ʃ ʒ tʃ dʒ ɕ ʑ tɕ dʑ ʂ ʐ', ('CH', .92)),
                    ('s z', ('S', .78)), ('t d n ɖ ʈ ɳ', ('D', .5)), ('ɾ r', ('D', .45)), ('l ɫ ʎ ɭ', ('L', .65)), ('ð θ', ('TH', .8)), ('β', ('M', .6)), ('k ɡ g ŋ x ɣ χ ʁ q ɲ ʝ ç c ɟ', ('K', .4)), ('j', ('I', .6)), ('h ɦ ʔ ħ ʕ', None)):
    for n in names.split(): SOUND[n] = [step] if step else []


def steps(p):
    if p in SPECIAL: return SPECIAL[p]
    q = re.sub(r'[ːˑʲʰˤ̩̯̪̞̝̃̊\^\[\.0-9"]', '', p)
    return SPECIAL.get(q) or SOUND.get(q) or (SOUND.get(q[0]) if q else None) or ([('K', .3)] if q not in SOUND else [])


REST = M.SH['REST']; EASY = REST + .35 * (M.SH['UH'] - REST)


def keys(sounds):
    """(time, shape, pull 0..1, kind). Lip and teeth contacts are placed exactly on a frame, because at 24 fps a P that falls between two frames would simply not be seen."""
    K = []
    for i, s in enumerate(sounds):
        t = s['t']; nx = sounds[i + 1]['t'] if i + 1 < len(sounds) else t + .16; end = min(nx, t + .34); st = steps(s['p']); shut = bool(st) and st[0] == ('M', 1); teeth = bool(st) and st[0] == ('F', 1); k = .55 if s['conf'] < .02 else 1.
        if shut or teeth:
            f = round(t * FPS - .5); K.append((ft(f), st[0][0], 1., 'shut' if shut else 'teeth'))
            if s['p'] == 'm' and nx - t > .10: K.append((ft(f + 1), 'M', 1., 'shut'))
        elif len(st) == 1:
            n, a = st[0]; kind = 'open' if n in OPEN else ''; K.append((t, n, a * k, kind))
            if end - t > .15 and a > .7: K.append((end - .06, n, a * k * .92, kind))
        elif st: K += [(t + .015, st[0][0], st[0][1] * k, 'open'), (max(t + .06, end - .055), st[1][0], st[1][1] * k, '')]
        if nx - t > .3: K.append((end + .02 if st else t + .1, 'EASY', .9, ''))
        if nx - t > .8: K += [(end + .22, 'REST', .95, ''), (nx - .16, 'REST', .95, '')]
    return sorted(K, key=lambda q: q[0])


def mouth_track(K, n, loud, loop):
    """Blend the keys. Weak sounds only bend the line between their strong neighbours, so fast talk stays fluid while strong shapes are always reached."""
    get = lambda q: EASY if q[1] == 'EASY' else REST + (M.SH[q[1]] - REST) * (np.clip(.62 + .48 * loud(q[0]), .72, 1.15) if q[3] == 'open' else 1.)
    if not loop: K = [(min(0, K[0][0] - .3), 'REST', 1., '')] + K + [(max(n / FPS, K[-1][0] + .25), 'REST', 1., '')]
    P = np.stack([get(q) for q in K]); t = np.array([q[0] for q in K]); a = np.array([q[2] for q in K]); s = np.flatnonzero(a >= .85); base = np.stack([np.interp(t, t[s], P[s][:, j]) for j in range(383)], 1); P = a[:, None] * P + (1 - a[:, None]) * base; o = np.zeros((n, 383), np.float32)
    for f in range(n): x = ft(f); i = int(np.clip(np.searchsorted(t, x) - 1, 0, len(t) - 2)); u = SM((x - t[i]) / max(1e-3, t[i + 1] - t[i])); o[f] = P[i] * (1 - u) + P[i + 1] * u
    for q in K:                                                         # a contact always owns its own frame
        f = round(q[0] * FPS - .5)
        if q[3] in ('shut', 'teeth') and (0 <= f < n or loop): o[f % n] = M.SH[q[1]]
    return o


CLOSE = M.solve([(M.mean(M.PU[M.near(x)], 1)[0] - M.mean(M.PL[M.near(x)], 1)[0], -1., 3.) for x in (-15, -10, -5, 0, 5, 10, 15)] + [(M.mean(M.LT, 1)[0], 0, 1.)], M.LF)      # one millimetre of extra lip closing
def gap(idn, E): g = (M.T[M.PU, 1] - M.T[M.PL, 1])[None] + (E @ (M.EB[:, M.PU, 1] - M.EB[:, M.PL, 1])) + (idn @ (R.IB[:, M.PU, 1] - R.IB[:, M.PL, 1])) * 1000; c = M.near(0, 11); return g[:, c].max(1), g[:, c].mean(1)


NAMES = dict(calm='a calm, open look', warm='a warm, friendly look', scowl='a light scowl', raised='raised brows', smug='a smug look with one brow up', worried='worried, raised inner brows', sad='a sad look with raised inner brows', grin='a small grin in the cheeks and eyes', wild='wide eyes and high brows')
ANCESTRY = dict(middle_eastern=0, asian=1, white=2, black=3)
COLORS = ['1F4BFF', 'FF6A13', '00A86B', 'FF2E93', 'FFC400', '7A2BFF', 'E8262A', '00B8D9']
srgb = lambda h: tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4))


def plan(P, T):
    """Which frames belong to which head: list of (head index, [(start frame, end frame), ...])"""
    nl, N = len(T['lines']), T['frames']; ed = [0] + [round(c * FPS) if c else None for c in T['cuts']] + [N]
    for i in range(1, nl): ed[i] = ed[i] if ed[i] is not None else ed[i - 1]
    used = [l for h in P['heads'] for l in h['lines']]
    if sorted(used) != list(range(1, nl + 1)): die(f'"heads" in project.json must use every line from 1 to {nl} exactly once; they use {sorted(used)}.')
    out = []
    for h in P['heads']:
        L = h['lines']; runs = [[L[0], L[0]]]
        for l in L[1:]:
            if l == runs[-1][1] + 1 or (P.get('loop') and runs[-1][1] == nl and l == 1): runs[-1][1] = l
            else: runs.append([l, l])
        out.append([(ed[a - 1], ed[b] if b >= a else N + ed[b]) for a, b in runs])
    return out


def main():
    P = project(); T = load_json('build/timing.json', 'heads.py listen'); N = T['frames']; loop = bool(P.get('loop')); LO = np.array(T['loud']); ref = np.quantile(LO, .8) + 1e-9; loud = lambda t: float(np.interp(t * FPS, np.arange(len(LO)), LO)) / ref
    K = keys(T['sounds']); track = mouth_track(K, N, loud, loop); energy = float(P.get('energy', 1.)); shut = [q[0] for q in K if q[3] == 'shut']; A, sr = sf.read('build/cut.wav', always_2d=True); H = []; k = 0
    beat = 60 / T['bpm'] if T.get('bpm') and P.get('nod', 'beat') == 'beat' else None
    if beat and loop: beat = N / FPS / max(1, round(N / FPS / beat))
    if beat is None:                                                    # speech: nod on the loud words instead of on a beat
        pk = [f for f in range(2, N - 2) if LO[f] > 1.05 * ref and LO[f] == LO[max(0, f - 7):f + 8].max()]
    for c, (h, runs) in enumerate(zip(P['heads'], plan(P, T)), 1):
        allm = h.get('moods') or ['raised', 'smug', 'grin']; bad = [m for m in allm if m not in M.MOOD]
        if bad: die(f'unknown mood {bad}; choose from {", ".join(NAMES)}')
        for ri, (a, b) in enumerate(runs):
            ms = [m for i, m in enumerate(allm) if i * len(runs) // max(len(allm), len(runs)) == ri] if len(runs) > 1 else allm; ms = ms or [allm[ri % len(allm)]]      # someone who comes back carries on through the list
            k += 1; part = b - a; n = max(4 * FPS, int(np.ceil(part / FPS)) * FPS); raw = a + np.arange(n); idx = raw % N if loop else np.minimum(raw, N - 1); live = np.ones(n) if loop else (raw < N).astype(float); t = np.arange(n) / FPS; tt = (raw + .5) / FPS; rng = np.random.default_rng((k if len(runs) == 1 else c * 100 + ri) * 7 + int(P.get('seed', 0)))
            fc = h.get('face', {}); idn = R.identity(bool(fc.get('female')), ANCESTRY[fc.get('ancestry', 'white')], int(fc.get('seed', c)), float(fc.get('strength', 1.))); E = track[idx].copy()
            if not loop and n > N - a: w = SM((raw - N + 1) / 5.); E = E * (1 - w[:, None]) + REST * w[:, None]
            E += np.clip(gap(idn, REST[None])[1][0] + .5, -1.5, 2.5) * CLOSE           # every face has its own lips, and they too must meet
            seg = part / FPS / len(ms); marks = [(round(i * seg, 2), m) for i, m in enumerate(ms)]
            for i, (s, m) in enumerate(marks): w = SM((t - s + .12) / .24) * (1 - SM((t - s - seg + .12) / .24) if i < len(ms) - 1 else 1); E += (w * (.85 + .3 * np.clip(LO[idx] / ref, 0, 1) * live))[:, None] * M.MOOD[m] * 1.5 * float(P.get('expression', 1.))
            ey = np.r_[M.EL, M.ER]; bl = [seg * (i + 1) - .04 for i in range(0, len(ms), 2)]
            while bl[-1] + 2.6 < n / FPS: bl.append(bl[-1] + 2.6)
            bl = [x if abs(x - part / FPS) > .3 else part / FPS - .45 for x in bl]                 # never cut away on closed eyes
            for x in bl: w = np.clip(1 - np.abs((t - x) / .085), 0, 1)[:, None] ** .6; E[:, ey] = E[:, ey] * (1 - w) + w * M.BLINK[ey]
            ph = rng.uniform(0, 6.28, 4); sg = 1 if c % 2 else -1; bt = beat or .7; tb = tt / bt
            if beat: u = tb % 1; nod = .088 * np.exp(-u / .28) * (1 - np.exp(-u / .06)); dip = .010 * np.exp(-u / .3)
            else: q = np.array([min([99.] + [(r - f) / FPS for f in pk if r >= f - 1]) for r in raw]); q = np.maximum(q, 0); nod = .07 * np.exp(-q / .22) * (1 - np.exp(-(q + .02) / .06)); dip = .1 * nod
            yaw = energy * sg * (.13 * np.sin(np.pi * tb / 4 + ph[0]) + .05 * np.sin(np.pi * tb / 2 + ph[1])); roll = energy * (.055 * np.sin(np.pi * tb / 2 + ph[2]) + .02 * np.sin(np.pi * tb + ph[3])); pit = energy * (nod - .02 + .025 * np.sin(np.pi * tb / 4 + ph[3]))
            V = R.pose(idn, E, np.stack([pit, yaw, roll], 1), np.stack([-pit * .7, -yaw * .85], 1)); cy = float((V[0][:R.NV][R.G['skin'] & (R.T0[:, 1] > .2)][:, 1].max() + V[0][-10, 1]) / 2); V[..., 1] += (energy * (.012 * np.sin(np.pi * tb / 2 + ph[1]) - dip))[:, None]
            bg = h.get('background', COLORS[(c - 1) % len(COLORS)]).lstrip('#'); D = dict(V=V, quads=R.QUADS, mat=R.MAT, bg=np.tile(srgb(bg), (n, 1)), cam=np.tile((0, cy + .024, float(P.get('framing', .238))), (n, 1))); hs = hashlib.md5(b''.join(np.ascontiguousarray(x).tobytes() for x in D.values()) + str(P.get('samples', 32)).encode()).hexdigest(); mark = Path(f'build/head{k}.md5')
            if not (mark.exists() and mark.read_text() == hs and Path(f'build/head{k}.npz').exists()): np.savez(f'build/head{k}.npz', **D); mark.write_text(hs)       # an unchanged clip keeps its finished pictures
            i0 = int(round(a / FPS * sr)); L = int(round(n / FPS * sr)); src = np.vstack([A] * 3) if loop else np.vstack([A, np.zeros((n * sr // FPS + sr, A.shape[1]))]); sf.write(f'build/head{k}.wav', src[i0:i0 + L], sr)
            q = sorted({round((((x * FPS - a) % N) if loop else x * FPS - a) / FPS, 2) for x in shut}); q = [x for x in q if 0 <= x < n / FPS and (loop or x * FPS + a < N)]; g = gap(idn, E)[0]; worst = max([float(g[min(n - 1, int(x * FPS))]) for x in q] or [0])
            H.append(dict(n=k, character=c, start=a, part=part, frames=n, background=bg, person=h.get('person', {}), shut=q, moods=[(s, NAMES[m]) for s, m in marks], worst_gap_mm=round(worst, 2)))
    save_json('build/heads.json', dict(frames=N, loop=loop, heads=H)); op = np.array([M.gap(e)[1][0] for e in track]); z = lambda q: (q - q.mean()) / (q.std() + 1e-9); lag = {l: float(np.mean(z(op) * z(np.roll(LO, l)))) for l in range(-6, 7)}; best = max(lag, key=lag.get)
    for h in H: print(f"clip {h['n']} (character {h['character']}): {h['part'] / FPS:.2f} s used of a {h['frames'] / FPS:.0f} s clip, {len(h['shut'])} lip closures, widest gap at a closure {h['worst_gap_mm']} mm")
    print('LIPS:', 'all closures are shut' if all(h['worst_gap_mm'] < .3 for h in H) else 'SOME CLOSURES ARE OPEN'); print(f'SYNC: the mouth fits the voice best at {best:+d} frames (0 is right, 1 is acceptable)')
