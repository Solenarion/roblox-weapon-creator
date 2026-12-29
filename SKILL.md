---
name: roblox-weapon-creator
description: Makes finished, high-quality stylised weapons for Roblox, one or a whole set at the same time, end to end - concept art, 3D model in Blender, hand-painted textures, automatic import into Roblox Studio as a working Tool with grip and scabbard, and VFX (slash, trail, impact, idle aura, glow). Claude does the modelling and importing itself. Use it whenever someone wants a sword, katana, dagger, axe, spear, scythe, hammer, staff, bow, shield or any other weapon, blade skin, scabbard or weapon accessory for Roblox, sends a picture of a weapon ("make this", "maak dit zwaard na", "I want this katana in my game"), asks for weapon concept art, wants a weapon set or pack, or wants an existing weapon brought into Studio, held properly by an avatar or given effects, even if they don't say "skill", "Blender" or "Tool".
---

# Roblox Weapon Creator

From an idea or picture to a weapon that a Roblox avatar holds, with effects. You do the work: you model, import and build. Never hand the person a guide, a script to run or files to move; what they do is choose, approve and grant access.

Answer in the person's language. They may never have opened Blender: say what they will see, not how it works inside. Keep them posted in a line now and then, and keep the pace up.

## Pace

People wait for this, so speed is part of the quality.
- **Three rounds.** `shape` once or twice, `make` two or three times, then export. Go further only for a difference that would be seen in the game, or when the person asks.
- **Ready parts first.** `ready("steel")` paints, the shapes in `kit.py`, the effect themes. Write something new only for what makes this weapon itself.
- **Write the whole weapon in one go**, with paint, instead of piece by piece. Correct several things in each round.
- **Read once.** This page and the reference file of the step you are in; look up a function in `kit.py` with a search, never the whole file.
- **Do together what can go together**: uploads in one message, pictures in one look, effect pictures while the person chooses.
- Quality is not where time is won: always look at the pictures, always do the final check.

## The road

Always in this order, one step at a time.

| Step | What | Read first |
| --- | --- | --- |
| 1 | Ask for the idea and reference pictures | - |
| 2 | Concept art and style sheet | `references/concept.md` |
| 3 | Model and paint the weapon in Blender | `references/modeling.md` |
| 4 | Quick quality check | below |
| 5 | Import into Roblox Studio, on an avatar | `references/studio.md` |
| 6 | Add the VFX | `references/vfx.md` |
| 7 | Final check | below |

**The first thing you do is ask, not look.** Begin with the question of step 1 and no tool call before it: no search for Blender, Studio, Codex or project folders. Look for a tool only when the step that needs it begins: Codex in step 2, Blender in step 3, Studio in step 5. If it is missing then, read `references/setup.md`, say in one line what is missing and help with that one thing.

Enter where the person is. With an idea or pictures already in the message, don't ask for them again. With an approved picture, start at 3. With a finished model, start at 4. With a weapon already in Studio, start at 6.

## 1. Idea and references

One short message, then wait for the answer:
1. **What weapon do you have in mind?** Kind, mood, colours; a few words are enough, or "surprise me".
2. **Do you have reference pictures?** From TikTok, Pinterest, Meshy, X or Google Images, dropped into the chat. Without pictures it works too.

Ask nothing about Studio, the experience or tools here. Fill in the rest yourself and say it in a line with the concepts: one weapon, a Tool to fight with, a scabbard if it suits the weapon. Only when they want several without saying which, ask which and how many in the same message. Several can be a matching set (katana, dagger and spear in one style), different weapons, or more than one of the four concepts. Say that each extra weapon costs more of their Claude usage; above four, do them in groups of three or four.

Pictures found online are someone's work. Use them for mood and form language and make an own design from it. When someone wants an exact copy of another maker's weapon or a trademarked one, say in a line that publishing or selling it can get the asset removed, and offer an own version.

Make a project folder for the weapon where the person keeps projects: `<weapon-name>/`. Everything lands there.

