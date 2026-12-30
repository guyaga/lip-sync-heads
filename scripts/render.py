"""Step 3: render the grey heads in Blender, build the preview, and make contact sheets that show the mouth at every lip closure."""
import subprocess
from pathlib import Path
import cv2, numpy as np
from common import FPS, H, W, die, ffmpeg, find_blender, frames_of, load_json, project

X264 = ['-c:v', 'libx264', '-preset', 'slow', '-pix_fmt', 'yuv420p']


def read(p):
    c = cv2.VideoCapture(str(p)); F = []
    while True:
        ok, f = c.read()
        if not ok: return F
        F.append(f)


def level():
    """Leave the recording alone, and only turn it down when its peaks would distort after compression."""
    import soundfile as sf
    x, _ = sf.read('build/cut.wav'); p = 20 * np.log10(np.abs(x).max() + 1e-9); return f'volume={min(0., -1. - p):.2f}dB'


def join(kind, out, scale=False):
    """Cut every clip to its part and put the original recording back on, never the model's version of it."""
    J = load_json('build/heads.json', 'heads.py perform'); N = J['frames']; parts = []; Path('build/clips').mkdir(exist_ok=True)
    for h in J['heads']:
        a, p = h['start'], h['part']; wrap = N - a if J['loop'] and a + p > N else None
        for k, (s, e, pos) in enumerate([(0, p, a)] if wrap is None else [(0, wrap, a), (wrap, p, 0)]):
            q = f"build/clips/_{kind}{h['n']}_{k}.mp4"; ffmpeg('-i', f"build/clips/{kind}{h['n']}.mp4", '-vf', f'fps={FPS},scale={W}:{H},trim=start_frame={s}:end_frame={e},setpts=PTS-STARTPTS', '-r', FPS, '-an', *X264, '-crf', 13, q); parts.append((pos, Path(q).name))
    Path('build/clips/list.txt').write_text(''.join(f"file '{q}'\n" for _, q in sorted(parts)))
    ffmpeg('-f', 'concat', '-safe', 0, '-i', 'build/clips/list.txt', '-i', 'build/cut.wav', '-map', '0:v', '-map', '1:a', '-vf', 'scale=1080:1920:flags=lanczos,unsharp=5:5:0.35,setsar=1' if scale else 'null', '-af', level(), '-r', FPS, *X264, '-crf', 16, '-c:a', 'aac', '-b:a', '256k', '-t', f'{N / FPS:.4f}', '-movflags', '+faststart', out)
    if frames_of(out) != N: die(f'{out} has {frames_of(out)} frames, expected {N}.')
    print(f'{out}: {N / FPS:.2f} s, {N} frames')


def sheets(kinds, out):
    """One row per head and version, cropped to the mouth, at the moments when the lips must be shut; plus a strip of whole frames."""
    J = load_json('build/heads.json', 'heads.py perform'); rows = []; full = []
    for h in J['heads']:
        q = [x for x in h['shut'] if x * FPS < h['part']][:12]; F = {k: read(f"build/clips/{k}{h['n']}.mp4") for k in kinds}
        for k in kinds:
            r = []
            for x in q: i = min(len(F[k]) - 1, int(x * FPS)); im = cv2.resize(F[k][i], (W, H)); im = cv2.resize(im[690:1090, 160:560], (150, 150), interpolation=cv2.INTER_AREA); r.append(cv2.putText(im, f"{h['n']}: {x:.2f}", (3, 12), 0, .38, (255, 255, 255), 1, cv2.LINE_AA))
            rows.append(np.hstack(r + [np.zeros((150, 150, 3), np.uint8)] * (12 - len(r))))
        L = F[kinds[-1]]; full.append(np.hstack([cv2.resize(L[int(i)], (200, 356), interpolation=cv2.INTER_AREA) for i in np.linspace(2, min(len(L), h['part']) - 3, 6)]))
    cv2.imwrite(f'build/{out}_lips.jpg', np.vstack(rows), [1, 88]); cv2.imwrite(f'build/{out}_frames.jpg', np.vstack(full), [1, 88]); print(f'look at build/{out}_lips.jpg and build/{out}_frames.jpg')


def main(only=None):
    P = project(); J = load_json('build/heads.json', 'heads.py perform'); bl = find_blender() or die('Blender was not found.'); Path('build/clips').mkdir(parents=True, exist_ok=True); here = Path(__file__).with_name('blender_scene.py')
    for h in J['heads']:
        n = h['n']; d = Path(f'build/frames/{n}')
        if only and n not in only: continue
        scene = Path(f'build/head{n}.npz')
        if d.exists() and any(p.stat().st_mtime < scene.stat().st_mtime for p in d.glob('f*.png')): [p.unlink() for p in d.glob('f*.png')]      # pictures from an older performance
        log = open(f'build/render{n}.log', 'w', encoding='utf8'); subprocess.run([bl, '-b', '--factory-startup', '-P', str(here), '--', str(scene), str(d), str(P.get('samples', 32)), str(W), str(H)], stdout=log, stderr=subprocess.STDOUT); log.close(); got = len(list(d.glob('f*.png')))
        if got != h['frames']: die(f'head {n}: {got} of {h["frames"]} pictures. Finished ones are kept, so run "heads.py render" again. Details: build/render{n}.log')
        ffmpeg('-framerate', FPS, '-i', d / 'f%04d.png', '-i', f'build/head{n}.wav', *X264, '-crf', 14, '-c:a', 'aac', '-b:a', '192k', '-t', h['frames'] / FPS, '-movflags', '+faststart', f'build/clips/grey{n}.mp4'); print(f'clip {n}: {got} frames', flush=True)
    if not only: join('grey', 'preview_grey.mp4'); sheets(['grey'], 'grey')
