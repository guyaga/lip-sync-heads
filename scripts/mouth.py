"""Speech shapes and expressions for the grey head, solved as least squares on face measurements (mm) so they stay inside what the scanned faces can do."""
import numpy as np, rig as R
from scipy.spatial import cKDTree
T, EB, G = R.T0 * 1000, R.EB * 1000, R.G; lm = np.loadtxt(R.MODELS / 'landmarks68.txt'); LI, LW = lm[:, ::2].astype(int), lm[:, 1::2]
LF, TG = R.REG['lower_face'], R.REG['tongue']; EL, ER = R.REG['left_eye'], R.REG['right_eye']
_u = np.flatnonzero(G['upper_lip'] & G['skin']); _l = np.flatnonzero(G['lower_lip'] & G['skin']); _d, _j = cKDTree(T[_l]).query(T[_u]); _k = np.flatnonzero((_d < .75) & (np.abs(T[_u][:, 0]) < 20.5)); PU, PL = _u[_k], _l[_j[_k]]      # pairs of points that touch when the lips are shut
PX = T[PU][:, 0]; near = lambda x, w=3.5: np.flatnonzero(np.abs(PX - x) < w); LT = np.flatnonzero(G['lower_teeth_and_gums'] & G['teeth']); UT = np.flatnonzero(G['upper_teeth_and_gums'] & G['teeth'])
mean = lambda ix, a: (EB[:, ix, a].mean(1), T[ix, a].mean()); lmk = lambda i, a: ((EB[:, LI[i], a] * LW[i]).sum(1), (T[LI[i], a] * LW[i]).sum())
def solve(rows, idx, prior=None, lam=.35):
    """rows: (basis row over all 383, wanted change in mm, weight)."""
    x0 = np.zeros(383) if prior is None else prior.copy(); A = np.stack([r[0][idx] * r[2] for r in rows]); b = np.array([(r[1] - r[0] @ x0) * r[2] for r in rows]); x0[idx] += np.linalg.solve(A.T @ A + lam ** 2 * np.eye(len(idx)), A.T @ b); return x0
def shape(gap, jaw, wide=0, out=0, up=None, prior={}, jz=None, corner=0, lam=.35):
    """gap: opening between the lips; jaw: drop of the lower teeth; wide: each corner outwards; out: lips forward; up: share of the gap made by the upper lip."""
    p = sum((a * R.region(R.expression(n), 'lower_face') for n, a in prior.items()), np.zeros(383)); rows = []; up = min(2.5, .22 * max(gap, 0)) if up is None else up
    for x, f in ((-15, .55), (-10, .8), (-5, .95), (0, 1.), (5, .95), (10, .8), (15, .55)):
        k = near(x); a0 = mean(PU[k], 1); b0 = mean(PL[k], 1); rest = a0[1] - b0[1]; g = gap * f if gap > 0 else gap; rows += [(a0[0] - b0[0], g - rest if gap > 0 else -.55 - rest, 3.), (a0[0], up * f, 1.2)]
    k = near(0, 9); rows += [(mean(PU[k], 2)[0], out, 1.), (mean(PL[k], 2)[0], out * .85, 1.), (mean(LT, 1)[0], -jaw, 1.6), (mean(LT, 2)[0], -.32 * jaw if jz is None else jz, .8), (mean(LT, 0)[0], 0, 1.)]
    rows += [(lmk(54, 0)[0], wide, 1.2), (lmk(48, 0)[0], -wide, 1.2), (lmk(54, 1)[0], corner - .12 * jaw, .6), (lmk(48, 1)[0], corner - .12 * jaw, .6), (lmk(8, 1)[0], -1.05 * jaw, .8)]; return solve(rows, LF, p, lam)
def fv():                                                               # lower lip tucked up against the edge of the upper teeth
    rows = []; edge = T[UT][:, 1][np.abs(T[UT][:, 0]) < 8].min(); front = T[UT][:, 2].max()
    for x in (-10, -5, 0, 5, 10): k = near(x); rows += [(mean(PL[k], 1)[0], edge + 1.0 - mean(PL[k], 1)[1], 3.), (mean(PL[k], 2)[0], front - .4 * abs(x) / 5 + .6 - mean(PL[k], 2)[1], 2.), (mean(PU[k], 1)[0], 3.6, 2.)]
    return solve(rows + [(mean(LT, 1)[0], -1.2, 1.5), (mean(LT, 2)[0], -2.0, 1.), (lmk(54, 0)[0], .5, 1.), (lmk(48, 0)[0], -.5, 1.)], LF)
