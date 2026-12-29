# Setup

Look for a tool only when the step that needs it begins, never at the start. Help with one missing thing at a time.

## Blender (needed from step 3)
Version 4.2 or newer, free from blender.org. Nothing has to be installed inside it. Find it:
- Windows: `C:\Program Files\Blender Foundation\Blender *\blender.exe`, Steam's `steamapps\common\Blender\blender.exe`, or ask Windows: `(Get-ItemProperty "HKLM:\SOFTWARE\Classes\blendfile\shell\open\command")."(default)"`. Use `blender.exe`, never `blender-launcher.exe` (it returns at once).
- macOS: `/Applications/Blender.app/Contents/MacOS/Blender`. Linux: `blender`.

## A connected Blender (nice to watch, not needed)
Any Blender MCP server with a tool that runs Python will do, such as Blender's own MCP add-on (blender.org) or the community `blender-mcp`. Then run the same commands inside the open Blender:
```python
import sys; sys.path.insert(0, r"<skill>/scripts"); sys.modules.pop("forge", None)
import forge; forge.main(["shape", r"<weapon folder>"])
```
The work happens in scenes of its own named `Forge ...`; the person's scene stays untouched. Pictures are written to `look/` as usual. When a call is refused or takes too long there, use the background instead; the result is the same.

## Roblox Studio (needed from step 5)
1. Newest Studio. Assistant > `...` > **Manage MCP Servers** > turn on **Enable Studio as MCP server**.
2. In the same window, **Quick connect**: turn on Claude Code or Claude Desktop. Restart Claude.
3. Uploading files: Assistant Settings > **MCP Permissions** > Local file access: add the weapon's project folder. Asset read and write must be allowed there as well. `get_permissions` shows both; the list of folders can lag, so when the person says it is added, simply try the upload.

## Codex (optional, for the concept art of step 2)
The Codex app or CLI, signed in. `python <skill>/scripts/concept.py status <folder>` finds it; without Python: `"<blender>" -b -P <skill>/scripts/concept.py -- status <folder>`. Without Codex the person pastes your prompt in ChatGPT, Gemini or another image tool and gives you the result.
