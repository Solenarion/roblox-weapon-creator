"""Paints a weapon. forge.py first bakes what a painter has to know of every texel (place, direction, edges, hollows), and this file turns that into colour with numpy.
So changing a colour or a pattern takes seconds and needs no new bake.

A paint, w.paints["gold"] = dict(...); only base is required:
  base, light, dark   '#rrggbb'. light goes on edges and on planes turned to the light, dark in hollows and on planes turned away. Left out: made from base.
  metal, rough        0..1, for Roblox's metalness and roughness maps
  emit                0..1, glows (white in the emissive mask); emit_edge the same for sharp edges only
  facet               how strongly planes get their own tone, 0..1 (.5); this makes the hand-painted look. steps: 0 smooth, 2-4 hard cel tones
  contrast            how much small slopes count for facet (2.2); higher sets the two sides of a flat blade further apart
  edge                strength of the light line on sharp edges (.7); its width in studs is w.settings['edge_width'] (.02) for the whole weapon
  line                a crisp thin line on every edge where planes meet: a colour, or True for the light one. For crystals, cut stones, faceted guards; line_width (.0105), line_angle (24 degrees), line_amount (.85)
  ao                  strength of the shade in hollows (.6)
  ramp                [(0, '#..'), (1, '#..')] colours from the start to the end of each part, over base; ramp_by='z' takes the whole height of the weapon, 't' the width of a blade (-1 back, 1 edge)
  glint               slanted bands of light, as on polished steel or glass, 0..1; glint_size in studs (.5); glint_slant (1)
  grain               fine streaks along the part, 0..1: brushed metal, thread, wood. noise: soft blotches, 0..1; noise_size in studs (.25)
  vary                small difference in tone between parts of the same paint, 0..1

A rule draws patterns: w.rules["steel"] = lambda p: ..., where p is a Texels (below). Lines and shapes are drawn in the part's own flat space (p.s along, p.t across).
"""
import math, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np

def rgb(c):
    if isinstance(c, str): c = c.lstrip("#"); return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.asarray(c, float)
