"""A sheet of numbered 3D faces, so a cast can be chosen by eye in seconds instead of by rendering a whole video."""
import shutil, subprocess
from pathlib import Path
import cv2, numpy as np
import mouth as M, rig as R
from common import die, find_blender
from perform import ANCESTRY


def main(only=None):
    if only and only not in ANCESTRY: die(f'choose from {", ".join(ANCESTRY)}')
    A = [only] * 4 if only else list(ANCESTRY); L = []; V = []; look = np.array([[0, .25, 0]])
    for r, anc in enumerate(A):
        for f in (True, False):
            for s in range(1, 4): seed = s + (3 * r if only else 0); L.append((f, anc, seed)); V.append(R.pose(R.identity(f, ANCESTRY[anc], seed), (M.SH['REST'] + M.MOOD['warm'])[None], look)[0])
    n = len(V); d = Path('build/cast'); shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True); np.savez('build/cast.npz', V=np.stack(V), quads=R.QUADS, mat=R.MAT, bg=np.tile((.05, .13, .30), (n, 1)), cam=np.tile((0, .285, .165), (n, 1)))
    r = subprocess.run([find_blender() or die('Blender was not found.'), '-b', '--factory-startup', '-P', str(Path(__file__).with_name('blender_scene.py')), '--', 'build/cast.npz', str(d), '24', '300', '360'], capture_output=True, text=True, encoding='utf8', errors='replace'); I = []
    for i, (f, anc, s) in enumerate(L):
        im = cv2.imread(str(d / f'f{i:04d}.png'))
        if im is None: die('Blender could not make the faces: ' + r.stdout[-600:])
        for q, (t, y) in enumerate(((anc.replace('_', ' '), 18), (f'{"female" if f else "male"}, seed {s}', 36))): cv2.putText(im, t, (8, y), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
        I.append(im)
    cv2.imwrite('cast.jpg', np.vstack([np.hstack(I[k:k + 6]) for k in range(0, n, 6)]), [1, 90]); print('look at cast.jpg, then copy "female", "ancestry" and "seed" into "face" in project.json')
