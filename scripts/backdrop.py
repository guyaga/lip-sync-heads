"""Optional step 6: lift the heads off their flat colour and put a moving pattern behind them, pulsing on the beat. Free, nothing is uploaded."""
import colorsys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np

W, H = 1080, 1920
rgb = lambda h: np.array([int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def _key(im):
    """Matte for one 8-bit BGR frame on a flat colour: (alpha 0..1, clean foreground 0..1). Only colour joined to the picture's edge is removed, so skin or lips of a similar colour stay."""
    f = im.astype(np.float32) / 255; h, w = f.shape[:2]; b = np.concatenate([f[:60].reshape(-1, 3), f[-60:].reshape(-1, 3), f[:, :24].reshape(-1, 3), f[:, -24:].reshape(-1, 3)]); bg = np.median(b, 0)
    lab = cv2.cvtColor(cv2.GaussianBlur(f, (0, 0), .6), cv2.COLOR_BGR2LAB); L0 = cv2.cvtColor(bg.reshape(1, 1, 3).astype(np.float32), cv2.COLOR_BGR2LAB)[0, 0]; q = lab - L0; d = np.sqrt((.55 * q[..., 0]) ** 2 + q[..., 1] ** 2 + q[..., 2] ** 2)
    near = (d < 17).astype(np.uint8); n, lb, st, _ = cv2.connectedComponentsWithStats(near, connectivity=4); edge = np.unique(np.r_[lb[0], lb[-1], lb[:, 0], lb[:, -1]]); out = np.isin(lb, edge[edge > 0])
    tight = cv2.connectedComponentsWithStats((d < 7).astype(np.uint8), connectivity=4); hole = np.isin(tight[1], [i for i in range(1, tight[0]) if tight[2][i, 4] > 60]); out |= hole      # the colour seen through hoops and glasses arms
    body = cv2.morphologyEx((~out).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); n, lb, st, _ = cv2.connectedComponentsWithStats(body, connectivity=8); big = 1 + int(st[1:, 4].argmax()) if n > 1 else 0; keep = cv2.dilate((lb == big).astype(np.uint8), np.ones((9, 9), np.uint8))
    core = cv2.erode((lb == big).astype(np.uint8), np.ones((7, 7), np.uint8)); a = np.clip((d - 8) / 26, 0, 1) * keep; a[core > 0] = 1; a[hole & (cv2.dilate(out.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (d < 9)] = 0
    a = cv2.GaussianBlur(a, (0, 0), .7); a = np.where(core > 0, 1, np.clip((a - .06) / .9, 0, 1)); e = np.maximum(a, .12)[..., None]; fg = np.clip((f - (1 - a[..., None]) * bg) / e, 0, 1); fg = np.where(a[..., None] > .985, f, fg)
    c = cv2.erode(core, np.ones((3, 3), np.uint8)).astype(np.float32); wt = cv2.GaussianBlur(c, (0, 0), 5)[..., None] + 1e-4; near_c = cv2.GaussianBlur(f * c[..., None], (0, 0), 5) / wt; band = ((c < .5) & (a > 0))[..., None]      # video compression smears the old background into the outline: borrow the colour from just inside
    y = lambda q: q @ np.array([.114, .587, .299], np.float32); fix = np.clip(near_c * ((y(fg) + .02) / (y(near_c) + .02))[..., None], 0, 1); sp = np.clip(1 - np.abs(cv2.cvtColor(fg.astype(np.float32), cv2.COLOR_BGR2LAB)[..., 1:] - L0[1:]).sum(-1) / 90, 0, 1)[..., None]; return a, np.where(band & (wt > .02), fg * (1 - sp) + fix * sp, fg).astype(np.float32)


def key(im):
    """_key plus a hair-edge pass: near the outline, a pixel is only as solid as its distance from the background colour allows, measured against the hair or skin just inside it, and the background tint is taken out of what stays."""
    a, fg = _key(im); f = im.astype(np.float32) / 255
    b = np.concatenate([f[:60].reshape(-1, 3), f[-60:].reshape(-1, 3), f[:, :24].reshape(-1, 3), f[:, -24:].reshape(-1, 3)]); bg = np.median(b, 0)
    lab = lambda x: cv2.cvtColor(x.astype(np.float32), cv2.COLOR_BGR2LAB); L0 = lab(bg.reshape(1, 1, 3))[0, 0]
    dist = lambda q: np.sqrt((.55 * (q[..., 0] - L0[0])) ** 2 + (q[..., 1] - L0[1]) ** 2 + (q[..., 2] - L0[2]) ** 2)
    d = dist(lab(cv2.GaussianBlur(f, (0, 0), .6))); solid = (a > .98).astype(np.uint8); deep = cv2.erode(solid, np.ones((61, 61), np.uint8)) > 0
    inner = (cv2.erode(solid, np.ones((5, 5), np.uint8)) > 0) & (d > 28); inner = inner.astype(np.float32)          # hair and skin, not the background seen through curls
    band = (cv2.dilate((a < .02).astype(np.uint8), np.ones((61, 61), np.uint8)) > 0) & (a > .02) & ~deep
    if not band.any(): return a, fg
    wt = cv2.GaussianBlur(inner, (0, 0), 9) + 1e-4; nf = cv2.GaussianBlur(f * inner[..., None], (0, 0), 9) / wt[..., None]          # the hair or skin colour just inside
    D = np.maximum(dist(lab(nf)), 18); ar = np.clip((d - 6) / (D - 6), 0, 1)
    a2 = np.where(band & (wt > .02), np.minimum(a, cv2.GaussianBlur(ar, (0, 0), .8)), a); e = np.maximum(a2, .15)[..., None]
    fg2 = np.clip((f - (1 - a2[..., None]) * bg) / e, 0, 1)
    u = L0[1:] / (np.linalg.norm(L0[1:]) + 1e-6); F = lab(fg2); N = lab(nf); pf = F[..., 1:] @ u; pn = N[..., 1:] @ u; over = np.maximum(pf - np.maximum(pn, 0), 0)
    F[..., 1:] -= over[..., None] * u; fg2 = np.clip(cv2.cvtColor(F, cv2.COLOR_LAB2BGR), 0, 1)                                     # no more background colour than the hair itself has
    m = (band & (wt > .02))[..., None]; return a2.astype(np.float32), np.where(m, fg2, fg).astype(np.float32)


def palette(main, accent=None):
    """Five flat colours built around the head's own background colour."""
    r, g, b = rgb(main); h, l, s = colorsys.rgb_to_hls(float(r), float(g), float(b)); k = lambda dh, ll, ss=None: np.array(colorsys.hls_to_rgb((h + dh) % 1, ll, min(1, ss if ss is not None else max(s, .75))), np.float32)
    return np.stack([k(0, .13), k(0, l), k(.04, min(.72, l + .16)), rgb(accent) if accent else k(.47, .56), k(-.05, .36), k(.02, .93, .7)])


_y, _x = np.mgrid[0:H, 0:W].astype(np.float32); PX = (_x - W / 2) / (W / 2); PY = (_y - H * .47) / (W / 2)


def bands(v, pal, order):
    """Flat posterised colour with clean anti-aliased edges."""
    gy, gx = np.gradient(v); wd = np.clip(np.hypot(gx, gy) * 1.1, 1e-4, .5); i = np.floor(v); u = v - i; t = np.clip((u - (1 - wd)) / wd, 0, 1)[..., None]; n = len(order); O = np.array(order); a = O[(i.astype(np.int64)) % n]; b = O[(i.astype(np.int64) + 1) % n]; return pal[a] * (1 - t) + pal[b] * t


TAU = 2 * np.pi
hit = lambda b: 1.45 * np.exp(-(b % 1) / .26) * (1 - np.exp(-(b % 1) / .07))      # rises over two or three frames, so the beat is a pulse and not a jolt
whole = lambda x, step: max(1, round(abs(x) / step)) * step              # nearest full repeat, so the pattern meets itself when the reel loops


def fold(b, L, n, turn, zoom):
    """Mirror the plane into 2n wedges, like the mirrors of a kaleidoscope; it turns a whole number of wedges over the loop."""
    w = np.pi / n; T = np.arctan2(PY, PX) + turn * whole(.055 * L, 2 * w) * b / L; R = np.hypot(PX, PY) * zoom; t = np.abs((T % (2 * w)) - w); return R * np.cos(t), R * np.sin(t), T, w


def kaleido(b, L, seed, pal):
    """b: running beat, L: beats in the loop"""
    r = np.random.default_rng(seed + 40); n = [6, 8, 10, 7, 5, 9, 12][seed % 7]; p = TAU * b / L; x, y, _, _ = fold(b, L, n, 1 if seed % 2 else -1, 1.25 - .055 * hit(b)); c1, c2 = r.uniform(.25, .55, 2); an = r.uniform(.4, 1.1)
    tri = lambda q, m: np.abs(((q + m) % (2 * m)) - m)                   # mirrored tiles, so the detail carries on out to the corners
    x, y = tri(x - .35 * np.sin(p + 1), .92), tri(y + .22 * np.cos(p), .80)
    for k in range(3): x = np.abs(x - c1 - .10 * np.sin(p + k)) - .26; y = np.abs(y - .13 * k * c2) - .17 + .05 * np.cos(p + 2 * k); q = an + .45 * np.sin(p + 1.7 * k); s, c = np.sin(q), np.cos(q); x, y = (x * c - y * s) * 1.26, (x * s + y * c) * 1.26
    O = [0, 1, 4, 1, 2, 0, 3, 1, 5, 4]; f = np.maximum(np.abs(x), np.abs(y)) * .75 + .35 * np.hypot(x, y); return bands(f * r.uniform(6.2, 7.6) - whole(.45 * L, len(O)) * b / L, pal, O)


def tunnel(b, L, seed, pal):
    n = [6, 4, 8, 5, 3, 7, 10][seed % 7]; O = [0, 1, 4, 2, 1, 3]; x, _, T, w = fold(b, L, n, 1 if seed % 2 else -1, 1.); v = np.log(x + 1e-3) * 4.2 - .4 * hit(b) + .28 * np.sin(TAU * b / L) * np.sin(n * T); return bands(v + np.floor((T % (2 * w)) / w) - whole(.8 * L, len(O)) * b / L, pal, O)


def rays(b, L, seed, pal):
    n = [8, 10, 12, 14][seed % 4]; p = TAU * b / L; R = np.hypot(PX, PY); T = np.arctan2(PY, PX) + (1 if seed % 2 else -1) * whole(.1 * L, 4 * np.pi / n) * b / L + (.18 + .12 * np.sin(2 * p)) * np.sin(R * 5 - whole(.8 * L, TAU) * b / L); q = R * 3.2 - whole(.5 * L, 4) * b / L; m = (np.abs(((q) % 2) - 1) < .16 + .1 * hit(b))[..., None]; return np.where(m, bands(q - .2 * hit(b), pal, [2, 3, 5, 1]), bands(T / np.pi * n, pal, [1, 0, 1, 4]))


STYLES = dict(kaleido=kaleido, tunnel=tunnel, rays=rays)


def compose(frame, beat, L, seed, style, pal):
    """One finished 1080x1920 frame (8-bit BGR) from one 720x1280 frame."""
    a, fg = key(frame); a = np.clip(cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC), 0, 1); fg = np.clip(cv2.resize(fg.astype(np.float32), (W, H), interpolation=cv2.INTER_LANCZOS4), 0, 1)
    bg = STYLES[style](beat, L, seed, pal)[..., ::-1]; s = cv2.GaussianBlur(cv2.resize(a, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 9); s = cv2.resize(s, (W, H), interpolation=cv2.INTER_CUBIC); s2 = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 3), (W, H)); vig = 1 - .30 * np.clip(PX ** 2 * .5 + PY ** 2 * .30, 0, 1)
    bg = bg * ((1 - .62 * np.clip(s * 1.25, 0, 1)) * (1 - .45 * np.clip(np.roll(s2, 16, 0), 0, 1)) * vig * (.90 + .14 * hit(beat)))[..., None]; o = bg * (1 - a[..., None]) + fg * a[..., None]; return np.clip(o * 255 + .5, 0, 255).astype(np.uint8)


def build(parts, N, L, out, style='kaleido', threads=None, gain='volume=-1dB'):
    """parts: [(clip path, first frame inside the clip, position in the reel, frame count, seed, main colour, accent)]. Streams straight into ffmpeg."""
    import os, subprocess
    if style not in STYLES: raise SystemExit(f'STOP: unknown style {style}; choose from {", ".join(STYLES)}')
    threads = threads or max(2, min(6, (os.cpu_count() or 4) // 2)); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '24', '-i', '-', '-i', 'build/cut.wav' if os.path.exists('build/cut.wav') else 'song/cut.wav', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-maxrate', '11M', '-bufsize', '16M', '-af', gain, '-c:a', 'aac', '-b:a', '256k', '-t', f'{N / 24:.4f}', '-movflags', '+faststart', out], stdin=subprocess.PIPE); done = 0
    with ThreadPoolExecutor(threads) as ex:
        for path, a, pos, n, seed, main, accent in sorted(parts, key=lambda q: q[2]):
            c = cv2.VideoCapture(str(path)); pal = palette(main, accent); F = []
            for i in range(a + n):
                ok, f = c.read()
                if not ok: raise SystemExit(f'STOP: {path} ended early')
                if i >= a: F.append((f, (pos + i - a + .5) / N * L))
                if len(F) == threads * 2 or (i == a + n - 1 and F):
                    for im in ex.map(lambda q: compose(q[0], q[1], L, seed, style, pal), F): p.stdin.write(im.tobytes()); done += 1
                    F = []
            print(f'{done} of {N} frames', flush=True)
    p.stdin.close()
    if p.wait() or done != N: raise SystemExit(f'STOP: {out} failed ({done} of {N} frames)')


def main(style='kaleido', kind=None):
    from common import FPS, load_json, project
    from pathlib import Path
    from render import level
    P = project(); T = load_json('build/timing.json', 'heads.py listen'); J = load_json('build/heads.json', 'heads.py perform'); N = J['frames']; kind = kind or ('real' if all(Path(f"build/clips/real{h['n']}.mp4").exists() for h in J['heads']) else 'grey'); print(f'using the {"photoreal" if kind == "real" else "grey 3D"} heads', flush=True); L = max(1, round(N / FPS / 60 * (T.get('bpm') or 90))); parts = []
    for h in J['heads']:
        path = Path(f"build/clips/{kind}{h['n']}.mp4")
        if not path.exists(): raise SystemExit(f'STOP: {path} is missing.')
        a, p = h['start'], h['part']; k = N - a if J['loop'] and a + p > N else p; v = (h['character'], h['background'], h['person'].get('accent')); parts.append((path, 0, a, k, *v))
        if k < p: parts.append((path, k, 0, p - k, *v))
    out = f"{'final' if kind == 'real' else 'final_grey'}_{style}.mp4"; build(parts, N, L, out, style, gain=level()); print(out)
