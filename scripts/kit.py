"""Shapes for weapons. Every call adds one closed part to the weapon; nothing here touches the Blender scene until forge.py builds it.

Space, in studs: +Z runs from the grip to the tip, X is the width (cutting edge at +X), -Y is the front, the side the viewer sees.
The origin is the middle of the grip: that is where the hand will hold it.

Two ideas carry most weapons:
  Spine   the centre line of a blade, handle or scabbard. Places on it are a distance d in studs from its start.
  Body    a closed shape swept along a spine. ribbon() and inlay() lay straps, vines and ornaments ON a body: you draw them flat,
          u = studs around the body from the middle of its front, d = studs along it, and they follow every curve.
"""
import math
import numpy as np
import bpy, bmesh
from mathutils import Euler, Vector, geometry

TAU = math.tau
def V(*a): return np.array(a, float)
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)
def along(value, x):
    """A number, a function, or measured points [(place, value), ...] between which is interpolated."""
    if callable(value): return float(value(x))
    if isinstance(value, (int, float)): return float(value)
    p = np.asarray(value, float); return float(np.interp(x, p[:, 0], p[:, 1]))

# ---------------------------------------------------------------- lines
def smooth(points, n=48, closed=False):
    """A flowing line (centripetal Catmull-Rom) through the points, in 2D or 3D."""
    p = np.asarray(points, float)
    if len(p) < 3 and not closed: t = np.linspace(0, 1, n)[:, None]; return p[0] * (1 - t) + p[-1] * t
    q = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    segs = len(p) if closed else len(p) - 1; out = []
    for x in np.linspace(0, segs, n, endpoint=not closed):
        i = min(int(x), segs - 1); f = x - i; a, b, c, d = q[i:i + 4]
        t1 = max(np.linalg.norm(b - a), 1e-9) ** .5; t2 = t1 + max(np.linalg.norm(c - b), 1e-9) ** .5; t3 = t2 + max(np.linalg.norm(d - c), 1e-9) ** .5
        t = t1 + f * (t2 - t1); A1 = (t1 - t) / t1 * a + t / t1 * b; A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c; A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
        B1 = (t2 - t) / t2 * A1 + t / t2 * A2; B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3; out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    return np.array(out)
def arc(length, sag, start=(0, 0), n=9):
    """Points of a gentle bow that starts straight up at `start`; its tip ends `sag` studs to +X (minus: to -X)."""
    t = np.linspace(0, 1, n); return np.c_[start[0] + sag * t ** 2, start[1] + length * t]
class Spine:
    def __init__(s, points, n=200):
        p = smooth(points, n) if len(points) > 2 else smooth(points, n); s.p = p; s.d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; s.length = float(s.d[-1])
    def at(s, d):
        """Centre, direction and side (+X-ish) at d studs. Runs on in a straight line beyond both ends."""
        k = min(max(d, 0), s.length); x, z = np.interp(k, s.d, s.p[:, 0]), np.interp(k, s.d, s.p[:, 1]); e = s.length * .004
        a = [np.interp(np.clip(k + g, 0, s.length), s.d, s.p[:, i]) for g in (-e, e) for i in (0, 1)]; t = unit((a[2] - a[0], a[3] - a[1])); c = V(x, 0, z); T = V(t[0], 0, t[1])
        return c + T * (d - k), T, V(t[1], 0, -t[0])
    def locate(s, points):
        """Places (x, z), for example P([(px, py), ...]) read from the reference -> (along, across) on this line: where a painted motif must go."""
        o = []
        for a in np.asarray(points, float).reshape(-1, 2): d = s.d[int(np.argmin(np.linalg.norm(s.p - a, axis=1)))]; C, T, S = s.at(d); v = V(a[0], 0, a[1]) - C; o.append((d + v @ T, v @ S))
        return np.array(o)
    def flat(s, p):
        """For paint rules: (along, across) of every texel in studs, square to this line; across is + towards the edge."""
        t = np.linspace(-.1, s.length + .2, 500); c = np.array([np.r_[C[[0, 2]], S[[0, 2]]] for C, T, S in (s.at(d) for d in t)]); v = [np.interp(p.s, t, c[:, k]) for k in range(4)]; return np.c_[p.s, (p.pos[:, 0] - v[0]) * v[2] + (p.pos[:, 2] - v[1]) * v[3]]
    def place(s, d, u=0, y=0): c, T, S = s.at(d); return c + S * u + V(0, y, 0)
class Picture:
    """Pixels of the reference -> (x, z) on the weapon. Give two pixels and the places they are: P = Picture((443, 90), (0, -.66), (787, 1030), (0, 5.34)); P(425, 234) or P([(..), ..])."""
    def __init__(s, a, A, b, B, flip=False): c = lambda p: complex(p[0] * (-1 if flip else 1), -p[1]); s.f = -1 if flip else 1; s.k = (complex(*B) - complex(*A)) / (c(b) - c(a)); s.o = complex(*A) - s.k * c(a); s.scale = abs(s.k)      # scale: studs a pixel
    def __call__(s, x, y=None):
        if y is None: return np.array([s(*p) for p in x])
        q = s.k * complex(x * s.f, -y) + s.o; return V(q.real, q.imag)
    def path(s, points, y=0): return np.array([(p[0], y, p[1]) for p in s(points)])      # 3D points, all at the same depth y

