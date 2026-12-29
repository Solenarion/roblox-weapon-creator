"""Pictures to judge by: the model at the same place as in the reference, turned views, close-ups, the size in a game, and a ruler for reading the reference."""
import math, os
import numpy as np
import bpy
from mathutils import Matrix, Vector
import paint as painter
DARK = (.115, .115, .14); PX = .01

def read(path):
    im = bpy.data.images.load(path, check_existing=False); w, h = im.size; a = np.zeros(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1].astype(float); bpy.data.images.remove(im); return a[..., :3] * a[..., 3:] + (1 - a[..., 3:]) * .5 if a.shape[2] == 4 and a[..., 3].min() < .99 else a[..., :3]
def write(a, path):
    a = np.clip(a, 0, 1)[::-1]; h, w = a.shape[:2]; im = bpy.data.images.new("look", w, h, alpha=False); q = np.ones((h, w, 4), np.float32); q[..., :3] = a[..., :3]; im.pixels.foreach_set(q.ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im); print("[forge] picture:", path, flush=True)
def resize(a, w, h):
    H, W = a.shape[:2]
    if W >= 2 * w: k = W // w; a = a[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, -1).mean((1, 3)); H, W = a.shape[:2]
    y = np.clip((np.arange(h) + .5) * H / h - .5, 0, H - 1); x = np.clip((np.arange(w) + .5) * W / w - .5, 0, W - 1); y0, x0 = y.astype(int), x.astype(int); y1, x1 = np.minimum(y0 + 1, H - 1), np.minimum(x0 + 1, W - 1); fy, fx = (y - y0)[:, None, None], (x - x0)[None, :, None]
    return (a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx) * (1 - fy) + (a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx) * fy
