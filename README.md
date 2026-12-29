# Roblox Weapon Creator

A free skill for Claude. Tell Claude what weapon you want, or give it a picture. Claude draws concepts, models the weapon in Blender, paints it, puts it in your Roblox Studio experience as a working Tool and gives it effects. One weapon, or a whole set at the same time.

## From reference to Blender

Each pair shows the original reference on the left and four views of the finished Blender model on the right. Click any image for a closer look.

<table>
<tr><th width="32%">Reference</th><th width="68%">Blender model</th></tr>
<tr><td colspan="2" align="center"><strong>Void Greatsword</strong></td></tr>
<tr>
<td align="center"><a href="docs/gallery/void-greatsword-reference.png"><img src="docs/gallery/void-greatsword-reference.png" alt="Void Greatsword reference" width="100%"></a></td>
<td align="center"><a href="docs/gallery/void-greatsword-blender.png"><img src="docs/gallery/void-greatsword-blender.png" alt="Void Greatsword in Blender, four views" width="100%"></a></td>
</tr>
<tr><td colspan="2" align="center"><strong>Dragon Cleaver</strong></td></tr>
<tr>
<td align="center"><a href="docs/gallery/dragon-cleaver-reference.png"><img src="docs/gallery/dragon-cleaver-reference.png" alt="Dragon Cleaver reference" width="100%"></a></td>
<td align="center"><a href="docs/gallery/dragon-cleaver-blender.png"><img src="docs/gallery/dragon-cleaver-blender.png" alt="Dragon Cleaver in Blender, four views" width="100%"></a></td>
</tr>
<tr><td colspan="2" align="center"><strong>Amethyst Katana</strong></td></tr>
<tr>
<td align="center"><a href="docs/gallery/amethyst-katana-reference.png"><img src="docs/gallery/amethyst-katana-reference.png" alt="Amethyst Katana reference" width="100%"></a></td>
<td align="center"><a href="docs/gallery/amethyst-katana-blender.png"><img src="docs/gallery/amethyst-katana-blender.png" alt="Amethyst Katana in Blender, four views" width="100%"></a></td>
</tr>
<tr><td colspan="2" align="center"><strong>Thorn Glaive</strong></td></tr>
<tr>
<td align="center"><a href="docs/gallery/thorn-glaive-reference.png"><img src="docs/gallery/thorn-glaive-reference.png" alt="Thorn Glaive reference" width="100%"></a></td>
<td align="center"><a href="docs/gallery/thorn-glaive-blender.png"><img src="docs/gallery/thorn-glaive-blender.png" alt="Thorn Glaive in Blender, four views" width="100%"></a></td>
</tr>
<tr><td colspan="2" align="center"><strong>Magma Cleavers</strong></td></tr>
<tr>
<td align="center"><a href="docs/gallery/twin-cleavers-reference.png"><img src="docs/gallery/twin-cleavers-reference.png" alt="Magma Cleavers reference" width="100%"></a></td>
<td align="center"><a href="docs/gallery/twin-cleavers-blender.png"><img src="docs/gallery/twin-cleavers-blender.png" alt="Magma Cleavers in Blender, four views" width="100%"></a></td>
</tr>
</table>

The Magma Cleavers use the same model in both hands. The references are shown for comparison and belong to their respective creators.

## You need
- **Claude** with skills and access to your computer: Claude Code, or the Code tab of the Claude desktop app
- **Blender 4.2 or newer** (free, blender.org)
- **Roblox Studio**, with Assistant > ... > Manage MCP Servers > *Enable Studio as MCP server* turned on and your Claude app under *Quick connect*
- Optional: **Codex**, to let Claude draw the concept art. Without it you get a prompt to paste in your own image tool

## Install

**[Download the skill as a ZIP](https://github.com/Solenarion/roblox-weapon-creator/releases/latest/download/roblox-weapon-creator.zip)** · [Original .skill file](https://github.com/Solenarion/roblox-weapon-creator/releases/latest/download/roblox-weapon-creator.skill)

Use the linked ZIP for the ready-to-install folder. GitHub’s source archive adds a branch name to the folder.

Unzip the `roblox-weapon-creator` folder into your skills folder and start a new session:
- Windows: `C:\Users\<you>\.claude\skills\`
- macOS and Linux: `~/.claude/skills/`

## Use

In Claude Code, type `/roblox-weapon-creator` or describe your idea. For example:

> Make a frost katana with a crystal guard for my game

> Turn this picture into a Roblox weapon [picture]

> Make a set in one style: a katana, a dagger and a spear, all three at once

Claude first asks for your idea and reference pictures, shows concepts, and starts modelling once you pick one. When the weapon is finished it asks which Studio experience it goes into. The first time, Studio asks you to approve the project folder for uploads: Assistant Settings > MCP Permissions > Local file access.

## Good to know
- Uploads go to your own Roblox account. They can be archived, not deleted.
- Claude never publishes your experience. You do that.
- Pictures you find online belong to their makers. Use them for inspiration and let Claude make your own design.
