# Modelling and painting

You write one file, `weapon.py`, and `scripts/forge.py` turns it into geometry, textures, pictures and files for Roblox. Every shape is closed, has UVs and carries data for the painter, so form and paint can change without redoing the other. Start by reading `assets/example/weapon.py`: it is short and shows the whole pattern.

## Commands
`"<blender>" -b --factory-startup -P <skill>/scripts/forge.py -- <command> FOLDER`
Blender talks a lot; add `2>&1 | grep -E "forge\]|rror|line "` (PowerShell: `| Select-String "forge\]|rror|line "`). `make` and `export` run the check themselves. Times double when several Blenders run at once. Need Python outside Blender and there is none: Blender has its own, in `<blender folder>/<version>/python/bin`.

| Command | Time | For |
| --- | --- | --- |
| `measure IMAGE x0 y0 x1 y1 --half 60 --out strip.png` | 3 s | straightens the picture along a line, with a ruler and the colours along it |
| `crop IMAGE x0 y0 x1 y1 --out FILE` | 2 s | a part of a picture, enlarged |
| `shape FOLDER` | 4 s | form only, next to and over the reference |
| `make FOLDER` | 10-15 s | form, paint, comparison, check. Quick textures; `export` and `views` make the full ones |
| `views FOLDER [--only close\|turn\|game]` | 10 s each | all sides, close-ups, size in a game |
| `export FOLDER` | 10-25 s | the files for Studio, full quality |
| `tool FOLDER [FOLDER ...] --wear hip,back` | 2 s | one pair of Studio scripts for all these weapons |

Run one command a call. `FOLDER/look` gets the pictures: `make_beside.png` (reference and ours), `make_outline.png` (our outline over the reference). Read them after every run; a run you didn't look at was wasted.

## Space
One unit is one stud. +Z runs from grip to tip, +X is the cutting edge, -Y the side you see. The origin is the middle of the grip. An avatar is about 5 studs high: katana 5.5-6.5, dagger 2.5-3.5, greatsword or spear 7-8, with a grip of 1.3-1.8 (dagger .8-1) and a handle about .2-.26 thick (real thinness disappears in the hand).

## Working order
1. **Look.** `crop` the reference in thirds and look at each part enlarged. List: pieces, materials, what repeats, what is asymmetrical, where the light edges are.
2. **Place.** Two points in the picture fix everything: `P = Picture((px, py), top, (px, py), tip)` turns pixels into studs, tilt included. Use the same pairs in `PLACE = {"weapon": [("Pommel", (px, py)), ("BladeTip", (px, py))], "scabbard": [("Mouth", ..), ("ScabbardTip", ..)]}`, with those names set by `w.point`, so that the comparison lies exactly on top. Take two points on a part without perspective: when the handle comes towards the viewer, use BladeBase and BladeTip. A third value `True` mirrors the picture.
3. **Centre line.** `measure` along the weapon; the middle at 8-12 places becomes the `Spine`. Blade, handle and scabbard share the line, so the blade fits in the scabbard. If the reference draws them with another scale or curve, keep one line for both and accept the small difference. Leave out measured points that make the line wobble.
4. **Large before small.** Blade, guard outline, handle, pommel, scabbard first; run `shape`; then ornaments.
5. **Paint** with colours measured in the reference, then patterns, then glow.
6. **Correct** the three largest differences each round. Stop when the next one would no longer be seen in the game.

If perspective makes a part impossible to overlay (a guard seen at an angle), model it as it would really be and compare it from the reference's own angle: `w.settings["beside"] = [dict(crop=(x0, y0, x1, y1), at=(0, 0, .9), toward=(-.6, -1, .5), up=(0, 0, 1), width=2.5)]` makes `make_detail.png` with each run. `toward` points from the weapon to the viewer, `up` is what is up in the picture (a sword lying down: `(1, 0, 0)` or `(-1, 0, 0)`), `width` in studs. For an ornate guard this is the picture that counts.

