"""Builds, paints, shows and exports a weapon. Runs inside Blender (4.2 or newer); needs nothing installed.

In the background:   "<blender>" -b --factory-startup -P forge.py -- <command> FOLDER [options]
In an open Blender (through a Blender MCP tool that runs Python, so the person can watch):
    import sys; sys.path.insert(0, r"<this folder>"); sys.modules.pop("forge", None); import forge; forge.main(["make", r"FOLDER"])

FOLDER is the weapon's own project folder. It holds weapon.py (see references/modeling.md) and ref.png, the approved picture.
  measure IMAGE x0 y0 x1 y1 [--half PX] [--out FILE]   straightens a part of a picture along a line, with a ruler: read widths, corners and colours from it
  crop IMAGE x0 y0 x1 y1 [--out FILE]   a part of a picture, enlarged
  shape FOLDER      only the form, in plain colours, next to the reference. Quick; use it until the silhouette is right
  make FOLDER       form + paint + pictures in FOLDER/look
  views FOLDER      more angles: turn, close-ups, the size in a game (--only close, turn or game for one of them)
  check FOLDER      triangles, holes, thin or turned faces, unused texture, against Roblox's limits
  export FOLDER     FOLDER/roblox: weapon.glb, weapon.fbx, the pictures and weapon.json for Studio
  fx FOLDER glow,petal,trail   draws pictures for the effects in FOLDER/roblox (fxart.py lists them; 'all' for every one)
  tool FOLDER [FOLDER ...] [--wear hip,back,none]   after export: one 1_tool.luau and one 2_effects.luau for all these weapons, in the first folder
Options: --size 1024 (texture), --samples 12 (pictures), --final 1 (textures at full quality, as export and views always do)
"""
import hashlib, importlib, importlib.util, json, math, os, sys, time
import warnings; warnings.filterwarnings("ignore", category=DeprecationWarning)
import numpy as np
import bpy, bmesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE) if HERE not in sys.path else None; sys.dont_write_bytecode = True
import kit, paint as painter, look
for _m in (kit, painter, look): importlib.reload(_m)

LIMIT_MESH = 20000      # Roblox: triangles a mesh, create.roblox.com/docs/art/modeling/specifications
def say(*a): print("[forge]", *a, flush=True)
def scene(name):
    """A scene of our own; whatever else is open in Blender stays as it is."""
    n = "Forge " + name; sc = bpy.data.scenes.get(n) or bpy.data.scenes.new(n)
    for o in list(sc.objects): bpy.data.objects.remove(o, do_unlink=True)
    for w in bpy.context.window_manager.windows: w.scene = sc
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.view_settings.view_transform = "Standard"; sc.unit_settings.scale_length = 1.0; return sc
def ctx(sc, obs, active=None):
    k = dict(scene=sc, view_layer=sc.view_layers[0], active_object=active or obs[0], object=active or obs[0], selected_objects=obs, selected_editable_objects=obs)
    if bpy.context.window_manager.windows: k["window"] = bpy.context.window_manager.windows[0]; k["screen"] = k["window"].screen
    for o in sc.objects: o.select_set(o in obs, view_layer=sc.view_layers[0])
    sc.view_layers[0].objects.active = active or obs[0]; return bpy.context.temp_override(**k)
def load(C):
    f = os.path.join(C, "weapon.py")
    if not os.path.isfile(f): raise SystemExit("no weapon.py in " + C)
    sp = importlib.util.spec_from_file_location("the_weapon", f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); w = kit.Weapon(getattr(m, "NAME", os.path.basename(C))); m.build(w); w.place = getattr(m, "PLACE", {}); return w