# ---------------------------------------------------------------- flat outlines (lists of 2D points)
def ngon(n, r, turn=0): a = np.arange(n) * TAU / n + math.radians(turn) + math.pi / 2; return np.c_[np.cos(a), np.sin(a)] * r
def star(n, r1, r2, turn=0): a = np.arange(2 * n) * math.pi / n + math.radians(turn) + math.pi / 2; r = np.where(np.arange(2 * n) % 2, r2, r1); return np.c_[np.cos(a) * r, np.sin(a) * r]
def rhombus(w, h): return V(0, h, w, 0, 0, -h, -w, 0).reshape(4, 2) / 2
def box2(w, h): return V(-w, -h, w, -h, w, h, -w, h).reshape(4, 2) / 2
def oval(w, h, n=24): a = np.arange(n) * TAU / n; return np.c_[np.cos(a) * w / 2, np.sin(a) * h / 2]
def leaf(w, h, n=12, tip=1.0): t = np.linspace(0, 1, n); x = np.sin(t ** (.8 * tip) * math.pi) * w / 2; z = (t - .5) * h; return np.vstack([np.c_[x, z], np.c_[-x, z][-2:0:-1]])
def crescent(r, open=.42, cut=.86, n=15):
    """A moon as an outline, its points towards +x. open: how far the bite is shifted, cut: how large the bite is (parts of r)."""
    x = (1 - cut ** 2 + open ** 2) / (2 * open); a = math.acos(x); b = math.atan2(math.sin(a), x - open); t = np.linspace(a, TAU - a, n); s = np.linspace(TAU - b, b, n)[1:-1]; return np.vstack([np.c_[np.cos(t), np.sin(t)], np.c_[open + np.cos(s) * cut, np.sin(s) * cut]]) * r
def blossom(n, r, notch=.18, inner=.35, k=7):
    """A flower outline: n petals with a small notch, as on cherry blossoms."""
    a = np.arange(n * k * 2) * TAU / (n * k * 2); f = (a * n / TAU) % 1; q = np.abs(np.sin(f * math.pi)) ** .55; q = q * (1 - notch * np.exp(-((f - .5) / .07) ** 2)); rr = r * (inner + (1 - inner) * q); return np.c_[np.sin(a) * rr, np.cos(a) * rr]
def mirrored(points): p = np.asarray(points, float); return np.vstack([p, (p * (-1, 1))[::-1]])      # half an outline from bottom to top on +x -> the whole
def move(points, x=0, y=0, turn=0, size=1): p = np.asarray(points, float) * size; a = math.radians(turn); return np.c_[p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a) + x, p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a) + y]
def area(p): x, y = np.asarray(p, float).T; return .5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
def inset(p, by):
    """The outline moved inward by `by` studs with sharp corners (miter, limited)."""
    p = np.asarray(p, float); p = p if area(p) > 0 else p[::-1]; a = p - np.roll(p, 1, 0); b = np.roll(p, -1, 0) - p; a /= np.linalg.norm(a, axis=1)[:, None] + 1e-12; b /= np.linalg.norm(b, axis=1)[:, None] + 1e-12
    na, nb = np.c_[-a[:, 1], a[:, 0]], np.c_[-b[:, 1], b[:, 0]]; m = na + nb; m /= np.linalg.norm(m, axis=1)[:, None] + 1e-12; return p + m * (by / np.clip((m * na).sum(1), .35, 1))[:, None]
def frame2(outline, width): """An open frame: (outline, [hole]) for plate and inlay."""; return np.asarray(outline, float), [inset(outline, width)]

# ---------------------------------------------------------------- ready paints
PAINTS = {
    "steel": dict(base="#8f9bb5", light="#f2f6ff", dark="#3b4560", metal=.35, rough=.32, facet=.9, glint=.7, edge=.8, noise=.05),
    "dark steel": dict(base="#3a3f52", light="#8d96b5", dark="#171a26", metal=.4, rough=.42, facet=.8, glint=.35, edge=.8),
    "gold": dict(base="#b88f52", light="#fbe0a0", dark="#54321d", metal=.5, rough=.38, facet=.8, edge=.8, noise=.2, noise_size=.1, vary=.12),
    "silver": dict(base="#a9b0c0", light="#ffffff", dark="#4a5064", metal=.45, rough=.36, facet=.8, edge=.8, noise=.1),
    "iron": dict(base="#50545e", light="#a0a6b2", dark="#22242b", metal=.4, rough=.6, facet=.7, edge=.7, noise=.35, noise_size=.12),
    "cloth": dict(base="#443a5e", light="#77709a", dark="#1d1830", rough=.85, facet=.6, grain=.16, grain_count=14, edge=.55, vary=.1),
    "leather": dict(base="#6b4630", light="#a87a56", dark="#301c12", rough=.8, facet=.55, edge=.55, noise=.25, noise_size=.12),
    "wood": dict(base="#7a5236", light="#b98a5e", dark="#38220f", rough=.75, facet=.5, grain=.5, grain_count=10, edge=.5),
    "crystal": dict(base="#7a4fe0", light="#e6d2ff", dark="#2c1478", rough=.16, facet=1, contrast=2.8, edge=.5, glint=.35, emit=.12, line=True),
    "gem": dict(base="#ff7a2a", light="#ffe08a", dark="#a8280a", rough=.2, facet=.9, edge=.5, emit=.8, line=True),
    "lacquer": dict(base="#2a2a35", light="#5a5c70", dark="#101017", rough=.35, facet=.3, noise=.08, noise_size=.6, edge=.6),
    "petal": dict(base="#f3a8dc", light="#fff0fb", dark="#9a4a9c", rough=.6, facet=.7, edge=.7, vary=.12),
    "bone": dict(base="#d8cbb0", light="#fff8e6", dark="#7d6a4c", rough=.7, facet=.6, edge=.6, noise=.25)}