def step(a, b, x): d = np.asarray(b - a); x = np.clip((x - a) / np.where(d == 0, 1e-9, d), 0, 1); return x * x * (3 - 2 * x)
def lin(c): return np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)
def tint(c, by): c = rgb(c); m = c.mean(); return np.clip((c * (1 + by) + by * .10) if by > 0 else (m + (c - m) * 1.15) * (1 + by) + np.array([-.01, -.01, .02]) * -by, 0, 1)
def _hash(i, seed): x = np.sin(i[..., 0] * 127.1 + i[..., 1] * 311.7 + i[..., 2] * 74.7 + seed * 53.3) * 43758.5453; return x - np.floor(x)
def noise(p, size=.25, seed=0):
    """Smooth value noise, 0..1, at points (n, 3)."""
    q = np.asarray(p, float) / size; i = np.floor(q); f = q - i; f = f * f * (3 - 2 * f); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + _hash(i + (a, b, c), seed) * (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
    return r

class Texels:
    """All texels of one paint. s: studs along the part; t: across (blade: -1 back .. 1 edge; body and ribbon: 0..1 round it, 0 = middle of the front; plate: studs across);
    f: 0..1 along the part; pos, n: place and direction (n x 3); side: 1 front, -1 back; edge, ao: 0..1; id: number of the part. col (n x 3), emit, rough, metal: yours to change."""
    def __init__(p, **k): p.__dict__.update(k)
    def mix(p, mask, colour, amount=1.0): m = (np.clip(mask, 0, 1) * amount)[:, None]; p.col = p.col * (1 - m) + rgb(colour) * m; return p
    def glow(p, mask, amount=1.0): p.emit = np.maximum(p.emit, np.clip(mask, 0, 1) * amount); return p
    def metalness(p, mask, metal, rough): m = np.clip(mask, 0, 1); p.metal = p.metal * (1 - m) + metal * m; p.rough = p.rough * (1 - m) + rough * m; return p
    def flat(p, x=None, y=None): return np.c_[p.s if y is None else y, p.t if x is None else x]
    # distances in studs, minus is inside; q = points (along, across), both in studs. On a blade across = p.pos[:, 0] or p.t * half width
    @staticmethod
    def line(q, points, closed=False):
        P = np.asarray(points, float); P = np.vstack([P, P[:1]]) if closed else P; long = len(P) > 6; d = np.full(len(q), .25 if long else 9e9)
        for a, b in zip(P, P[1:]):      # a long line: every piece looks only at the texels near it, farther ones get .25
            i = np.flatnonzero(((q > np.minimum(a, b) - .25) & (q < np.maximum(a, b) + .25)).all(1)) if long else slice(None); r = q[i] - a; ab = b - a; h = np.clip((r @ ab) / max(ab @ ab, 1e-12), 0, 1); d[i] = np.minimum(d[i], np.linalg.norm(r - h[:, None] * ab, axis=1))
        return d
    @staticmethod
    def shape(q, points):
        P = np.asarray(points, float); d = Texels.line(q, P, True); ins = np.zeros(len(q), bool)
        for a, b in zip(P, np.roll(P, -1, 0)): c = (a[1] > q[:, 1]) != (b[1] > q[:, 1]); ins ^= c & (q[:, 0] < (b[0] - a[0]) * (q[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
        return np.where(ins, -d, d)
    @staticmethod
    def dot(q, at, r): return np.linalg.norm(q - np.asarray(at, float), axis=1) - r
    def ink(p, d, width, soft=None): """1 on a line of this width (or inside a shape with width 0), soft at the rim by about a texel."""; a = soft or p.texel; return 1 - step(-a / 2, a / 2, d - width / 2)
    def noise(p, size=.25, seed=0, stretch=(1, 1, 1)): return noise(p.pos * np.asarray(stretch, float), size, seed)

    # ready motifs. q = sp.flat(p), at = (along, across), sizes in studs; each works only on the texels near it
    def _at(p, i, mask, colour, amount=1.): m = (np.clip(mask, 0, 1) * amount)[:, None]; p.col[i] = p.col[i] * (1 - m) + (rgb(colour) if isinstance(colour, str) else colour) * m
    def _near(p, q, at, r): i = np.flatnonzero((np.abs(q - np.asarray(at, float)) < r).all(1)); return i, q[i] - np.asarray(at, float)
    def flower(p, q, at, r, turn=0., colour="#ead0fb", deep="#9c66d4", rim="#24106a", petals=5):
        """A cherry blossom with shaded petals, a dark rim and a light heart."""
        i, v = p._near(q, at, r * 1.4); R = np.hypot(*v.T); a = (np.arctan2(v[:, 1], v[:, 0]) / math.tau * petals + turn) % 1; k = np.abs(np.sin(a * math.pi)) ** .5; k = k * (1 - .2 * np.exp(-((a - .5) / .075) ** 2)); d = (R - r * (.3 + .7 * k)) * .8; f = np.clip(R / r, 0, 1)[:, None]
        p._at(i, p.ink(d, .016), rim); p._at(i, p.ink(d, 0), (rgb(deep) * (1 - f) + rgb(colour) * f) * (1 - .3 * np.abs(a - .5)[:, None])); p._at(i, p.ink(R - r * .17, 0), rim); p._at(i, p.ink(R - r * .08, 0), "#fff4ff"); return p
    def leaf(p, q, at, angle, length, width, colour="#7850b4", rim="#1a0c55"):
        """A leaf with a light and a dark half; angle in degrees from the direction of the tip."""
        i, v = p._near(q, at, length); c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle)); x, y = v[:, 0] * c + v[:, 1] * s, v[:, 1] * c - v[:, 0] * s; d = np.where(np.abs(x) < length / 2, np.abs(y) - width / 2 * np.sin(np.clip(x / length + .5, 0, 1) ** .8 * math.pi), 1.); p._at(i, p.ink(d, .012), rim); p._at(i, p.ink(d, 0), np.clip(rgb(colour) * np.where(y > 0, 1.2, .8)[:, None], 0, 1)); return p
    def spark(p, q, at, r, colour="#ffffff", glow=.6, slim=1.):
        """A four-pointed star that glows."""
        i, v = p._near(q, at, r); v = np.abs(v) / r; m = np.clip((1 - np.sqrt(v[:, 0] / slim) - np.sqrt(v[:, 1])) / .14, 0, 1); p._at(i, m, colour); p.emit[i] = np.maximum(p.emit[i], m * glow); return p
    def vine(p, q, points, width=.014, colour="#9a78c6", rim="#1a0c55", light="#d8c2f0"):
        """A flowing stem through the points, with a dark rim and a light middle. Draw it before its flowers and leaves."""
        from kit import smooth; d = p.line(q, smooth(points, max(8, 3 * len(points)))); i = np.flatnonzero(d < width + .04); d = d[i]; p._at(i, p.ink(d, width + .012), rim, .85); p._at(i, p.ink(d, width), colour); p._at(i, p.ink(d, width * .35), light); return p

def outlines(p, parts, paint):
    """Crisp light lines on the sharp edges, from the geometry itself. Paint keys: line (a colour, or True for the light one), line_width, line_angle, line_amount."""
    lim = math.cos(math.radians(paint.get("line_angle", 24))); col = paint["line"] if isinstance(paint["line"], str) else paint.get("light") or tint(paint["base"], .6); no = np.round(p.id).astype(int); wd = paint.get("line_width", .0105)
    for k in np.unique(no):
        part = parts[k]; i = np.flatnonzero(no == k); q = p.pos[i]; d = np.full(len(i), 9.); e = {}; N = []
        for j, f in enumerate(part.f):
            c = part.v[f]; m = np.cross(c, np.roll(c, -1, 0)).sum(0); N.append(m / (np.linalg.norm(m) + 1e-12))
            for a, b in zip(f, f[1:] + f[:1]): e.setdefault((min(a, b), max(a, b)), []).append(j)
        for (a, b), f in e.items():
            if len(f) != 2 or N[f[0]] @ N[f[1]] >= lim: continue
            a, b = part.v[a], part.v[b]; n = np.flatnonzero(((q > np.minimum(a, b) - .05) & (q < np.maximum(a, b) + .05)).all(1)); r = q[n] - a; ab = b - a; h = np.clip(r @ ab / max(ab @ ab, 1e-12), 0, 1); d[n] = np.minimum(d[n], np.linalg.norm(r - h[:, None] * ab, axis=1))
        p._at(i, p.ink(d, wd), rgb(col) if isinstance(col, str) else col, paint.get("line_amount", .85))

LIGHT = np.array([-.45, -.62, .64], np.float32)
def colour(paint, p):
    """The standard look of a paint; fills p.col, p.emit, p.rough, p.metal."""
    g = lambda k, d: paint.get(k, d); base = rgb(paint["base"]); hi = rgb(paint["light"]) if "light" in paint else tint(base, .55); lo = rgb(paint["dark"]) if "dark" in paint else tint(base, -.55); n = len(p.s); c = np.tile(base, (n, 1))
    if "ramp" in paint:
        q = {"f": p.f, "z": p.zf, "t": (p.t + 1) / 2}[g("ramp_by", "f")]; r = paint["ramp"]; c = np.c_[tuple(np.interp(q, [a for a, _ in r], [rgb(x)[i] for _, x in r]) for i in range(3))]; m = c.mean(1, keepdims=True)
        if "light" not in paint: hi = np.clip(c * 1.35 + .12, 0, 1)
        if "dark" not in paint: lo = np.clip((m + (c - m) * 1.15) * .45, 0, 1)
    hi, lo = np.broadcast_to(hi, (n, 3)), np.broadcast_to(lo, (n, 3)); k = g("contrast", 2.2); nn = p.n * np.c_[np.full(n, k), p.side if g("both_lit", True) else np.ones(n), np.full(n, k)]; nn = nn / np.linalg.norm(nn, axis=1, keepdims=True)      # the back is lit like the front, so both sides read well
    L = nn @ (LIGHT / np.linalg.norm(LIGHT)); x = np.clip((L - .28) / .72, -1, 1); k = g("steps", 0)
    if k: x = np.round((x + 1) / 2 * k) / k * 2 - 1
    F = g("facet", .5); c = c + (hi - c) * (np.maximum(x, 0) * F)[:, None]; c = c + (lo - c) * (np.maximum(-x, 0) ** .8 * F)[:, None]
    if g("vary", 0): v = _hash(np.c_[p.id, p.id * 0, p.id * 0], 3) - .5; c = np.clip(c * (1 + v[:, None] * g("vary", 0)), 0, 1)
    if g("noise", 0): v = noise(p.pos, g("noise_size", .25), 1) * .65 + noise(p.pos, g("noise_size", .25) / 2.7, 2) * .35 - .5; c = c + np.where(v[:, None] > 0, hi - c, lo - c) * (np.abs(v) * 2 * g("noise", 0))[:, None]
    if g("grain", 0): u = p.t * g("grain_count", 26); v = noise(np.c_[u, p.s * .5, p.id], .8, 5) - .5; c = c + np.where(v[:, None] > 0, hi - c, lo - c) * (np.abs(v) * 2 * g("grain", 0))[:, None]
    if g("glint", 0):
        q = (p.s + p.t * g("glint_slant", 1) * .16 * p.side) / g("glint_size", .5); v = noise(np.c_[q, p.side * 7, p.t * 0], 1, 9); b = step(.54, .57, v) * .6 + step(.68, .71, v) * .4; c = c + (hi - c) * (b * g("glint", 0))[:, None]
    c = c + (lo - c) * ((1 - p.ao) * g("ao", .6))[:, None]; e = np.clip(p.edge * g("edge", .7), 0, 1); c = c + (hi - c) * e[:, None]
    p.col = np.clip(c, 0, 1); p.emit = np.full(n, float(g("emit", 0))); p.emit = np.maximum(p.emit, p.edge * g("emit_edge", 0)); p.metal = np.full(n, float(g("metal", 0))); p.rough = np.full(n, float(g("rough", .6)))

def paint(w, maps, size):
    """maps: dict of (H, W, k) arrays at the size of the bake -> colour (sRGB), rough, metal, emit at `size`, and the mask of used texels."""
    H, W = maps["a"].shape[:2]; used = maps["b"][..., 2] > .5; ids = np.round(maps["b"][..., 0]).astype(int); C = np.zeros((H, W, 3)); X = np.zeros((H, W, 3)); names = maps["paints"]; zlo, zhi = maps["z"]
    def one(i, name):
        m = used & (ids == i)
        if not m.any(): return
        if name not in w.paints: raise SystemExit(f"the paint '{name}' is used but not in w.paints")
        a, b, n, pos = maps["a"][m], maps["b"][m], maps["n"][m], maps["pos"][m]; n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        e = maps["edge"][m][:, 0]; p = Texels(s=a[:, 0], t=a[:, 1], f=a[:, 2], id=b[:, 1], n=n, pos=pos, side=np.where(pos[:, 1] <= 0, 1., -1.), ao=np.clip(maps["edge"][m][:, 1], 0, 1), edge=step(.02, .16, e) * step(.25, .6, maps["edge"][m][:, 1]), zf=(pos[:, 2] - zlo) / max(zhi - zlo, 1e-6), texel=maps["texel"], name=name)
        colour(w.paints[name], p)
        if name in w.rules: w.rules[name](p)
        if w.paints[name].get("line"): outlines(p, maps["parts"], w.paints[name])
        C[m] = np.clip(p.col, 0, 1); X[m] = np.c_[np.clip(p.rough, .02, 1), np.clip(p.metal, 0, 1), np.clip(p.emit, 0, 1)]
    with ThreadPoolExecutor(min(6, os.cpu_count() or 2)) as pool: list(pool.map(one, range(len(names)), names))      # each paint has texels of its own
    k = H // size; M = used.astype(float)
    def small(a): a = a * M[..., None]; q = a.reshape(size, k, size, k, -1).sum((1, 3)); g = M.reshape(size, k, size, k).sum((1, 3))[..., None]; return q / np.maximum(g, 1e-9), g[..., 0] > 0
    col, mask = small(lin(C)); ext, _ = small(X); col = np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-9) ** (1 / 2.4) - .055)
    return spread(np.dstack([col, ext]), mask, 12), mask
def spread(a, mask, n):
    """Colours run out over the empty texels, so that no seam shows when Roblox shrinks the picture."""
    a = a.copy(); m = mask.copy(); H, W = m.shape
    for _ in range(n):
        near = np.zeros_like(m); near[1:] |= m[:-1]; near[:-1] |= m[1:]; near[:, 1:] |= m[:, :-1]; near[:, :-1] |= m[:, 1:]; y, x = np.nonzero(near & ~m)
        if not len(y): break
        s = 0; c = 0
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): j, i = np.clip(y + dy, 0, H - 1), np.clip(x + dx, 0, W - 1); k = m[j, i][:, None]; s = s + a[j, i] * k; c = c + k
        a[y, x] = s / c; m[y, x] = True
    a[~m] = a[mask].mean(0) if mask.any() else 0; return a