def mesh_of(parts, paints, name, cut=2.2):
    """One Blender mesh of many parts, with everything the painter needs on its corners."""
    V, F, base = [], [], 0; uv, a, b, mat, auto = [], [], [], [], []
    for pid, p in enumerate(parts):
        V.append(p.v); s = np.array([x[0] for q in p.st for x in q]); lo, hi = s.min(), s.max()
        for i, f in enumerate(p.f):
            F.append([k + base for k in f]); mat.append(paints.index(p.m[i])); auto.append(p.uv is None)
            if p.uv is None: uv += [(0, 0)] * len(f)
            else: n = max(1, math.ceil((hi - lo) / cut)); k = min(n - 1, int((np.mean([x[0] for x in p.st[i]]) - lo) / max(hi - lo, 1e-9) * n)); uv += [(x + 40 * k + 200 * pid, y) for x, y in p.uv[i]]
            a += [(x + 64, y + 64, (x - lo) / max(hi - lo, 1e-9)) for x, y in p.st[i]]; b += [(mat[-1], pid, 1)] * len(f)
        base += len(p.v)
    me = bpy.data.meshes.new(name); me.from_pydata(np.vstack(V).tolist(), [], F); me.update(); u = me.uv_layers.new(name="UV"); u.data.foreach_set("uv", np.array(uv, np.float32).ravel())
    for k, x in (("fa", a), ("fb", b)): me.attributes.new(k, "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", np.array(x, np.float32).ravel())
    me.attributes.new("auto", "BOOLEAN", "FACE").data.foreach_set("value", auto); me.polygons.foreach_set("material_index", mat); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(32)); return me
def unwrap(sc, ob, size):
    me = ob.data; auto = np.zeros(len(me.polygons), bool); me.attributes["auto"].data.foreach_get("value", auto)
    with ctx(sc, [ob]):
        bpy.ops.object.mode_set(mode="EDIT"); sc.tool_settings.use_uv_select_sync = False; sc.tool_settings.mesh_select_mode = (False, False, True)
        if auto.any():
            bm = bmesh.from_edit_mesh(me); bm.faces.ensure_lookup_table()
            for f in bm.faces: f.select_set(bool(auto[f.index]))
            bmesh.update_edit_mesh(me); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0)
        bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION", margin=5 / size, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UV"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); T = [(tuple(p.loop_indices), p.area) for p in me.polygons]; A = sum(abs(kit.area(uv[list(i)])) for i, _ in T); S = sum(x for _, x in T); return math.sqrt(A / max(S, 1e-9)) * size, A      # texels a stud, share of the picture used
def raster(me, n):
    """Place, direction and the painter's own data for every texel, drawn triangle by triangle: a fraction of the time of a bake."""
    me.calc_loop_triangles(); T = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("loops", T); T = T.reshape(-1, 3); L = len(me.loops)
    def get(c, k, m): q = np.zeros(m * L if c is not co else m * len(me.vertices), np.float32); c.foreach_get(k, q); return q.reshape(-1, m)
    co = me.vertices; vi = np.zeros(L, np.int32); me.loops.foreach_get("vertex_index", vi); D = np.hstack([get(me.attributes["fa"].data, "vector", 3), get(me.attributes["fb"].data, "vector", 3), get(me.corner_normals, "vector", 3), get(co, "co", 3)[vi]]); uv = get(me.uv_layers["UV"].data, "uv", 2).astype(float) * n
    out = np.zeros((n, n, 12), np.float32); P = uv[T]; e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; lo = np.clip(np.floor(P.min(1) - .5), 0, n - 1).astype(int); hi = np.clip(np.ceil(P.max(1) + .5), 1, n).astype(int); D = D[T]; g = np.arange(n) + .5
    for i in np.flatnonzero(np.abs(det) > 1e-9):
        (x0, y0), (x1, y1) = lo[i], hi[i]; dx = g[x0:x1][None] - P[i, 0, 0]; dy = g[y0:y1][:, None] - P[i, 0, 1]; u = (dx * e2[i, 1] - dy * e2[i, 0]) / det[i]; v = (dy * e1[i, 0] - dx * e1[i, 1]) / det[i]; m = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001)
        if m.any(): u, v = u[m][:, None], v[m][:, None]; out[y0:y1, x0:x1][m] = D[i, 0] * (1 - u - v) + D[i, 1] * u + D[i, 2] * v
    return {"a": out[..., :3] - (64, 64, 0), "b": out[..., 3:6], "n": out[..., 6:9], "pos": out[..., 9:12]}
