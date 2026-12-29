"""Example, an original design without a reference picture: a short curved blade with a glowing rune line, a winged guard and a stone in the pommel.
It uses most of the kit in few lines; copy what you need. Try it: forge.py make assets/example (copy the folder first)."""
from kit import *
NAME = "Ember Fang"

def build(w):
    # 1. the centre line, straight through the grip and curved in the blade; (x, z) in studs, the hand is at 0
    sp = Spine([(0, -.75), (0, -.2), (0, .4), (.0, .9), (-.06, 1.9), (-.26, 2.9), (-.62, 3.7)]); e = sp.length; d0 = 1.62      # d0: here the blade starts
    w.point("Grip", (0, 0, 0)); w.point("BladeBase", sp.place(d0)); w.point("BladeTip", sp.place(e))
    # 2. blade: widths from the spine to the back and to the edge, measured from the start of the spine
    w.on("Blade")
    w.blade(sp, d0 - .1, e, [(d0, .15), (3.2, .17), (e, .0)], [(d0, .17), (2.6, .15), (3.4, .24), (4.0, .20), (e, .0)], [(d0, .10), (e, .03)], ["back steel", "edge steel"], section=((-1, .35), (-.1, 1), (1, 0)), steps=26, groove=(d0 + .15, 3.5, -.62, -.18, .5))
    # 3. guard, collar, handle, pommel
    w.on("Handle"); g = sp.place(d0 - .14)
    wing = np.array([(0, .16), (.12, .15), (.22, .07), (.44, .10), (.60, .0)]); half = np.vstack([wing, (wing * (1, -1))[::-1][1:]]); w.facet(np.vstack([half, (half[1:-1] * (-1, 1))[::-1]]), .16, "gold", table=.4, base=.02, at=g, facing="up")
    w.body(sp, d0 - .06, d0 + .10, [(0, .19), (d0 + .1, .17)], .10, "gold", 3, 14)
    h = w.body(sp, .16, d0 - .18, [(0, .115), (.8, .13), (d0, .115)], .10, "leather", 2.4, 16); w.wrap(h, .2, d0 - .22, 5, .11, .022, "strap", per=9)
    w.body(sp, 0, .18, [(0, .10), (.09, .16), (.2, .14)], [(0, .09), (.09, .14), (.2, .125)], "gold", 2.2, 14)
    for s in (1, -1): w.facet(rhombus(.15, .17), .06, "ember", table=.45, both=False, at=(0, -s * .115, -.66), turn=(0, 0, 0 if s > 0 else 180))
    # 4. paint; "ember" glows
    w.paints = {
        "back steel": dict(base="#3a3f52", light="#8d96b5", dark="#171a26", metal=.4, rough=.42, facet=.8, glint=.35, edge=.8),
        "edge steel": dict(base="#aab4cc", light="#f4f8ff", dark="#5b6480", metal=.35, rough=.3, facet=.8, glint=.7, edge=.8),
        "gold": dict(base="#c08a3c", light="#ffe2a0", dark="#5c3516", metal=.5, rough=.38, facet=.8, edge=.8, noise=.15),
        "leather": dict(base="#2a1c22", rough=.9), "strap": dict(base="#7a2430", light="#c2505a", dark="#3a0f18", rough=.85, grain=.2, edge=.5),
        "ember": dict(base="#ff7a2a", light="#ffe08a", dark="#a8280a", rough=.25, emit=.9, facet=.8)}
    def runes(p):      # small marks in the groove: q = (along, across) in studs, one mark every .24
        q = np.c_[(p.s - d0 - .3) % .24 - .12, p.pos[:, 0] - np.interp(p.pos[:, 2], [q[2] for q in line], [q[0] for q in line])]; on = (p.s > d0 + .25) & (p.s < 3.3)
        m = np.maximum(p.ink(p.line(q, [(-.06, -.03), (.0, .035), (.06, -.03)]), .018), p.ink(p.dot(q, (0, -.035), .012), 0)) * on; p.mix(m, "#ff9a3c").glow(m)
    line = [sp.place(d) - V(.065, 0, 0) for d in np.linspace(d0, e, 30)]; w.rules["back steel"] = runes
    w.settings = dict(budget=8000, vfx=dict(theme="embers", main="#ff7a2a", hot="#ffe9b0", deep="#a8280a"))
