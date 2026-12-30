"""The grey head: Google's GNM Head as a linear face rig, cut off cleanly under the jaw. Y up, Z towards the camera, metres."""
import numpy as np
from common import MODELS
Z = np.load(MODELS / 'gnm_head.npz'); T0 = Z['template_vertex_positions']; IB = Z['vertex_identity_basis']; EB = Z['expression_basis']; Q = Z['quads']; J0 = Z['template_joint_positions']; JB = Z['joint_identity_basis']; NV = len(T0)
G = {n: Z['vertex_groups'][i] > .5 for i, n in enumerate(Z['vertex_group_names'])}; EN = [str(n) for n in Z['expression_names']]
REG = {k: np.array([i for i, n in enumerate(EN) if n.startswith(k)]) for k in ('left_eye', 'right_eye', 'lower_face', 'tongue')}
EXP = 'surprise disgust suck compress stretch happy squint platysma blow funneler smile corners_down pucker wink_l wink_r mouth_l mouth_r lips_in snarl tongue'.split()
def decoder(f):
    d = np.load(MODELS / f'{f}_decoder.npz'); L = [(d[f'kernel_{i}'], d[f'bias_{i}']) for i in range(5)]
    def run(c, z):
        x = np.concatenate([z, c]).astype(np.float32)
        for i, (k, b) in enumerate(L): x = x @ k + b; x = np.maximum(x, 0) if i < 4 else x
        return x
    return run
_e, _i = decoder('expression'), decoder('identity')
def expression(name, z=None): c = np.zeros(20); c[EXP.index(name)] = 1; return _e(c, np.zeros(64) if z is None else z)
def identity(female, eth, seed, s=1.): c = np.zeros(6); c[0 if female else 1] = 1; c[2 + eth] = 1; return _i(c, np.random.default_rng(seed).normal(size=64) * s)      # eth 0 middle eastern 1 asian 2 white 3 black
def region(e, *keys): o = np.zeros_like(e); ix = np.concatenate([REG[k] for k in keys]); o[ix] = e[ix]; return o
def cut_y(p): return np.interp(p[..., 2], [-.06, .02, .085, .11], [.232, .205, .172, .165])   # the surface the head ends on: under the chin, rising to the nape
skin_q = G['skin'][Q].all(1); keep = ~skin_q | (T0[Q][..., 1] > cut_y(T0[Q])).all(1)
def biggest(qk):                                                        # keep only the connected piece that holds the face
    lab = np.arange(NV); qs = Q[qk]
    for _ in range(400):
        m = lab[qs].min(1); n = lab.copy(); np.minimum.at(n, qs.ravel(), np.repeat(m, 4))
        if (n == lab).all(): break
        lab = n
    return lab
_l = biggest(keep & skin_q); keep &= ~skin_q | (_l[Q[:, 0]] == np.bincount(_l[Q[keep & skin_q][:, 0]]).argmax())
def loop():
    from collections import Counter
    qs = Q[keep & skin_q]; E = np.concatenate([qs[:, [i, (i + 1) % 4]] for i in range(4)]); s = {(a, b) for a, b in E.tolist()}; nx = {b: a for a, b in s if (b, a) not in s}; L = []; todo = set(nx)
    while todo:
        a = min(todo); r = [a]; todo.discard(a)
        while nx[r[-1]] in todo: r.append(nx[r[-1]]); todo.discard(r[-1])
        L.append(r)
    return np.array(max(L, key=lambda r: np.ptp(T0[r][:, 2])))
RIM = loop(); NR = len(RIM); RINGS = 9
def _rows():
    qs = Q[keep & skin_q]; rim = set(RIM.tolist()); n1 = np.array(sorted(set(qs[np.isin(qs, RIM).any(1)].ravel().tolist()) - rim)); n2 = np.array(sorted(set(qs[np.isin(qs, n1).any(1)].ravel().tolist()) - rim - set(n1.tolist()))); near = lambda a: (a, np.linalg.norm(T0[a][:, None] - T0[RIM][None], axis=-1).argmin(1)); return near(n1), near(n2)
