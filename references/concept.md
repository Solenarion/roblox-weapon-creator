# Concept art

Goal: one approved picture that can be modelled from. Skip all of this when the person's picture is already that and they want it as it is.

## 1. Read the references
Say in a few lines what makes them work, so the person can correct you: silhouette (what do you recognise from a distance?), one main motif, materials, two or three colours with their share, where the detail sits and where it is calm. Take the language, not the design.

## 2. Four variants in one picture
Ask first: "May I use your Codex account? I need about 2 pictures." After a yes write `concept/variants.txt` and run
`python <skill>/scripts/concept.py draw <folder> variants --allowed <reference pictures>`. No Codex or no yes: give the prompt to copy.

Let the variants differ in something that matters (silhouette of the guard, blade shape, motif, mood), not only in colour. Prompt:

> Create an image. Concept sheet with FOUR different original designs of one stylised {weapon} for a Roblox anime game, in a 2 x 2 grid, each with a large white letter A, B, C, D in the corner. {What the attached pictures are for: use them only for mood, form language and level of finish; do not copy any of them.}
> Shared idea: {motif, mood, colours}. A: {..}. B: {..}. C: {..}. D: {..}.
> Each design: the complete weapon in exact side view, blade pointing right, not cropped, no perspective, {scabbard below it, same view and scale}. Clear strong silhouette, big readable shapes, faceted planes with hand-painted light and shade, crisp bright edges, a few places with rich detail and calm areas between them. Plain dark grey background, no hands, no characters, no effects, no other text.

Show it, say in one line each what is special, name your favourite, and let the person choose, combine or change. They may pick several to have them all made.

A set (katana, dagger, spear in one style): use A, B, C and D for four styles, each showing the whole set small, and let them pick a style.

## 3. The style sheet
For several weapons: one sheet each, all with the first sheet attached so that the style stays the same.

Write `concept/sheet.txt`, attach the variants picture and the references:

> Create an image. Clean model sheet, wide 3:2, of ONE weapon: design {B} from the attached picture, {changes}. Keep the design identical in every view.
> Top, full width: the complete weapon in exact side view, orthographic, perfectly horizontal, blade pointing right, no cropping. Under it, same scale: {the scabbard, same view}. Bottom row, larger details: guard from the front, handle and pommel, blade pattern, {charm or ornament}; at the right the same weapon seen from the cutting edge, to show the thickness.
> Even neutral light, no perspective, no glow haze, no background objects. Plain flat dark grey background. Sharp, high detail, hand-painted game texture look. No text.

The exact horizontal side view is what makes the model accurate: you measure from it. When the sheet drifts from the chosen design, or a view shows perspective, ask for one correction; don't keep drawing.

After "yes, this one": crop nothing, save the picture as `ref.png` in the weapon folder and start modelling right away.
