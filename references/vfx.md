# Effects

An effect belongs to the weapon: take motif, colours and mood from it. Propose three directions that feel different, one line each: what you see at rest, in the slash, at the impact. Recommend one.

| Direction (theme) | Rest | Slash | Impact | Extra pictures |
| --- | --- | --- | --- | --- |
| Petals `petals` | a few petals drift off the blade | crescent with petals behind it | flash, ring, burst of petals | petal, ring |
| Embers `embers` | sparks rise from the edge | burning crescent, dark smoky rim | sparks with weight, smoke that lingers | ember, smoke |
| Frost `frost` | slow glints, cold breath falls down | thin sharp crescent | shards fly, short mist | shard, smoke |
| Lightning `lightning` | an arc jumps now and then | jagged and very short | bolts in a star, white frame | bolt |
| Void `void` | wisps curl inward | dark crescent with a light rim | ring closes, then bursts | wisp, ring |
| Holy `holy` | calm glow, slow motes | wide clean arc | cross of light, soft ring | ring |
| Bare steel `steel` | one glint now and then | thin white trail | sparks only | - |

Every theme is ready in `2_effects.luau`: a weapon needs one line there, with a theme and three colours. `glow`, `glint`, `spark`, `slash` and `trail` always come along.

## Making them
1. `forge.py fx FOLDER glow,glint,petal,ring,spark,slash,trail` draws white pictures (names: glow glint spark shard petal ember wisp smoke ring bolt trail slash) and `look/fx.png` to look at. Colour is given in Studio, so one picture serves every colour. A motif of its own (a rune, a bat): add a function to a copy of `scripts/fxart.py`.
2. Upload them as Image (studio.md), at most eight for one weapon. All weapons share them, whatever their colour, and the ids can be reused for the person's next one: note them in `FOLDER/roblox/fx-ids.txt`.
3. Fill in `TEX` and check the line of each weapon in `2_effects.luau`, then run it in Edit. It replaces the earlier effects of these weapons only. For something of its own, change a copy of a theme in `THEMES`, or add a layer with `make` in `dress`.

Effects are normal instances in the Tool that the person can change in Properties. Attribute `Play`: `Swing`, `Hit`, or none for always. `Count` per burst, `Delay` in seconds. Everything in attachment `Slash` appears in front of the body, everything in `Impact` where the hit lands. The idle layer sits on `Blade`.

## What makes it good
- **Contrast in time.** Slash .25 s, flash .15 s, ring .3 s; only the motif lingers for a second. Slow effects look weak.
- **Three tones, not one.** A dark or saturated rim, the main colour, a thin light core. Too white: lower `Brightness`, `LightEmission` and the core's opacity before touching colours.
- **Large, middle, small.** One big shape, a few middle ones, a handful of small ones.
- **The weapon stays visible.** At rest the blade must be recognisable at once.
- On a light ground `LightEmission` near 1 disappears; .3-.6 with a dark rim works everywhere.

## Photographing it
A slash is over before a picture is taken, so stop time in the Client, all in one call:
```lua
local c = game.Players.LocalPlayer.Character; c:FindFirstChildOfClass("Tool"):Activate(); task.wait(0.16)
for _, root in { c.HumanoidRootPart, workspace.Terrain } do for _, d in root:GetDescendants() do if d:IsA("ParticleEmitter") then d.TimeScale = 0 end end end
```
then `screen_capture` from behind at play distance (they vanish after 1.5 s, so take it right away). Do it once at .16 for the slash and once at .24 for the impact.

The crescent: `Rotation` 90 has its belly in front of the body, 0 left, 180 right; it turns with `RotSpeed`. Its size must reach just past the blade tip.

## Swinging ornaments
A piece with a `<Piece>Pivot` point (tassel, chain, ribbon) hangs and swings by itself in `WeaponClient`. No effect needed.