RING1, RING2 = _rows()
def smooth_rim(v):
    """The mesh is cut along whole faces, which leaves a ragged edge; ease that edge and the two rows above it."""
    r = v[..., RIM, :]; o = r
    for _ in range(40): o = .5 * o + .25 * (np.roll(o, 1, -2) + np.roll(o, -1, -2))
    d = o - r; v[..., RIM, :] = o
    for ring, k in ((RING1, .66), (RING2, .33)): v[..., ring[0], :] += k * d[..., ring[1], :]
    return v
def cap(v):
    """Rounded underside: rings running from the cut edge to the middle, bulging a little downwards. v (..., NV, 3) -> extra vertices."""
    r = v[..., RIM, :]
    c = r.mean(-2, keepdims=True); o = []
    for k in range(1, RINGS + 1): u = k / RINGS; q = c + (r - c) * np.cos(u * np.pi / 2) ** .8 if k < RINGS else c + (r - c) * .02; q = q.copy(); q[..., 1] -= .017 * np.sin(u * np.pi / 2); o.append(q)
    return np.concatenate(o, -2)
ids = [RIM] + [NV + k * NR + np.arange(NR) for k in range(RINGS)]; CAPQ = np.concatenate([np.stack([ids[k], np.roll(ids[k], -1), np.roll(ids[k + 1], -1), ids[k + 1]], 1) for k in range(RINGS)] ); QUADS = np.concatenate([Q[keep], CAPQ])
def _mat():
    q = Q[keep]; m = np.zeros(len(QUADS), np.int32); g = lambda n: G[n][q].all(1); vis = {n: g(n) for n in ('eye_interiors', 'eye_exteriors', 'irises', 'pupils', 'teeth', 'gums', 'tongue')}; k = len(q)
    m[:k][vis['eye_interiors']] = 1; m[:k][vis['irises']] = 2; m[:k][vis['pupils']] = 3; m[:k][G['upper_teeth_and_gums'][q].all(1) | G['lower_teeth_and_gums'][q].all(1)] = 5; m[:k][vis['teeth']] = 4; m[:k][vis['tongue']] = 6; m[k:] = 0; return m, vis['eye_exteriors']
MAT, _c = _mat(); _k = np.ones(len(QUADS), bool); _k[:len(_c)] = ~_c; QUADS, MAT = QUADS[_k], MAT[_k]      # the clear cornea is left out
def rot(ax): ax = np.asarray(ax, float); t = np.linalg.norm(ax, axis=-1)[..., None, None] + 1e-12; k = ax / t[..., 0]; K = np.zeros(ax.shape[:-1] + (3, 3)); K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -k[..., 2], k[..., 1], k[..., 2], -k[..., 0], -k[..., 1], k[..., 0]; return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
def pose(idn, E, head=None, gaze=None):
    """idn (253,), E (F, 383), head (F, 3) axis-angle, gaze (F, 2) pitch yaw -> (F, NV + cap, 3)"""
    E = np.atleast_2d(E); base = T0 + np.tensordot(idn, IB, 1); J = J0 + np.tensordot(idn, JB, 1); v = base[None] + np.tensordot(E, EB, 1)
    if gaze is not None:
        R = rot(np.concatenate([gaze, np.zeros((len(gaze), 1))], 1))
        for s, j in (('left_eye', 2), ('right_eye', 3)): v[:, G[s]] = (v[:, G[s]] - J[j]) @ R.transpose(0, 2, 1) + J[j]
    v = smooth_rim(v); v = np.concatenate([v, cap(v)], 1)
    if head is not None: p = J[1] + np.array([0, .03, 0]); v = (v - p) @ rot(head).transpose(0, 2, 1) + p
    return v.astype(np.float32)