def bake(sc, ob, size, samples, edge):
    """What the painter must know: place and direction (raster), edges and hollows (measured by Cycles)."""
    img = raster(ob.data, size); ma = bpy.data.materials.new("forge_bake"); ma.use_nodes = True; nt = ma.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); tx = nt.nodes.new("ShaderNodeTexImage"); nt.links.new(em.outputs[0], out.inputs[0]); nt.nodes.active = tx; geo = nt.nodes.new("ShaderNodeNewGeometry")
    N = nt.nodes.new; me = ob.data; keep = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", keep); me.materials.clear(); me.materials.append(ma); me.polygons.foreach_set("material_index", np.zeros(len(keep), np.int32)); me.update()
    bv = N("ShaderNodeBevel"); bv.samples = 8; bv.inputs["Radius"].default_value = edge; dt = N("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; nt.links.new(bv.outputs[0], dt.inputs[0]); nt.links.new(geo.outputs["Normal"], dt.inputs[1]); iv = N("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1; nt.links.new(dt.outputs["Value"], iv.inputs[1]); ao = N("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = edge * 9; cb = N("ShaderNodeCombineXYZ"); nt.links.new(iv.outputs[0], cb.inputs[0]); nt.links.new(ao.outputs["AO"], cb.inputs[1])
    src = {"edge": cb.outputs[0]}
    hidden = [o for o in sc.objects if o is not ob]; [setattr(o, "hide_render", True) for o in hidden]; ob.hide_render = False
    full = size
    for k, s in src.items():
        size = full // 2 if k == "edge" else full      # soft and slow to measure: half the size is enough
        im = bpy.data.images.new("forge_" + k, size, size, alpha=False, float_buffer=True, is_data=True); im.generated_color = (0, 0, 0, 0); tx.image = im
        nt.links.new(s, em.inputs["Color"]); sc.cycles.samples = samples if k == "edge" else 1; sc.cycles.use_denoising = False; sc.render.bake.margin = 0; sc.render.bake.use_clear = True; sc.render.bake.use_selected_to_active = False
        with ctx(sc, [ob]): bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True)
        q = np.zeros(size * size * 4, np.float32); im.pixels.foreach_get(q); q = q.reshape(size, size, 4)[..., :3]; img[k] = spread_up(q, full); bpy.data.images.remove(im)
    [setattr(o, "hide_render", False) for o in hidden]; me.materials.clear(); bpy.data.materials.remove(ma); me.polygons.foreach_set("material_index", keep); return img
def spread_up(q, full):
    """The half-size edge map at full size; its empty rim is filled first, so that no hollow appears along a seam."""
    m = q.max(2) > 0; q = painter.spread(q, m, 3); return np.repeat(np.repeat(q, 2, 0), 2, 1)
def picture(name, a, data=False):
    h, w = a.shape[:2]; im = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=False, is_data=data)
    if tuple(im.size) != (w, h): im.scale(w, h)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"; q = np.ones((h, w, 4), np.float32); q[..., :3] = a; im.pixels.foreach_set(q.ravel()); im.update(); return im
def save(a, path, data=False): im = picture("forge_save", a, data); im.filepath_raw = path; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
def material(name, R, atlas, glows, strength):
    """The material Roblox reads: every picture is a file and goes straight into its own socket."""
    ma = bpy.data.materials.get(name) or bpy.data.materials.new(name); ma.use_nodes = True; nt = ma.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bs.outputs[0], out.inputs[0])
    for kind, socket in (("color", "Base Color"), ("roughness", "Roughness"), ("metalness", "Metallic")) + ((("emissive", None),) if glows else ()):
        f = f"{R}/{atlas}_{kind}.png"; old = bpy.data.images.get(f"{atlas}_{kind}.png")
        if old: bpy.data.images.remove(old)
        im = bpy.data.images.load(f, check_existing=False); im.name = f"{atlas}_{kind}.png"; im.colorspace_settings.name = "sRGB" if kind == "color" else "Non-Color"; t = nt.nodes.new("ShaderNodeTexImage"); t.image = im
        if socket: nt.links.new(t.outputs[0], bs.inputs[socket])
        if kind == "color": c = t
        if kind == "emissive": mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; mx.inputs[1].default_value = strength; nt.links.new(c.outputs[0], bs.inputs["Emission Color"]); nt.links.new(t.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[0], bs.inputs["Emission Strength"])
    return ma
def plain(name, colour):
    ma = bpy.data.materials.new(name); ma.use_nodes = True; b = ma.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*painter.lin(painter.rgb(colour)), 1); b.inputs["Roughness"].default_value = .55; return ma

def unpack(f, n):
    out = {}
    for k in ("a", "b", "n", "pos", "edge"): q = np.zeros((n * n, 3), np.float32); q[f["at"]] = f[k]; out[k] = q.reshape(n, n, 3)
    return out