def fit(a, w, h, bg=DARK): k = min(w / a.shape[1], h / a.shape[0]); b = resize(a, max(1, int(a.shape[1] * k)), max(1, int(a.shape[0] * k))); o = np.ones((h, w, 3)) * bg; y, x = (h - b.shape[0]) // 2, (w - b.shape[1]) // 2; o[y:y + b.shape[0], x:x + b.shape[1]] = b; return o
def grid(cells, cols, gap=6): h, w = cells[0].shape[:2]; rows = math.ceil(len(cells) / cols); o = np.ones((rows * (h + gap) - gap, cols * (w + gap) - gap, 3)) * .3; [o.__setitem__((slice(i // cols * (h + gap), i // cols * (h + gap) + h), slice(i % cols * (w + gap), i % cols * (w + gap) + w)), c) for i, c in enumerate(cells)]; return o

def lights(sc):
    """Even daylight, close to Roblox's own: a soft sky and one sun over the left shoulder of the viewer."""
    wo = bpy.data.worlds.get("forge_sky") or bpy.data.worlds.new("forge_sky"); sc.world = wo; wo.use_nodes = True; nt = wo.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); g = nt.nodes.new("ShaderNodeTexGradient"); r = nt.nodes.new("ShaderNodeValToRGB"); m = nt.nodes.new("ShaderNodeMapping"); c = nt.nodes.new("ShaderNodeTexCoord")
    m.inputs["Rotation"].default_value = (0, math.radians(90), 0); m.inputs["Location"].default_value = (.5, 0, 0); m.inputs["Scale"].default_value = (.5, .5, .5); nt.links.new(c.outputs["Generated"], m.inputs[0]); nt.links.new(m.outputs[0], g.inputs[0]); nt.links.new(g.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); r.color_ramp.elements[0].color = (.32, .33, .38, 1); r.color_ramp.elements[1].color = (.95, .98, 1.05, 1); bg.inputs[1].default_value = .66
    s = bpy.data.objects.get("forge_sun") or bpy.data.objects.new("forge_sun", bpy.data.lights.new("forge_sun", "SUN")); s.data.energy = 1.7; s.data.angle = .15
    if s.name not in sc.objects: sc.collection.objects.link(s)
    s.rotation_euler = Vector((.45, .62, -.64)).to_track_quat("-Z", "Y").to_euler()
def shot(sc, at, toward, width, w, h, samples, up=(0, 0, 1), bg=DARK, lens=None):
    """One picture. at: middle of the view, toward: from there to the camera, width: studs across."""
    cd = bpy.data.cameras.get("forge_cam") or bpy.data.cameras.new("forge_cam"); co = bpy.data.objects.get("forge_cam") or bpy.data.objects.new("forge_cam", cd)
    if co.name not in sc.objects: sc.collection.objects.link(co)
    sc.camera = co; t = Vector(toward).normalized(); far = 60 if lens is None else width / 2 / math.tan(math.radians(lens) / 2); x = Vector(up).cross(t); x = x.normalized() if x.length > 1e-4 else Vector((1, 0, 0)); y = t.cross(x); M = Matrix((x, y, t)).transposed().to_4x4(); M.translation = Vector(at) + t * far; co.matrix_world = M
    cd.type = "ORTHO" if lens is None else "PERSP"; cd.clip_end = 500; cd.sensor_fit = "HORIZONTAL"
    if lens is None: cd.ortho_scale = width
    else: cd.angle = math.radians(lens)
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = int(w), int(h), 100; r.film_transparent = True; sc.cycles.samples = samples; sc.cycles.max_bounces = 2; r.use_persistent_data = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
    try: sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception: sc.cycles.use_denoising = False
    f = os.path.join(bpy.app.tempdir, "forge_shot.png"); r.filepath = f; sc.view_layers[0].update(); k = {"scene": sc.name} if bpy.context.scene != sc else {}; bpy.ops.render.render(write_still=True, **k); im = bpy.data.images.load(f, check_existing=False); a = np.zeros(int(w) * int(h) * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(int(h), int(w), 4)[::-1].astype(float); return a[..., :3] * a[..., 3:] + np.asarray(bg) * (1 - a[..., 3:]), a[..., 3]

def put(obs, w, atlas, spots, depth):
    """Moves the pieces of one atlas so that two named points land on two pixels of the reference."""
    flip = len(spots) > 2 and spots[2]; P = [w.points.get(n) for n, _ in spots[:2]]
    if None in P: raise SystemExit(f"PLACE['{atlas}'] names a point that w.point() did not set")
    f = -1 if flip else 1; p = [complex(f * q[0], q[2]) for q in P]; q = [complex(x, -y) * PX for _, (x, y) in spots[:2]]; a = (q[1] - q[0]) / (p[1] - p[0]); b = q[0] - a * p[0]; k = abs(a); M = Matrix(((a.real * f, 0, -a.imag, b.real), (0, k * f, 0, depth), (a.imag * f, 0, a.real, b.imag), (0, 0, 0, 1)))
    for n, o in obs.items():
        if w.atlas[n] == atlas: o.matrix_world = M
def compare(sc, w, obs, ref, L, samples, clay):
    lights(sc); name = "shape" if clay else "make"
    if not (os.path.isfile(ref) and w.place): print("[forge] no ref.png or no PLACE: only the plain views"); return views(sc, w, obs, L, 6 if clay else samples, True, name="shape_turn" if clay else "turn")
    R = read(ref); H, W = R.shape[:2]; k = min(3, max(1, 1100 / H))
    for i, (atlas, spots) in enumerate(w.place.items()): put(obs, w, atlas, spots, 2 * i)
    lost = [o for n, o in obs.items() if w.atlas[n] not in w.place]; [setattr(o, "hide_render", True) for o in lost]
    a, m = shot(sc, (W * PX / 2, 0, -H * PX / 2), (0, -1, 0), W * PX, W * k, H * k, samples, bg=np.median(np.concatenate([R[0], R[-1]]), 0)); [setattr(o, "hide_render", False) for o in lost]; B = resize(R, a.shape[1], a.shape[0]); write(np.hstack([B, np.ones((a.shape[0], 8, 3)) * .5, a]), f"{L}/{name}_beside.png")
    cells = []
    for c in w.settings.get("beside", []): x0, y0, x1, y1 = c["crop"]; h = 700; b = int(h * (x1 - x0) / (y1 - y0)); ref_ = R[int(y0):int(y1), int(x0):int(x1)]; cells.append((ref_, b, h, c))
    s = m > .5; rim = s & ~(np.roll(s, 2, 0) & np.roll(s, -2, 0) & np.roll(s, 2, 1) & np.roll(s, -2, 1)); O = B.copy() * .85 + .1; O[rim] = (0, 1, 1); write(O, f"{L}/{name}_outline.png")      # the model's outline drawn on the reference
    [setattr(o, "matrix_world", Matrix()) for o in obs.values()]
    if cells:      # details from the reference's own angle, for parts that a flat side view can't show
        side = [o for n, o in obs.items() if w.atlas[n] == "scabbard"]; far = lambda c: [setattr(o, "hide_render", not c.get("scabbard", False)) for o in side]      # scabbard=True in the dict shows the scabbard too
        rows = [far(c) and None or np.hstack([resize(r, b, h), np.ones((h, 8, 3)) * .5, shot(sc, c["at"], c["toward"], c["width"], b, h, samples, up=c.get("up", (0, 0, 1)), bg=np.median(r.reshape(-1, 3), 0))[0]]) for r, b, h, c in cells]; W2 = max(r.shape[1] for r in rows); write(np.vstack([np.hstack([r, np.ones((r.shape[0], W2 - r.shape[1], 3)) * .3]) for r in rows]), f"{L}/{name}_detail.png"); [setattr(o, "hide_render", False) for o in side]
def crop(path, x0, y0, x1, y1, out=""):
    """A part of a picture, enlarged to look at it closely."""
    a = read(path)[int(y0):int(y1), int(x0):int(x1)]; k = min(6, 1400 / max(a.shape[:2])); write(resize(a, int(a.shape[1] * k), int(a.shape[0] * k)), out or os.path.splitext(path)[0] + "_crop.png")
def views(sc, w, obs, L, samples, quick=False, what="", name="turn"):
    lights(sc); [setattr(o, "matrix_world", Matrix()) for o in obs.values()]; A = {}
    for n, o in obs.items(): A.setdefault(w.atlas[n], []).append(o)
    def only(obs2): [setattr(o, "hide_render", o not in obs2) for o in obs.values()]
    def span(os_): v = np.array([o.matrix_world @ Vector(c) for o in os_ for c in o.bound_box]); return v.min(0), v.max(0)
    tilt = Matrix.Rotation(math.radians(90), 4, "Y")
    for k, group in A.items() if what in ("", "turn") else ():      # each group lying down, from four sides
        only(group); lo, hi = span(group); c = (lo + hi) / 2; len_ = (hi - lo)[2] * 1.06; h = max((hi - lo)[0], (hi - lo)[1], len_ * .16) * 1.15; rows = [shot(sc, c, t, len_, 1500, int(1500 * h / len_), samples, up=u)[0] for t, u in (((0, -1, 0), (-1, 0, 0)), ((0, 1, 0), (-1, 0, 0)), ((1, 0, 0), (0, -1, 0)), ((-.65, -.7, .25), (-.7, .65, 0)))]; write(np.vstack(rows), f"{L}/{name}_{k}.png")
    if quick or what == "turn": return only(list(obs.values()))
    cells = []; P = w.points; main = [o for k, g in A.items() if k != "scabbard" for o in g]; only(main); z = lambda n, d: V3(P[n]) if n in P else V3(d)
    tip, base = z("BladeTip", (0, 0, 3)), z("BladeBase", (0, 0, .8)); size = max(1.2, (base.z + .9) * 1.05); spots = [(V3((0, 0, .1)), (-.35, -1, .12), 2.2), (V3((0, 0, .1)), (.6, 1, .2), 2.2), (base, (-.6, -1, .45), 1.3), (base, (.7, -1, -.5), 1.3), (base.lerp(tip, .5), (-.4, -1, .2), 1.6), (tip - V3((0, 0, .45)), (-.4, -1, .2), 1.3)] + ([(z("Pommel", (0, 0, 0)), (-.5, -1, -.35), 1.1)] if "Pommel" in P else [])
    if what == "game": spots, w.settings = [], {}
    for at, t, wd in w.settings.get("closeups", []) or spots: cells.append(shot(sc, at, t, wd, 620, 620, samples)[0])
    if "scabbard" in A and what != "game":
        only(A["scabbard"]); lo, hi = span(A["scabbard"]); c = (lo + hi) / 2
        for q in (.86, .14): cells.append(shot(sc, (c[0], c[1], lo[2] + (hi - lo)[2] * q), (-.45, -1, .2), 1.6, 620, 620, samples)[0])
    if cells: write(grid(cells, 4), f"{L}/close.png")
    if what == "close": return only(list(obs.values()))
    only(main); lo, hi = span(main); c = (lo + hi) / 2; g = [shot(sc, c, (-.3, -1, .35), 16 * f, 480, 270, samples, bg=b)[0] for b in ((.45, .62, .82), (.10, .10, .13)) for f in (.8, 1.8)]; write(grid([np.repeat(np.repeat(x, 2, 0), 2, 1) for x in g], 2), f"{L}/game.png"); only(list(obs.values()))      # as large as on a screen from about 12 and 28 studs away
def V3(p): return Vector(p)

def measure(path, x0, y0, x1, y1, half=60, out=""):
    """A straight strip along the line, start at the left, with ticks every 5% (long every 10%) and, printed, what lies across the line at 21 places."""
    a = read(path); H, W = a.shape[:2]; p0, p1 = np.array([x0, y0]), np.array([x1, y1]); L = np.linalg.norm(p1 - p0); t = (p1 - p0) / L; n = np.array([t[1], -t[0]]); half = int(half); k = min(4., max(1., 1800 / (L * 1.1)))
    def sample(p): x, y = np.clip(p[..., 0], 0, W - 1.001), np.clip(p[..., 1], 0, H - 1.001); i, j = x.astype(int), y.astype(int); fx, fy = (x - i)[..., None], (y - j)[..., None]; return (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy
    s = np.arange(-.05 * L, 1.05 * L, 1 / k); u = np.arange(half, -half, -1 / k); g = p0 + s[None, :, None] * t + u[:, None, None] * n; strip = sample(g); bar = np.ones((46, len(s), 3)) * .12
    for q in range(0, 21): x = int((q * .05 * L + .05 * L) * k); bar[:(34 if q % 10 == 0 else 24 if q % 2 == 0 else 12), max(0, x - 1):x + 1] = (1, 1, 1) if q % 2 == 0 else (.6, .6, .6); strip[:, x:x + 1] = strip[:, x:x + 1] * .6 + .4 * np.array((0, 1, 1)) if q % 2 == 0 else strip[:, x:x + 1]
    m = int(half * k); strip[m:m + 1] = strip[m:m + 1] * .6 + .4 * np.array((0, 1, 1)); out = out or os.path.splitext(path)[0] + "_strip.png"; write(np.vstack([strip, bar]), out)
    print(f"[forge] the line is {L:.1f} px. Offsets are parts of its length; + is left of the walking direction (the top of the strip). Each run: from..to #colour")
    for q in range(21):
        f = q / 20; c = sample(p0 + t * f * L + np.arange(half, -half, -.5)[:, None] * n); runs = [[0, 0]]
        for i in range(1, len(c)):
            if np.abs(c[i] - c[runs[-1][0]:i].mean(0)).max() > .13: runs.append([i, i])
            runs[-1][1] = i
        r = [x for x in runs if x[1] - x[0] >= 3]; print(f"  {f:4.2f} " + "  ".join(f"{(half - x[0] * .5) / L:+.3f}..{(half - x[1] * .5) / L:+.3f} #" + "".join(f"{int(v * 255 + .5):02x}" for v in np.median(c[x[0]:x[1] + 1], 0)) for x in r))