**No reference picture:** a straight or gently curved `Spine` in studs, leave `PLACE` out, take the sizes from the idea or STYLE.md, and judge `shape_turn_weapon.png` and `turn_weapon.png` instead of the two comparisons. Show the person `turn_weapon.png` and `close.png`.

## Shapes (`from kit import *`)
Numbers for widths may also be measured points `[(d, value), ...]` along the spine. Between them the line is straight; `smooth([...], 24)` makes it flow (keep the last value at the tip).

**Lines.** `Spine(points)` with `.at(d)`, `.place(d)` (3D point), `.length`. `smooth(points, n, closed)`. `P(x, y)`, `P([..])` give (x, z); `P.path([..], y=0)` gives 3D points.
**Outlines** (lists of 2D points): `ngon(n, r)`, `star(n, r1, r2)`, `rhombus(w, h)`, `box2(w, h)`, `oval(w, h)`, `leaf(w, h)`, `blossom(petals, r)`, `crescent(r)`, `mirrored(half)`, `move(outline, x, y, turn, size)`, `inset(outline, by)`, `frame2(outline, width)` gives `(outline, [hole])`.
**Pieces.** `w.on("Blade" | "Handle" | "Charm" | "Scabbard" | other)`: what follows belongs to that mesh. A scabbard gets its own texture. Keep the handle, guard and pommel in `Handle`.
**Points.** `w.point(name, (x, y, z))`: `Grip`, `BladeBase`, `BladeTip` always; `Pommel`, `Mouth`, `ScabbardTip`; `CharmPivot` where a `Charm` hangs (any piece with a point named `<Piece>Pivot` swings in the game).

| On a spine | |
| --- | --- |
| `w.blade(sp, d0, d1, back, edge, thick, mat, section, steps, groove, keys)` | back and edge are widths from the spine; both 0 (or meeting) at the tip. section: `(-1 back .. 1 edge, share of the thickness)`. With mat a list there is one colour a strip. groove `(d0, d1, t0, t1, depth)`. keys: corners that must be hit exactly. Double-edged (dagger, spear, longsword): same widths for back and edge, `section=((-1, 0), (-.6, .6), (0, 1), (.6, .6), (1, 0))`, mat `["edge", "blade", "blade", "edge"]` |
| `w.body(sp, d0, d1, a, b, mat, power, sides, slant=(0, 0))` | handle, scabbard, collar: half width a, half thickness b. power 2 oval, 4 rounded box, 1 diamond, 1.4 faceted. Gives a Body to lay things on |

| On a body | |
| --- | --- |
| `w.wrap(h, d0, d1, turns, width, thick, mat, style="crossed" or "spiral")` | handle wrapping. Make the collars at both ends 2 x thick wider than the handle, and end the wrap just inside them |
| `w.ribbon(h, [(u, d), ..], width, thick, mat)` | strap, vine, raised line. u = studs round from the middle of the front |
| `w.inlay(h, outline, d, height, mat, u=0, holes, sides="both")` | flat ornament bent onto it |

| Loose | |
| --- | --- |
| `w.edged(outline, thick, bevel, mat, edge_mat)` | axe heads, wings, spikes: flat with a ground edge |
| `w.plate(outline, depth, mat, holes, bevel)` | guards, rings, emblems |
| `w.facet(outline, height, mat, table, base)` | cut stones, faceted guards |
| `w.moon(at, r, wide, thick, mat, sweep)` | an open crescent as guard or head |
| `w.crystal(at, toward, length, radius, mat, sides, tip)` | crystals |
| `w.flower(at, outward, r, mat, petals, open, layers, heart)`, `w.petal(..)` | flowers, leaves |
| `w.tube(path, radius, mat, square, closed, ripple, waves)` | bars, wire, chain links, cords |
| `w.ball`, `w.tassel(path, r0, r1, mat, strands)`, `w.loft(rings, mat)`, `w.add(verts, faces, mat)` | the rest |

Loose shapes take `at`, `facing` ("front", "up" = lies like a guard, "side") and `turn` in degrees. Repeat with `m = w.mark(); ...; w.copy(w.since(m), lambda v: ...)` or `w.mirror(w.since(m), "y")`. The docstrings in `scripts/kit.py` give every option; read the one you need.