def build(C, size=1024, samples=24, colour=True, reuse=False, sup=2):
    """weapon.py -> objects in our own scene, one a piece. Gives (weapon, scene, {piece: object}, facts)."""
    t = time.time(); w = load(C); sc = scene(w.name); W = os.path.join(C, "work"); L = os.path.join(C, "look"); [os.makedirs(x, exist_ok=True) for x in (W, L)]
    paints = sorted({m for p in w.parts for m in p.m}); missing = [m for m in paints if m not in w.paints]
    if missing: raise SystemExit("used but not in w.paints: " + ", ".join(missing))
    facts = {"triangles": {}, "atlas": {}}; obs = {}; swatches = [plain("forge_" + m, w.paints[m].get("base") or w.paints[m]["ramp"][0][1]) for m in paints] if not colour else None
    for atlas in dict.fromkeys(w.atlas[p.piece] for p in w.parts):
        parts = [p for p in w.parts if w.atlas[p.piece] == atlas]; me = mesh_of(parts, paints, atlas, w.settings.get("uv_cut", 2.2)); ob = bpy.data.objects.new(atlas, me); sc.collection.objects.link(ob)
        if colour:
            key = hashlib.md5(b"".join(p.v.tobytes() + repr((p.f, p.m, p.st, p.uv, p.piece)).encode() for p in parts) + repr((size, samples, sup, w.settings.get("uv_cut"), w.settings.get("edge_width"), paints)).encode() + open(os.path.join(HERE, "forge.py"), "rb").read()).hexdigest(); f = os.path.join(W, atlas + ".npz"); old = np.load(f, allow_pickle=False) if reuse and os.path.isfile(f) else None
            if old is not None and str(old["key"]) == key: maps = unpack(old, size * sup); me.uv_layers["UV"].data.foreach_set("uv", old["uv"]); dens, used = old["dens"]
            else:
                dens, used = unwrap(sc, ob, size); maps = bake(sc, ob, size * sup, samples, w.settings.get("edge_width", .02)); uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UV"].data.foreach_get("uv", uv); np.savez(f, key=key, uv=uv, dens=(dens, used), at=np.flatnonzero(maps["b"][..., 2] > .5), **{k: v[maps["b"][..., 2] > .5].astype(np.float32) for k, v in maps.items()})
            allz = np.vstack([p.v for p in parts])[:, 2]; maps.update(paints=paints, parts=parts, z=(allz.min(), allz.max()), texel=1 / max(dens, 1e-6)); q, mask = painter.paint(w, maps, size); col, ext = q[..., :3], q[..., 3:]; say(f"{atlas}: form measured and painted, {time.time() - t:.1f} s"); facts["atlas"][atlas] = {"texels a stud": round(float(dens)), "picture used": f"{used * 100:.0f}%", "glows": bool(ext[..., 2].max() > .01)}
            R = os.path.join(C, "roblox"); os.makedirs(R, exist_ok=True); save(col, f"{R}/{atlas}_color.png"); [save(np.repeat(ext[..., i:i + 1], 3, 2), f"{R}/{atlas}_{n}.png", True) for i, n in enumerate(("roughness", "metalness", "emissive")) if n != "emissive" or ext[..., 2].max() > .01]
            ma = material("forge_" + atlas, R, atlas, facts["atlas"][atlas]["glows"], w.settings.get("glow", 1.5))
        # cut the atlas mesh into its pieces
        owner = np.concatenate([[p.piece] * len(p.f) for p in parts])
        for piece in dict.fromkeys(p.piece for p in parts):
            bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(owner != piece)], context="FACES"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); m2 = bpy.data.meshes.new(piece); bm.to_mesh(m2); bm.free()
            for x in (swatches if not colour else [ma]): m2.materials.append(x)
            if colour: m2.polygons.foreach_set("material_index", np.zeros(len(m2.polygons), np.int32)); m2.update()
            o = bpy.data.objects.new(piece, m2); sc.collection.objects.link(o); obs[piece] = o; facts["triangles"][piece] = sum(len(p.vertices) - 2 for p in m2.polygons)
        bpy.data.objects.remove(ob, do_unlink=True)
    say(f"built in {time.time() - t:.1f} s;", ", ".join(f"{k} {v}" for k, v in facts["triangles"].items()), "triangles, together", sum(facts["triangles"].values()), "|", json.dumps(facts["atlas"])); return w, sc, obs, facts