def ready(kind, base=None, **more):
    """A ready paint, w.paints["blade"] = ready("steel"); with a base of your own, light and dark follow from it unless you give them too."""
    p = dict(PAINTS[kind])
    if base: p.pop("light"); p.pop("dark"); p["base"] = base
    p.update(more); return p

# ---------------------------------------------------------------- the weapon
class Part:
    def __init__(s, verts, faces, uv, st, mats, name, piece): s.v, s.f, s.uv, s.st, s.m, s.name, s.piece = verts, faces, uv, st, mats, name, piece      # uv None: unwrapped by Blender; st: one (s, t) a face corner
class Body:
    """A swept shape that straps and ornaments can lie on."""
    def __init__(s, spine, d0, d1, a, b, power): s.spine, s.d0, s.d1, s.a, s.b, s.power = spine, d0, d1, a, b, power
    def ring(s, d, n, grow=0):
        q = np.arange(n) * TAU / n; c, sn = np.sin(q), np.cos(q); a, b = along(s.a, d) + grow, along(s.b, d) + grow; e = 2 / s.power      # starts in the middle of the front, goes towards +X
        return np.c_[a * np.sign(c) * np.abs(c) ** e, -b * np.sign(sn) * np.abs(sn) ** e]
    def surface(s, u, d, lift=0):
        """The point u studs round and d studs along, `lift` above the surface, and the direction outward there."""
        r = s.ring(d, 96); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([r, r[:1]]), axis=0), axis=1))]; L = k[-1]; w = np.vstack([r, r[:1]]); g = lambda x: V(np.interp(x % L, k, w[:, 0]), np.interp(x % L, k, w[:, 1]))
        p = g(u); t = g(u + L * .012) - g(u - L * .012); n = unit((t[1], -t[0])); n = n if np.dot(n, p) >= 0 else -n; c, T, S = s.spine.at(d); return c + S * p[0] + V(0, p[1], 0) + (S * n[0] + V(0, n[1], 0)) * lift, S * n[0] + V(0, n[1], 0)
    def around(s, d): r = s.ring(d, 96); return float(np.linalg.norm(r - np.roll(r, -1, 0), axis=1).sum())

def turned(at=(0, 0, 0), facing="front", turn=(0, 0, 0)):
    """Places a flat thing drawn in (x, y) with depth z. front: seen from the front, y goes up. up: lies flat like a guard, x stays x. side: seen from +X."""
    M = {"front": [(1, 0, 0), (0, 0, 1), (0, -1, 0)], "up": [(1, 0, 0), (0, 1, 0), (0, 0, 1)], "side": [(0, 1, 0), (0, 0, 1), (1, 0, 0)]}[facing]; R = np.array(Euler([math.radians(a) for a in turn]).to_matrix()); M = np.array(M, float)
    return lambda p: (np.asarray(p, float) @ M) @ R.T + np.asarray(at, float)

