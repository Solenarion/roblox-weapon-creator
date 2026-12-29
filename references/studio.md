# Into Studio

Only in the experience the person named; ask now if they haven't (SKILL.md, step 5). Take its `studio_id` from `list_roblox_studios` and pass it with every call. Is it closed: with a Studio on the start page, `list_place` and `open_place`; otherwise ask the person to open it. Look what is in the place before you add anything; touch nothing that isn't yours.

## 1. Files
`forge.py export FOLDER` for each weapon, then one time `forge.py tool FOLDER [FOLDER ...] --wear hip,back` (one word a weapon, in the same order; `back` for large weapons, `none` without scabbard or holster). Every `FOLDER/roblox` has its `weapon.glb` and maps; the first one also has `1_tool.luau` and `2_effects.luau`, for all weapons together. Two weapons on the same hip overlap: give a set different places.

## 2. Upload
Ask once: "I'll upload N models and M small pictures to your Roblox account, for <experience>. Uploads can't be deleted, only archived. OK?" For a group-owned place the creator is the group, else the signed-in user.

`open_cloud_invoke`: POST `/assets/v1/assets`, scopes `asset:read`, `asset:write`, files `[{"name": "fileContent", "path": "<absolute path>"}]`, body
`{"request":{"assetType":"Model","displayName":"<name>","description":"Stylised weapon","creationContext":{"creator":{"userId":"<id>"}}}}`
Then GET `/assets/v1/operations/<operationId>` until `done`; `response.assetId` is the id. Pictures: the same with `"assetType":"Image"`. Send them all in one message; it takes seconds. Glow: also upload `*_emissive.png`.

A refusal about the file's folder: the person adds the project folder (setup.md). Don't copy files into another approved folder to get past it.

## 3. Build the Tool
`insert_asset` every model in Edit, called `Import <weapon name>`, then run `1_tool.luau` with `execute_luau` (put glow ids in `GLOW` first, by weapon name). It checks sizes and orientation, and makes a Tool a weapon in StarterPack: invisible `Handle` in the grip, `Blade`, `Hilt`, ornaments, attachments, `WeaponServer`, `WeaponClient`, and a `Holster` that the avatar wears with the sheathed weapon in it. It answers with a line a weapon; `STOP` means that one import isn't what it expects, the others are done.

A skin or prop without behaviour: remove the two scripts and leave the rest.

## 4. Look at it on an avatar
Start a playtest. From the Server: put the character in a free place and clone it as a dummy 5 studs in front. Take `screen_capture` with a camera position: sheathed from the left front, drawn from the side, drawn from behind at play distance (camera about 12 studs away). From the Client: `Humanoid:EquipTool(...)`.

Check: fist in the middle of the grip, edge forward, blade upright, charm hangs down, scabbard at the left hip. Adjust with `TWIST` in `1_tool.luau`, or the pose in `WeaponServer`. Colours paler than in Blender: that is the place's lighting; judge in the person's own lighting and change `paints` only when it is off there too.

## How it behaves
Attributes on the Tool: `Damage`, `Cooldown`, `Reach`, `SwingTime`, `Tilt` (angle of the slash), `Wear`. The swing uses Roblox's own slash animation. People with their own combat system remove the `Activated` parts and set `Swing` (a new number) and `HitAt` (a Vector3) from their code; the effects follow. Damage is decided on the server.

## Good numbers
A mesh takes at most 20,000 triangles; a hero weapon needs 3,000-10,000. Textures 1024, one for the weapon and one for the scabbard. Idle under 25 living particles, a slash or impact under 60 for half a second. No more than one small light, only during the impact.

## Known facts
- Roblox turns glTF half a turn round the vertical axis; the script corrects this (`TURN`) and proves it from the places of the pieces.
- Studio logs `No asset content representation` for pictures in the first minute after an upload. They load by themselves; look again before searching for a fault.
- `WeaponClient` is off in StarterPack and switched on by the server script. A client script that is on there runs for every player in StarterPack as well.