## Paint
Start from a ready one: `w.paints["blade"] = ready("steel")`, or with your own colours `ready("gold", base="#c89a50", light=.., dark=..)`. There are: steel, dark steel, gold, silver, iron, cloth, leather, wood, crystal, gem (glows), lacquer, petal, bone. Then fine-tune:

`w.paints[name] = dict(base="#..", light=, dark=, metal=, rough=, ...)`. What makes it look hand-painted: `facet` (planes get their own tone, .5-.9), `edge` (light line on sharp edges, .5-.9), `ao` (hollows), a warm or cool `dark` instead of a grey one, `glint` on polished blades, `line` (crisp lines on all edges, for crystals and cut stones), `ramp` for a gradient, `noise`, `grain`, `vary`. Keep `metal` at .2-.55: full metal turns black in Roblox where nothing reflects. Glow is `emit` (0..1) or `emit_edge`; use it for a few accents, since what glows everywhere glows nowhere.

Patterns are drawn, not modelled: vines, runes, cracks, stars, cherry blossoms on a blade. Ready motifs work on `q = sp.flat(p)`, (along, across) in studs, and `sp.locate(P([(px, py), ...]))` gives those numbers for pixels in the reference, so everything lands where it belongs:
```python
def blade(p):
    q = sp.flat(p); p.vine(q, stem, .014)
    for a in big: p.flower(q, a, .07, turn=.2)            # colour, deep, rim, petals
    for a in small: p.leaf(q, a, 40, .1, .04); p.spark(q, a + (.1, .02), .03)
w.rules["blade paint"] = blade
```
Anything else you draw yourself:
```python
def pattern(p):                       # p.s studs along, p.t across (-1 back .. 1 edge), p.pos the place in space
    q = sp.flat(p)
    p.mix(p.ink(p.line(q, [(1.2, 0), (1.6, .05)]), .02), "#ffffff")          # a line of .02 studs
    p.mix(p.ink(p.shape(q, move(blossom(5, .08), 2, 0)), 0), "#ffd0f0")      # a filled outline
    m = p.ink(p.dot(q, (2, 0), .01), 0); p.mix(m, "#ffe9a0").glow(m)          # a dot that glows
w.rules["blade paint"] = pattern
```
`p.s` counts from the start of the spine, not from where the blade begins. The printed `texels a stud` (300 is good, 200 fine for a spear) falls with many small loose parts, so draw tiny ornaments instead of modelling them: lines thinner than .012 disappear, and in a game all lines under .03 blur into a tone. So one or two bold patterns beat twenty fine ones.

`w.settings`: `budget` (12000 triangles), `edge_width` (.02), `closeups` `[((x, y, z), toward, width), ...]`, `beside`, `glow`, `vfx=dict(theme="embers", main=, hot=, deep=)` for the effects (themes in vfx.md).

## Common faults
- *Looks like plastic or flat:* light and dark too close together; raise `facet`, darken `dark`, add an edge line.
- *Ornaments look stuck on:* let them sink in (`sink`), give them the bevel and ao, let two layers overlap.
- *Noisy from a distance:* look at `game.png`; remove detail before adding any.
- *Too many triangles:* lower `sides`, `per`, `steps`, `n` on repeated small parts first. 3,000-10,000 is a good hero weapon.
- *Parts through each other* (a strap through a collar, a star point in the air): the check can't see it; look at `close.png` and `turn_weapon.png`, back included.
- *Dark colours look greyer in the pictures than you chose:* that is the pale sky mirrored in them; judge them in `roblox/*_color.png`.
- *A crossed wrap turns messy:* keep the strap about .6 of the distance between two turns, 5-6 turns on a normal grip.
- *Many modelled blossoms:* `blossom(5, r, k=2)`; the standard has 70 points.
- *Warnings about CUEW or "More than one shader node tex image":* ignore them.
- *Open edges in the check:* a width that ends just above 0, or an outline that crosses itself.
