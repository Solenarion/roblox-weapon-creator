"""Draws the pictures for the effects with numpy, white on transparent so that Studio can give them any colour. Used by: forge.py fx FOLDER name,name
Every picture is a square with a soft rim: nothing is cut off, and it stays readable when small."""
import math, os
import numpy as np
import bpy
from paint import noise, step
N = 256
def _xy(n=N): y, x = np.mgrid[0:n, 0:n]; return (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
def _n(x, y, size, seed): return noise(np.c_[x.ravel(), y.ravel(), np.zeros(x.size)], size, seed).reshape(x.shape)
def glow(): x, y = _xy(); r = np.hypot(x, y); return np.clip(np.exp(-(r / .34) ** 2) * .8 + np.exp(-(r / .12) ** 2) * .6, 0, 1) * (1 - step(.8, 1, r))
def glint(): x, y = _xy(); r = np.hypot(x, y); a = np.exp(-np.abs(x) / .018) * np.exp(-(np.abs(y) / .42) ** 1.4) + np.exp(-np.abs(y) / .018) * np.exp(-(np.abs(x) / .42) ** 1.4); return np.clip(a + np.exp(-(r / .10) ** 2), 0, 1) * (1 - step(.8, 1, r))
def spark(): x, y = _xy(); w = .07 * np.clip(1 - np.abs(y) ** 1.6, 0, 1); return np.clip(np.exp(-(x / np.maximum(w, 1e-3)) ** 2), 0, 1) * (1 - step(.75, .98, np.abs(y)))
def shard(): x, y = _xy(); d = np.abs(x) / .34 + np.where(y > 0, y / .9, -y / .6); f = np.where(x > y * .12, .62, 1.0) * np.where(y > .1 - np.abs(x) * .4, 1, .82); return (1 - step(.93, 1, d)), f
def petal():
    x, y = _xy(); t = (y + .85) / 1.65; w = .56 * np.sin(np.clip(t, 0, 1) ** .8 * math.pi) ** .75; m = (1 - step(-.02, .02, np.abs(x) - w)) * (t > 0) * (t < 1); m = m * (1 - step(0, .03, .16 - np.abs(x) * 1.6 - (.8 - y) * .9)); return m, .72 + .28 * np.clip(t, 0, 1) - .10 * np.exp(-(x / .03) ** 2)
def ember(): x, y = _xy(); r = np.hypot(x, y) + (_n(x, y, .35, 4) - .5) * .35; return 1 - step(.38, .55, r), 1 - .3 * step(.1, .5, r)
def wisp():
    x, y = _xy(); q = x + .22 * np.sin(y * 3.2 + 1) + (_n(x, y, .6, 8) - .5) * .5; a = np.exp(-(q / .28) ** 2) * (1 - step(.35, .95, np.abs(y))); return np.clip(a * (.45 + 1.0 * _n(x * 1.8, y * .8, .3, 3)), 0, 1) * (1 - step(.8, 1, np.abs(x)))
def smoke(): x, y = _xy(); r = np.hypot(x, y); f = _n(x, y, .5, 11) * .6 + _n(x, y, .22, 12) * .4; return np.clip((1 - step(.25, .95, r + (f - .5) * .7)) * (.35 + f), 0, 1) * (1 - step(.85, 1, r))
def ring(): x, y = _xy(); r = np.hypot(x, y); return np.clip(np.exp(-((r - .8) / .035) ** 2) + .45 * np.exp(-((r - .74) / .11) ** 2) * (r < .82), 0, 1) * (1 - step(.93, 1, r))
def bolt():
    x, y = _xy(); rng = np.random.default_rng(5); a = np.zeros_like(x)
    def draw(x0, y0, x1, y1, w, deep):
        nonlocal a; p = [(x0, y0), (x1, y1)]
        for k in range(5): p = [q for i in range(len(p) - 1) for q in (p[i], ((p[i][0] + p[i + 1][0]) / 2 + rng.normal() * .17 / 1.75 ** k, (p[i][1] + p[i + 1][1]) / 2))] + [p[-1]]
        for (ax, ay), (bx, by) in zip(p, p[1:]): h = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2 + 1e-9), 0, 1); d = np.hypot(x - ax - h * (bx - ax), y - ay - h * (by - ay)); a = np.maximum(a, np.exp(-(d / w) ** 2) + .3 * np.exp(-(d / (w * 4)) ** 2))
        if deep:
            for i in (9, 17, 24): s = 1 if rng.random() > .5 else -1; draw(*p[i], p[i][0] + s * .38, p[i][1] - .34, w * .6, False)
    draw(.05, .88, -.05, -.88, .022, True); return np.clip(a, 0, 1) * (1 - step(.85, 1, np.maximum(abs(x), abs(y))))
def trail():
    """For a Trail between BladeBase (bottom) and BladeTip (top): bright at the tip, streaks along the movement."""
    x, y = _xy(); v = (y + 1) / 2; s = _n(x * .12, y, .05, 21) * .6 + _n(x * .3, y, .13, 22) * .4; return np.clip(step(0, .75, v) ** 1.5 * (.25 + 1.1 * s) + np.exp(-((v - .95) / .03) ** 2), 0, 1) * (1 - step(.975, 1, v))
def slash():
    """A crescent that fades to the tail: put it on a flat part, or in a ParticleEmitter with Orientation VelocityPerpendicular."""
    x, y = _xy(512); r = np.hypot(x, y); a = np.arctan2(y, x); f = np.clip((a + 2.5) / 5.0, 0, 1) * (np.abs(a) < 2.5); thick = .30 * np.sin(f * math.pi) ** .8 + 1e-3; inner = .92 - thick; m = step(inner, inner + thick * .55 + .004, r) * (1 - step(.905, .93, r)); st = _n(a * .35, r, .035, 31) * .7 + _n(a * .8, r, .09, 32) * .3; return np.clip(m * (.35 + 1.0 * st) * step(0, .35, f) * (1 - step(.75, 1, f)) + np.exp(-((r - .905) / .012) ** 2) * np.sin(f * math.pi) ** .6, 0, 1)
ALL = {f.__name__: f for f in (glow, glint, spark, shard, petal, ember, wisp, smoke, ring, bolt, trail, slash)}
def draw(folder, names):
    os.makedirs(folder, exist_ok=True); cells = []
    for n in names:
        if n not in ALL: raise SystemExit(f"no picture '{n}'; there are: " + ", ".join(ALL))
        r = ALL[n](); a, f = r if isinstance(r, tuple) else (r, np.ones_like(r)); h = a.shape[0]; q = np.ones((h, h, 4), np.float32); q[..., :3] = np.clip(f, 0, 1)[..., None]; q[..., 3] = np.clip(a, 0, 1); im = bpy.data.images.new("fx_" + n, h, h, alpha=True); im.alpha_mode = "STRAIGHT"; im.pixels.foreach_set(q[::-1].ravel()); im.filepath_raw = f"{folder}/fx_{n}.png"; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im); k = h // 128; cells.append((q[..., :3] * q[..., 3:]).reshape(128, k, 128, k, 3).mean((1, 3)) * (.75, .85, 1) + .06)
    return cells