def check(C, w, obs, facts):
    """Faults that Roblox or a player would notice."""
    bad = []
    for k, n in facts["triangles"].items():
        if n > LIMIT_MESH: bad.append(f"{k}: {n} triangles, Roblox takes {LIMIT_MESH} a mesh at most")
    total = sum(facts["triangles"].values()); budget = w.settings.get("budget", 12000)
    if total > budget: bad.append(f"{total} triangles together, the budget is {budget} (w.settings['budget'])")
    for p in w.parts:
        e = {}
        for f in p.f:
            for a, b in zip(f, f[1:] + f[:1]): e[(a, b)] = e.get((a, b), 0) + 1
        hole = sum(1 for (a, b) in e if (b, a) not in e); twice = sum(1 for n in e.values() if n > 1)
        if hole: bad.append(f"{p.piece}/{p.name}: {hole} open edges (a hole)")
        if twice: bad.append(f"{p.piece}/{p.name}: {twice} edges with faces that point against each other")
        if not np.isfinite(p.v).all(): bad.append(f"{p.piece}/{p.name}: broken points")
    allv = np.vstack([p.v for p in w.parts]); size = np.ptp(allv, axis=0); say("size in studs: %.2f wide, %.2f deep, %.2f high" % tuple(size))
    for n in ("BladeBase", "BladeTip"):
        if n not in w.points: bad.append(f"w.point('{n}', ...) is missing; trails and hits need it")
    seen = set()
    for b in bad:
        if b not in seen: say("MIND:", b); seen.add(b)
    say("check: " + ("nothing wrong" if not bad else f"{len(seen)} kinds of faults")); return bad