class Weapon:
    def __init__(w, name): w.name = name; w.parts = []; w.paints = {}; w.rules = {}; w.points = {}; w.piece = "Weapon"; w.atlas = {}; w.settings = {}
    def on(w, piece, atlas=None):
        """What follows belongs to this piece: one mesh in Roblox. Blade, Handle and Charm share an atlas; a Scabbard gets its own."""
        w.piece = piece; w.atlas[piece] = atlas or w.atlas.get(piece) or ("scabbard" if piece.lower().startswith(("scabbard", "sheath")) else "weapon"); return w
    def point(w, name, at): """A named place for Studio, e.g. BladeBase, BladeTip, Mouth, CharmPivot."""; w.points[name] = [float(x) for x in at]
    def add(w, verts, faces, mat, uv=None, st=None, name="part"):
        """Any mesh of your own: points, faces, one material name or one a face. Faces must turn outward (counterclockwise seen from outside)."""
        v = np.asarray(verts, float); mats = [mat] * len(faces) if isinstance(mat, str) else list(mat); key = {}; to = np.array([key.setdefault(tuple(np.round(p, 5)), i) for i, p in enumerate(v)])      # welds points that coincide, such as a tip
        F, U, S, M = [], [], [], []
        for i, f in enumerate(faces):
            keep = [k for k in range(len(f)) if to[f[k]] != to[f[k - 1]]]
            if len({to[f[k]] for k in keep}) < 3: continue
            F.append([int(to[f[k]]) for k in keep]); M.append(mats[i]); U.append([uv[i][k] for k in keep] if uv is not None else None); S.append([st[i][k] for k in keep] if st is not None else [(v[f[k]][2], v[f[k]][0]) for k in keep])
        o = v.mean(0); vol = sum(float(np.dot(v[f[0]] - o, np.cross(v[f[k]] - o, v[f[k + 1]] - o))) for f in F for k in range(1, len(f) - 1))
        if vol < 0: F, U, S = [f[::-1] for f in F], [u and u[::-1] for u in U], [x[::-1] for x in S]      # inside out: turn it round
        p = Part(v, F, U if uv is not None else None, S, M, name, w.piece); w.parts.append(p); w.atlas.setdefault(w.piece, "weapon"); return p
    def copy(w, parts, change, flip=False):
        """Copies of parts with changed points: change(points) -> points. flip=True for a mirror."""
        out = []
        for p in list(parts):
            q = Part(change(p.v.copy()), [f[::-1] if flip else list(f) for f in p.f], None if p.uv is None else [u[::-1] if flip else list(u) for u in p.uv], [s[::-1] if flip else list(s) for s in p.st], list(p.m), p.name, w.piece); w.parts.append(q); out.append(q)
        return out
    def mirror(w, parts, axis="y"): i = "xyz".index(axis); return w.copy(parts, lambda v: v * [(-1 if k == i else 1) for k in range(3)], True)
    def since(w, mark): """w.mark() before, w.since(m) after: all parts made in between."""; return w.parts[mark:]
    def mark(w): return len(w.parts)

    # ------------------------------------------------ swept shapes
    def loft(w, rings, mat, caps=(True, True), s=None, t=None, name="loft", cap_mat=None):
        """Joins rings of equally many points (counterclockwise seen from the end). mat: a name, or a list with one name a strip."""
        R = np.asarray(rings, float); m, n = R.shape[:2]; mid = R.mean(1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))] if s is None else np.asarray(s, float); e = np.linalg.norm(np.roll(R, -1, 1) - R, axis=2); U = np.c_[np.zeros(m), np.cumsum(e, 1)]; U -= U[:, -1:] / 2
        v = R.reshape(-1, 3); F, uv, st, M = [], [], [], []; T = (lambda i, j: j / n) if t is None else (lambda i, j: t[j]); T2 = T if t is None else (lambda i, j: t[j % len(t)] if len(t) == n else t[j])
        for i in range(m - 1):
            for j in range(n):
                k = (j + 1) % n; F.append([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j]); uv.append([(U[i, j], s[i]), (U[i, j + 1], s[i]), (U[i + 1, j + 1], s[i + 1]), (U[i + 1, j], s[i + 1])]); st.append([(s[i], T(i, j)), (s[i], T2(i, j + 1)), (s[i + 1], T2(i + 1, j + 1)), (s[i + 1], T(i + 1, j))]); M.append(mat if isinstance(mat, str) else mat[j % len(mat)])
        for end, yes in enumerate(caps):
            if not yes: continue
            i = 0 if end == 0 else m - 1; r = R[i]; c = r.mean(0); far = max(np.linalg.norm(r - c, axis=1).max(), 1e-9)
            if far < 1e-4: continue
            ax = unit(r[0] - c); no = unit(np.cross(r[1 % n] - c, r[n // 2] - c)) if n > 2 else V(0, 1, 0); ay = np.cross(no, ax); q = np.c_[(r - c) @ ax, (r - c) @ ay] + (U.max() + far * (1.3 + 2.6 * end), s[0] + far); o = len(v); v = np.vstack([v, c]); cq = (U.max() + far * (1.3 + 2.6 * end), s[0] + far)
            for j in range(n):
                k = (j + 1) % n; a = [o, i * n + k, i * n + j] if end == 0 else [o, i * n + j, i * n + k]; F.append(a); uv.append([cq, tuple(q[k]), tuple(q[j])] if end == 0 else [cq, tuple(q[j]), tuple(q[k])]); st.append([(s[i], .5)] * 3); M.append(cap_mat or (mat if isinstance(mat, str) else mat[j % len(mat)]))
        return w.add(v, F, M, uv, st, name)
    def body(w, spine, d0, d1, a, b, mat, power=2.6, sides=20, steps=None, caps=(True, True), cap_mat=None, slant=(0, 0), name="body"):
        """Handle, scabbard, collar, pommel: half width a, half thickness b (numbers or measured points [(d, value)]). power 2 = oval, 4 = rounded box, 1 = diamond, 1.4 = faceted.
        slant: how steeply the start and the end are cut off (0 square; .8 a slanted scabbard tip, longest on the cutting-edge side; minus: on the back)."""
        B = Body(spine, d0, d1, a, b, power); keys = [k[0] for x in (a, b) if isinstance(x, (list, tuple, np.ndarray)) for k in x if d0 < k[0] < d1]; n = steps or max(2, int((d1 - d0) / .3) + 1); D = []
        for d in sorted(set(np.round(np.r_[np.linspace(d0, d1, n), keys], 5))):
            if not D or d - D[-1] > 1e-4: D.append(float(d))
        R = []
        for i, d in enumerate(D): c, T, S = spine.at(d); r = B.ring(d, sides); k = slant[0] if i == 0 else slant[1] if i == len(D) - 1 else 0; R.append(c + S * r[:, :1] + V(0, 1, 0) * r[:, 1:] + T * r[:, :1] * k)
        B.part = w.loft([r for r in R], mat, caps, D, name=name, cap_mat=cap_mat); return B
    def blade(w, spine, d0, d1, back, edge, thick, mat, section=((-1, .35), (-.35, 1), (1, 0)), steps=30, groove=None, name="blade", keys=()):
        """A blade. back and edge: studs from the spine to the back (-X side) and to the cutting edge (+X side), numbers or measured points [(d, value)]; where they meet is the tip.
        thick: half thickness. section: (t, h) from the back (-1) to the edge (1), h = part of the half thickness. mat: a name, or one a strip of the section.
        groove=(from d, to d, t0, t1, depth 0..1) cuts a fuller; keys: places d that must be hit exactly, such as the corner of a kissaki."""
        sec = [tuple(p) for p in section]; ms = [mat] * (len(sec) - 1) if isinstance(mat, str) else list(mat)
        def h(t): return float(np.interp(t, [p[0] for p in sec], [p[1] for p in sec]))
        ts = [p[0] for p in sec]; g = None
        if groove:
            g0, g1, t0, t1, deep = groove[:5]; q = (t1 - t0) * .22; extra = [t0, t0 + q, t1 - q, t1]; g = (g0, g1, t0, t1, q, deep); ts = sorted(set(np.round(ts + extra, 5))); gm = groove[5] if len(groove) > 5 else None
            mm = [ms[max(0, min(len(sec) - 2, int(np.searchsorted([p[0] for p in sec], (x + y) / 2)) - 1))] for x, y in zip(ts, ts[1:])]
            if gm: mm = [gm if x >= t0 - 1e-6 and y <= t1 + 1e-6 else m for x, y, m in zip(ts, ts[1:], mm)]
            ms = mm
        pts = [k[0] for x in (back, edge, thick) if isinstance(x, (list, tuple, np.ndarray)) for k in x]; pts += list(keys)
        if g: pts += [g[0], g[1], g[1] - .12 * min(1, g[1] - g[0])]
        D = []
        for d in sorted(set([x for x in pts if d0 < x < d1] + list(np.linspace(d0, d1, steps)))):
            if not D or d - D[-1] > (d1 - d0) / steps * .3 or d in pts: D.append(float(d))
        D = [d for i, d in enumerate(D) if i == 0 or d - D[i - 1] > 1e-4]; R = []
        for d in D:
            c, T, S = spine.at(d); lo, hi, th = -along(back, d), along(edge, d), along(thick, d); full = max(.0001, min(1, (hi - lo) / max(1e-6, .45 * (along(back, d0) + along(edge, d0))))); th *= full; front = []      # the thickness runs out where the blade narrows
            for t in ts:
                y = h(t) * th
                if g and g[0] <= d <= g[1]: f = min(1, (d - g[0]) / .02 + (1 if g[0] <= d0 else 0), (g[1] - d) / (.12 * min(1, g[1] - g[0]))); y *= 1 - g[5] * f * float(np.clip(min(t - g[2], g[3] - t) / g[4], 0, 1))
                front.append((lo + (t + 1) / 2 * (hi - lo), -y))
            if hi - lo < 1e-3: front = [((lo + hi) / 2, 0)] * len(ts)      # the very tip is one point
            ring = front + [(x, -y) for x, y in front[::-1]]; ring = [c + S * x + V(0, y, 0) for x, y in ring]; R.append(ring)
        return w.loft(R, ms + [ms[-1]] + ms[::-1] + [ms[0]], (True, True), D, list(ts) + list(ts[::-1]) + [ts[0]], name)
    def edged(w, outline, thick, bevel, mat, edge_mat=None, at=(0, 0, 0), facing="front", turn=(0, 0, 0), ridge=0, name="edged"):
        """A flat blade of any outline with a sharp ground edge all round: axe heads, fantasy blades, wings, spikes. bevel: width of the ground edge; ridge: how much the middle rises above its rim."""
        p = np.asarray(outline, float); p = p if area(p) > 0 else p[::-1]; q = inset(p, bevel); n = len(p); z = thick / 2; tri = geometry.tessellate_polygon([[Vector((x, y, 0)) for x, y in q]]); c = q.mean(0); hi = z + ridge
        v = [(x, y, 0) for x, y in p] + [(x, y, z) for x, y in q] + [(x, y, -z) for x, y in q]; F, M = [], []
        for i in range(n): j = (i + 1) % n; F += [[i, j, n + j, n + i], [j, i, 2 * n + i, 2 * n + j]]; M += [edge_mat or mat] * 2
        if ridge:
            v += [(c[0], c[1], hi), (c[0], c[1], -hi)]
            for i in range(n): j = (i + 1) % n; F += [[n + i, n + j, 3 * n], [2 * n + j, 2 * n + i, 3 * n + 1]]; M += [mat] * 2
        else:
            for t in tri: t = list(t) if area([q[k] for k in t]) > 0 else list(t)[::-1]; F += [[n + k for k in t], [2 * n + k for k in t[::-1]]]; M += [mat] * 2
        L = np.asarray(v, float); return w.add(turned(at, facing, turn)(L), F, M, None, [[(L[k][1], L[k][0]) for k in f] for f in F], name)
    def tube(w, path, radius, mat, sides=8, closed=False, square=False, twist=0, n=None, name="tube", ripple=0, waves=0, squash=1):
        """A bar, wire, cord or ring along 3D points. radius: number or [(0..1, value)]. square: sharp four-sided bar. ripple and waves: beads, a twisted cord. n smooths the path first."""
        p = np.asarray(path, float); p = smooth(p, n, closed) if n else p; m = len(p); nx, pv = np.roll(p, -1, 0), np.roll(p, 1, 0)
        if not closed: nx[-1], pv[0] = p[-1], p[0]
        a, b = np.array([unit(x) for x in p - pv + 1e-12]), np.array([unit(x) for x in nx - p + 1e-12])
        if not closed: a[0], b[-1] = b[0], a[-1]
        T = np.array([unit(x) for x in a + b]); sides = 4 if square else sides; up = V(0, -1, 0) if abs(T[0][1]) < .9 else V(1, 0, 0); X = unit(up - T[0] * (up @ T[0])); R = []; k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; k /= max(k[-1], 1e-9); flat = np.abs(p[:, 1] - p[0, 1]).max() < 1e-4
        for i in range(m):
            if flat: X = V(0, -1, 0)
            X = unit(X - T[i] * (X @ T[i])); Y = np.cross(T[i], X); r = along(radius, k[i]) * (1 + ripple * math.sin(k[i] * waves * TAU)); g = np.arange(sides) * TAU / sides + (math.pi / 4 if square else 0) + math.radians(twist) * k[i]; miter = 1 / max(.5, math.sqrt((1 + float(a[i] @ b[i])) / 2)); r = r * (math.sqrt(2) if square else 1)
            R.append(p[i] + np.outer(np.cos(g) * r, X) * squash + np.outer(np.sin(g) * r * miter, Y))
        if closed: R.append(R[0])
        return w.loft(R, mat, (not closed, not closed), name=name)

    # ------------------------------------------------ on a body
    def ribbon(w, body, line, width, thick, mat, n=None, lift=0, round=.55, name="ribbon"):
        """A strap or raised line on a body. line: points (u, d), see the top of this file. lift: number or [(0..1, value)], to cross over another strap."""
        L = np.asarray(line, float); L = smooth(L, n) if n else L; T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; N = np.c_[T[:, 1], -T[:, 0]]; k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; R = []
        for i, (u, d) in enumerate(L):
            f = k[i] / k[-1]; W = along(width, f) / 2; h = thick + along(lift, f)
            R.append([body.surface(u + N[i, 0] * x, d + N[i, 1] * x, z)[0] for x, z in ((-W, -thick * .6), (-W, h * round), (-W * .6, h), (W * .6, h), (W, h * round), (W, -thick * .6))])
        return w.loft([r[::-1] for r in R], mat, s=k, t=(1.2, 1, .6, -.6, -1, -1.2, -1.4), name=name)      # t: -1 .. 1 across the top
    def wrap(w, body, d0, d1, turns, width, thick, mat, style="crossed", per=10):
        """The wrapping of a handle. crossed: two straps that leave diamonds open in the middle of front and back, as on a katana. spiral: one strap. turns: windings."""
        out = []; n = int(turns * per) + 1; f = np.linspace(0, 1, n); D = d0 + (d1 - d0) * f; around = np.array([body.around(d) for d in D]); ang = f * turns
        for sign in ((1, -1) if style == "crossed" else (1,)):
            L = np.c_[sign * (ang + .25) * around, D]; lift = [(x, thick * (.9 * max(0, sign * math.cos(TAU * 2 * (x * turns + .25) / 2)) if style == "crossed" else 0) - thick * 1.6 * max(0, 1 - min(x, 1 - x) * abs(d1 - d0) / (width * .5))) for x in f]; out.append(w.ribbon(body, L, width, thick, mat, lift=lift, name="wrap"))
        return out
    def inlay(w, body, outline, d, height, mat, u=0, holes=(), bevel=.012, sides="both", cell=.1, sink=.03, name="inlay"):
        """A flat ornament bent onto a body. outline: (x across, y along) round its own middle; (u, d): where that middle lies. sides: front, back or both."""
        v, F = _solid(outline, holes, height + sink, bevel, cell); out = []
        for back in {"both": (0, 1), "front": (0,), "back": (1,)}[sides]:
            P = np.array([body.surface(u + x + (body.around(d + y) / 2 if back else 0), d + y, z - sink)[0] for x, y, z in v]); out.append(w.add(P, F, mat, None, [[(v[k][1], v[k][0]) for k in f] for f in F], name))
        return out

    # ------------------------------------------------ loose shapes
    def plate(w, outline, depth, mat, holes=(), bevel=.02, at=(0, 0, 0), facing="front", turn=(0, 0, 0), name="plate"):
        """An outline with thickness, a bevelled rim and holes: guards, frames, rings, emblems. depth is the whole thickness, in the middle of `at`."""
        v, F = _solid(outline, holes, depth, bevel, None, True); return w.add(turned(at, facing, turn)(v - (0, 0, depth / 2)), F, mat, None, [[(v[k][1], v[k][0]) for k in f] for f in F], name)
    def facet(w, outline, height, mat, table=.45, base=.0, both=True, at=(0, 0, 0), facing="front", turn=(0, 0, 0), name="facet"):
        """A cut stone or faceted ornament on any outline: the rim rises to a smaller flat table (table=0: to a point). both: also at the back."""
        p = np.asarray(outline, float); p = p if area(p) > 0 else p[::-1]; n = len(p); c = p.mean(0); q = c + (p - c) * max(table, 1e-6); zs = [(-height if both else -base), -base, base, height]; ring = lambda o, z: np.c_[o, np.full(n, z)]
        R = ([ring(q, zs[0])] if both else []) + [ring(p, zs[1])] + ([ring(p, zs[2])] if base else []) + [ring(q, zs[3])]; f = turned(at, facing, turn); return w.loft([f(r) for r in R], mat, name=name)
    def crystal(w, at, toward, length, radius, mat, sides=6, tip=.3, base=.65, squash=1, turn=0, name="crystal"):
        """A crystal that grows from `at` in the direction `toward`."""
        z = unit(toward); x = unit(np.cross(V(0, 1, 0) if abs(z[1]) < .9 else V(1, 0, 0), z)); y = np.cross(z, x); g = np.arange(sides) * TAU / sides + math.radians(turn); at = np.asarray(at, float)
        return w.loft([at + z * h * length + np.outer(np.cos(g) * r * radius, x) + np.outer(np.sin(g) * r * radius * squash, y) for h, r in ((0, base), (1 - tip, 1), (1, 0))], mat, name=name)
    def ball(w, at, r, mat, sides=10, rings=6, scale=(1, 1, 1), name="ball"):
        a = np.linspace(0, math.pi, rings + 1); g = np.arange(sides) * TAU / sides; return w.loft([np.asarray(at, float) + np.c_[np.cos(g) * math.sin(x), np.sin(g) * math.sin(x), np.full(sides, -math.cos(x))] * r * np.asarray(scale, float) for x in a], mat, name=name)
    def petal(w, at, toward, outward, length, width, mat, cup=.25, thick=.02, curl=.2, name="petal", n=7):
        """One flower petal or leaf: from `at` towards the tip, hollow side to `outward`. cup: how hollow, curl: how far the tip bends outward."""
        z = unit(toward); o = unit(np.asarray(outward, float) - z * (np.asarray(outward, float) @ z)); x = np.cross(o, z); at = np.asarray(at, float); R = []
        for t in np.linspace(0, 1, n):
            W = width / 2 * max(1e-5, math.sin(min(1, t * .93 + .07) ** .75 * math.pi)) if t < 1 else 1e-5; m = at + z * length * t + o * curl * length * t * t; th = thick * (1 - .7 * t); R.append([m + x * W * a + o * (cup * W * a * a + s * th / 2) for a, s in ((-1, 0), (-.5, -1), (0, -1), (.5, -1), (1, 0), (.5, 1), (0, 1), (-.5, 1))])
        return w.loft(R, mat, name=name)
    def flower(w, at, outward, r, mat, petals=5, width=.9, open=.25, layers=1, heart=None, turn=0, **more):
        """Petals round a heart. open: 0 flat, 1 closed bud. layers: smaller, more closed rings inside."""
        o = unit(outward); x = unit(np.cross(V(0, 0, 1) if abs(o[2]) < .9 else V(1, 0, 0), o)); y = np.cross(o, x); at = np.asarray(at, float); m = w.mark()
        for k in range(layers):
            s = 1 - .32 * k
            for i in range(petals): a = TAU * (i + .5 * (k % 2)) / petals + math.radians(turn); q = x * math.cos(a) + y * math.sin(a); w.petal(at + o * .03 * k * r, q + o * (open + .35 * k), o, r * s, r * s * width * 6 / (petals + 1) * .9, mat if isinstance(mat, str) else mat[k % len(mat)], **more)
        if heart: w.ball(at + o * r * .08, r * .16, heart, 8, 4)
        return w.since(m)
    def moon(self, at, r, wide, thick, mat, sweep=130, n=34, up=1):
        """An open crescent in the round with a ridge, for guards and heads: outer radius r, `wide` and `thick` in the middle, running out in two points. sweep: degrees to each side, up=-1: points down."""
        R0 = []
        for a in np.linspace(-sweep, sweep, n): k = max(0, math.cos(a / sweep * math.pi / 2)); wd = wide * k ** .85; th = thick / 2 * k ** .6; q = math.radians(a); o = V(math.sin(q), 0, -math.cos(q) * up); R0.append([V(*at) + o * r, V(*at) + o * (r - wd * .42) - V(0, th, 0), V(*at) + o * (r - wd), V(*at) + o * (r - wd * .42) + V(0, th, 0)])
        return self.loft(R0 if up > 0 else R0[::-1], mat, name="moon")
    def tassel(w, path, r0, r1, mat, strands=9, cut_mat=None, deep=.16, n=9, name="tassel"):
        """A bundle of threads along 3D points: narrow at the start, wider at the cut end, with grooves between the strands."""
        p = smooth(path, n); g = np.arange(strands * 2) * TAU / (strands * 2); R = []; T = np.gradient(p, axis=0)
        for i in range(n):
            t = unit(T[i]); f = i / (n - 1); X = unit(np.cross(V(0, 1, 0), t)); Y = np.cross(t, X); r = r0 + (r1 - r0) * f ** .7; rr = r * np.where(np.arange(strands * 2) % 2, 1 - deep, 1); R.append(p[i] + np.outer(np.cos(g) * rr, X) + np.outer(np.sin(g) * rr, Y))
        return w.loft(R, mat, name=name, cap_mat=cut_mat)

def _solid(outline, holes, depth, bevel, cell=None, back=False):
    """Triangles of a filled outline with holes, from z=0 to z=depth, bevelled at the top (and the bottom). cell: also cut into cells so that it can bend."""
    rim = [np.asarray(outline, float)] + [np.asarray(h, float) for h in holes]; rim = [r if (area(r) > 0) == (i == 0) else r[::-1] for i, r in enumerate(rim)]; bm = bmesh.new()
    def folds(b):
        """Do the bevelled outlines turn over or cross each other?"""
        O = [inset(r, b) if i == 0 else inset(r[::-1], -b)[::-1] for i, r in enumerate(rim)]
        if len(O) > 1 and area(O[0]) <= sum(abs(area(h)) for h in O[1:]): return True
        if any(((np.roll(o, -1, 0) - o) * (np.roll(r, -1, 0) - r)).sum(1).min() <= 0 for o, r in zip(O, rim)): return True
        o = np.vstack(O); q = np.vstack([np.roll(x, -1, 0) for x in O]); d = q - o; x = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]; c = x(d[:, None], o[None] - o[:, None]) * x(d[:, None], q[None] - o[:, None]) < -1e-16; return bool((c & c.T).any())
    while bevel and folds(bevel): bevel = bevel / 2 if bevel > .002 else 0      # wider than a thin point or bar allows
    rows = [(0, bevel if back else 0)] + ([(bevel, 0)] if back and bevel else []) + ([(depth - bevel, 0)] if bevel else []) + [(depth, bevel)]; loops = []
    for i, r in enumerate(rim):
        q = {}
        for z, b in rows: o = r if not b else (inset(r, b) if i == 0 else inset(r[::-1], -b)[::-1]); q[z] = [bm.verts.new((x, y, z)) for x, y in o]
        zs = sorted(q); n = len(r); loops.append((q[zs[0]], q[zs[-1]]))
        for a, b in zip(zs, zs[1:]):
            for j in range(n): k = (j + 1) % n; bm.faces.new((q[a][j], q[a][k], q[b][k], q[b][j]))
    for end in (0, 1):
        flat = [v for l in loops for v in l[end]]; tri = geometry.tessellate_polygon([[Vector((v.co.x, v.co.y, 0)) for v in l[end]] for l in loops])
        for t in tri:
            vs = [flat[k] for k in t]
            if abs(area([v.co.xy for v in vs])) < 1e-9: continue
            if (area([v.co.xy for v in vs]) > 0) != bool(end): vs = vs[::-1]
            try: bm.faces.new(vs)
            except ValueError: pass
    if cell:
        lo = np.min(rim[0], 0); hi = np.max(rim[0], 0)
        for ax in (0, 1):
            for c in np.arange(math.floor(lo[ax] / cell) + 1, math.ceil(hi[ax] / cell)) * cell: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(c if ax == 0 else 0, c if ax else 0, 0), plane_no=(1 - ax, ax, 0), dist=1e-5)
    bm.verts.index_update(); v = np.array([x.co[:] for x in bm.verts]); F = [[x.index for x in f.verts] for f in bm.faces]; bm.free(); return v, F