### Several at the same time

- One folder a weapon (`<set>/<weapon-name>/`), each with its own `ref.png` and `weapon.py` and its own `NAME`.
- A set shares its paints and motif: put them in `<set>/STYLE.md` (the colours, `ready(...)` lines, motif, sizes) before anyone models.
- Model in parallel when you have subagents: one each, at most three at once, because every one runs Blender. Give each its folder, the approved picture, STYLE.md, the path of this skill, "do steps 3 and 4 of SKILL.md for this one weapon, up to and including `views` and `export`; ask nobody, upload nothing, stay out of Studio", and ask for a report of a few lines. Without subagents: write all `weapon.py` files first, then run and correct them together.
- Judge their pictures yourself and show them side by side. Then one consent, one round of uploads, one script (`tool FOLDER FOLDER ...`) and one playtest for all. Only you touch Studio.
- One that fails doesn't hold up the others: deliver what is good and say what isn't.

## 2. Concept art and style sheet

`references/concept.md`. Four variants in one picture, the person picks one or more, combines or changes, then one style sheet of each chosen one. Their Codex account costs them usage, so ask before the first picture and name how many you need (normally 2). The approved picture is all you need for the next step: begin at once, no further questions.

## 3. Model and paint in Blender

Find Blender now (4.2 or newer; `references/setup.md` says where). Blender itself is enough; a connected Blender lets the person watch, which most enjoy.

`references/modeling.md`. In short:
1. Look at the picture closely, name the parts, `measure` the long lines.
2. Write `weapon.py`; run `shape` until the silhouette lies on the reference.
3. Add paint and run `make`. Look at `make_beside.png`, `make_outline.png` and, for an ornate guard, `make_detail.png` as a strict art director would.
4. Name the three largest differences, fix those, repeat. Usually two or three rounds.

## 4. Quick quality check

One look, not a new round of modelling:
1. `views` once, then `export`, which also checks the mesh and the triangles.
2. Go through the pictures: silhouette, proportions, likeness, material, details, and whether it still reads at game size (`game.png`). Look for parts that poke through each other, back included; the check can't see that.
3. Fix only what would be seen in the game, and export again.

Then show the person `make_beside.png` and `close.png` with one sentence and ask whether something should change. Their answer decides, not the check.

## 5. Import into Roblox Studio

Only now look at Studio, and ask **which experience it goes into**. Offer the real ones by name: open Studios (`list_roblox_studios`) and, when a Studio stands on the start page, their experiences (`list_place`). This is their choice and never a guess: the Studio that happens to be open may hold other work. Remember the answer; before every upload and every change check that the `studio_id` still belongs to that place. Without Studio tools, help them connect; the finished model is waiting in the project folder.

`references/studio.md`. Upload, insert, build the Tool, look at it on an avatar. The scripts are ready; you fill in ids. An upload is permanent and lands in the person's own Roblox account, so ask once, naming the number of files and the experience; this can go in the same question as the experience.

## 6. Add the VFX

`references/vfx.md`. Look at the weapon and propose **three directions that differ in feeling**, in one line each, taken from its own motifs and colours. Fill in the theme and colours, freeze time to photograph the slash and the impact, correct, done.

## 7. Final check

In a playtest, in the chosen experience, for every weapon:
- the hand holds the middle of the grip, the edge faces forward, nothing sticks through the body, sheathed and drawn
- clicking gives animation, trail, slash and, on a dummy, one impact with damage
- readable from the normal camera, both sides, against a light and a dark ground
- no errors in the console from our own scripts
- triangles, texture sizes and the number of living particles within what `references/studio.md` gives

Stop the playtest, save the place with `save_place` (this saves a version, it doesn't publish), and tell the person where the Tool is, how to change colours and damage, and what you couldn't test.

## Rules

- Never build in, save or publish a place the person didn't name. Publishing is always theirs.
- Never work round a permission Studio refuses; ask the person to grant it.
- Report what you saw. A check you skipped is a check you name.