def export(C, w, sc, obs, facts):
    R = os.path.join(C, "roblox"); os.makedirs(R, exist_ok=True); o = list(obs.values())
    for x in list(sc.objects):
        if x not in o: bpy.data.objects.remove(x, do_unlink=True)
    k = dict(scene=sc, view_layer=sc.view_layers[0]); wm = bpy.context.window_manager      # the whole of our own scene; exporting a selection crashes Blender 5.3 when a file has more scenes
    if wm.windows: k["window"] = wm.windows[0]
    with bpy.context.temp_override(**k): bpy.ops.export_scene.gltf(filepath=R + "/weapon.glb", export_format="GLB", use_active_scene=True, export_apply=False, export_yup=True, export_animations=False)
    with bpy.context.temp_override(**k): bpy.ops.export_scene.fbx(filepath=R + "/weapon.fbx", use_selection=False, object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", path_mode="COPY", embed_textures=True, bake_anim=False, axis_forward="-Z", axis_up="Y")
    pieces = {}
    for k, x in obs.items():
        v = np.array([q.co[:] for q in x.data.vertices]); lo, hi = v.min(0), v.max(0); c = (lo + hi) / 2; s = hi - lo; pieces[k] = {"center": [c[0], c[2], -c[1]], "size": [s[0], s[2], s[1]], "atlas": w.atlas[k], "triangles": facts["triangles"][k]}      # in Roblox's axes: x, up, -y
    d = {"name": w.name, "pieces": pieces, "points": {k: [p[0], p[2], -p[1]] for k, p in w.points.items()}, "glows": {k: v["glows"] for k, v in facts["atlas"].items()}, "colors": w.settings.get("vfx", {})}
    json.dump(json.loads(json.dumps(d), parse_float=lambda x: round(float(x), 4)), open(R + "/weapon.json", "w", encoding="utf-8"), indent=1); say("exported to", R, "|", ", ".join(f"{f} {os.path.getsize(os.path.join(R, f)) // 1024} KB" for f in sorted(os.listdir(R))))

def studio(folders, wear):
    """The two scripts for Studio, one pair for all weapons, filled in and written to the first folder."""
    T = lambda n: open(os.path.join(HERE, "..", "studio", n + ".luau"), encoding="utf-8").read(); wear = wear.split(",") if wear else ["hip", "back"]; wear += ["none"] * (len(folders) - len(wear)); W = []; lines = []; notes = []
    for C, on in zip(folders, wear):
        if on not in ("hip", "back", "none"): raise SystemExit("--wear takes hip, back or none, one a weapon: --wear hip,back")
        f = os.path.join(C, "roblox", "weapon.json")
        if not os.path.isfile(f): raise SystemExit("export " + C + " first")
        d = json.load(open(f, encoding="utf-8")); c = d["colors"]; W.append({"name": d["name"], "wear": on, "pieces": {k: {x: v[x] for x in ("center", "size", "atlas")} for k, v in d["pieces"].items()}, "points": d["points"]})
        lines.append(f'\t[{json.dumps(d["name"])}] = {{ theme = "{c.get("theme", "steel")}", main = "{c.get("main", "#9fc4ff")}", hot = "{c.get("hot", "#ffffff")}", deep = "{c.get("deep", "#2a3c66")}" }},'); notes.append(f"  {d['name']}: weapon.glb" + "".join(f", {k}_emissive.png (Image, for GLOW)" for k, v in d["glows"].items() if v))
    if len({x["name"] for x in W}) < len(W): raise SystemExit("two weapons have the same NAME")
    R = os.path.join(folders[0], "roblox"); a = T("assemble").replace("@JSON@", json.dumps(W, separators=(",", ":"))).replace("@SERVER@", T("server")).replace("@CLIENT@", T("client"))
    for n, x in (("1_tool", a), ("2_effects", T("effects").replace("@LINES@", "\n".join(lines)))): open(f"{R}/{n}.luau", "w", encoding="utf-8", newline="\n").write(x)
    say("written:", R + "/1_tool.luau and 2_effects.luau for", len(W), "weapon(s). Upload:"); print("\n".join(notes))

def main(argv):
    a = list(argv); opt = {}
    if not a or a[0] in ("-h", "--help"): print(__doc__); return
    for k, d in (("--size", 1024), ("--samples", 12), ("--only", ""), ("--half", 60), ("--out", ""), ("--wear", ""), ("--final", 0)):
        if k in a: i = a.index(k); opt[k[2:]] = type(d)(a[i + 1]); del a[i:i + 2]
        else: opt[k[2:]] = d
    cmd = a[0]
    if cmd == "measure": return look.measure(os.path.abspath(a[1]), *[float(x) for x in a[2:6]], half=opt["half"], out=opt["out"])
    if cmd == "crop": return look.crop(os.path.abspath(a[1]), *[float(x) for x in a[2:6]], out=opt["out"])
    if cmd == "fx": import fxart; c = fxart.draw(os.path.join(os.path.abspath(a[1]), "roblox"), list(fxart.ALL) if len(a) < 3 or a[2] == "all" else a[2].split(",")); os.makedirs(os.path.join(a[1], "look"), exist_ok=True); return look.write(look.grid(c, 6), os.path.join(os.path.abspath(a[1]), "look", "fx.png"))
    if cmd == "tool": return studio([os.path.abspath(x) for x in a[1:]], opt["wear"])
    if cmd not in ("shape", "make", "paint", "views", "check", "export"): raise SystemExit(__doc__)
    C = os.path.abspath(a[1]); L = os.path.join(C, "look"); final = cmd in ("export", "views") or bool(opt["final"]); w, sc, obs, facts = build(C, opt["size"], 10 if final else 5, cmd != "shape", True, 2 if final else 1); ref = os.path.join(C, "ref.png")
    if cmd in ("shape", "make", "paint"): look.compare(sc, w, obs, ref, L, opt["samples"], cmd == "shape")
    if cmd == "views": look.views(sc, w, obs, L, opt["samples"], what=opt["only"])
    if cmd in ("make", "check", "export"): bad = check(C, w, obs, facts)
    if cmd == "export": export(C, w, sc, obs, facts); [os.remove(os.path.join(C, "work", f)) for f in os.listdir(os.path.join(C, "work")) if f.endswith(".npz")]      # 150 MB each, and quickly measured again
    if bpy.app.background: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C, "weapon.blend"), compress=True); [os.remove(C + "/weapon.blend1") if os.path.isfile(C + "/weapon.blend1") else None]
if __name__ == "__main__":
    try: main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    except SystemExit as e: print("[forge] STOP:", e, flush=True); os._exit(1)
    except BaseException: import traceback; traceback.print_exc(); sys.stderr.flush(); sys.stdout.flush(); os._exit(1)
    sys.stdout.flush(); os._exit(0)