def tongue(e, tip):                                                     # tip: (up, forward) of the tongue tip relative to its rest position, mm
    k = np.flatnonzero(G['tongue']); f = k[T[k, 2] > np.quantile(T[k, 2], .93)]; return solve([(mean(f, 1)[0], tip[0], 1.5), (mean(f, 2)[0], tip[1], 1.5), (mean(f, 0)[0], 0, 1.)], TG, e, .4)
SH = dict(M=shape(-1, 0, -.8, -.8, up=-.4), F=fv(), A=shape(16, 11.5, -.5, 0, prior=dict(stretch=.35)), AE=shape(12.5, 8, 2.5, -.5, prior=dict(stretch=.2, smile=.25)), E=shape(8.5, 5, 1.2), UH=shape(8, 5.2, 0), I=shape(5.2, 1.6, 4.2, -1., prior=dict(smile=.4), corner=1),
    O=shape(10, 5.5, -6.5, 4.2, prior=dict(funneler=.5)), U=shape(4.2, 1.8, -9.5, 6, prior=dict(pucker=.6)), R=shape(5.6, 1.8, -4.5, 3, prior=dict(funneler=.3)), CH=shape(8.2, .4, -4.5, 4.2, up=3.2, prior=dict(funneler=.5)), S=shape(5, .6, 1.5, 0, up=1.6), D=shape(5.2, 1.6, .6, 0), K=shape(6.2, 3.2, .4, 0), TH=shape(6.4, 2.6, .6, 0), L=shape(7.6, 3.8, .6, 0), REST=shape(-1, 0, 0, 0))
SH['TH'] = tongue(SH['TH'], (1.5, 9)); SH['L'] = tongue(SH['L'], (6.5, 3)); SH['D'] = tongue(SH['D'], (4, 2))
def gap(e):
    """smallest and middle opening between the lips, mm (0 or less: shut)"""
    e = np.atleast_2d(e); g = (T[PU, 1] - T[PL, 1])[None] + e @ (EB[:, PU, 1] - EB[:, PL, 1]); c = near(0, 6); return g.min(1), g[:, c].mean(1), g.max(1)
jawdrop = lambda e: -(np.atleast_2d(e) @ mean(LT, 1)[0]); width = lambda e: np.atleast_2d(e) @ (lmk(54, 0)[0] - lmk(48, 0)[0])
def brow(inner=0, mid=0, outer=0, pinch=0, lid=0, cheek=0, left=1., right=1.):
    """brow heights (mm), pinch: inner brows together, lid: upper lid up, cheek: lower lid up"""
    o = np.zeros(383)
    for idx, bi, lids, s, k in ((EL, (22, 24, 26), ((43, 44), (47, 46)), 1, left), (ER, (21, 19, 17), ((37, 38), (41, 40)), -1, right)):
        o += k * solve([(lmk(bi[0], 1)[0], inner, 1.5), (lmk(bi[1], 1)[0], mid, 1.5), (lmk(bi[2], 1)[0], outer, 1.5), (lmk(bi[0], 0)[0], -s * pinch, 1.2)] + [(lmk(i, 1)[0], lid, 2.) for i in lids[0]] + [(lmk(i, 1)[0], cheek, 2.) for i in lids[1]], idx, lam=.5)
    return o
MOOD = dict(calm=np.zeros(383), warm=brow(.8, 1.0, .5, 0, -.3, 1.0), sad=brow(4.5, 0, -2, 1.5, -.8, 0), scowl=brow(-4.5, -3.5, -1, 2.5, -.8, .8), raised=brow(5, 6, 4.5, -.5, 1.2, 0), smug=brow(-1, 1, 1, .6, -1.2, 1.) + brow(3, 5, 3, 0, .3, 0, 0, 1), worried=brow(6, 2, -1.5, 1.5, .2, .5), grin=brow(1.2, 1.5, .8, 0, -.8, 1.7), wild=brow(3.5, 6.5, 5, 0, 2.2, 0))
BLINK = R.region(R.expression('wink_l'), 'left_eye') + R.region(R.expression('wink_r'), 'right_eye')
