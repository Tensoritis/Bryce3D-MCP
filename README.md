# Bryce3D-MCP

![Example scenes rendered in Bryce 3D through the bridge](examples/gallery.png)

An [MCP](https://modelcontextprotocol.io) server that lets AI agents build, edit, animate
and render scenes in **Bryce 3D**, the original MetaCreations release from 1997, on Windows.

Bryce 3D has no scripting API, so this project reverse engineered its file formats and
parts of the program. No Bryce code or data is included; the server reads presets and
materials from your own Bryce installation.

## Features

- **Scene files.** The agent writes `.br3` scenes directly: objects, new meshes, booleans,
  materials and textures, Bryce's own presets, terrain, camera, sun and sky. Every edit
  returns a preview picture and writes a new file, so any earlier step can be reopened.
- **Animation.** Keyframes and time curves on Bryce's own timeline, motion paths, linking
  and tracking.
- **Real renders.** The server drives the running Bryce through window messages, so the
  agent gets the actual Bryce picture back. Bryce can stay behind your other windows.
- **Bridge (optional).** A small DLL loaded into Bryce gives it a private virtual mouse and
  keyboard, for the Terrain Editor and the Labs, without touching your own.
- **53 tools** for scenes, terrain, rendering and the interface. See [docs/tools.md](docs/tools.md).

## Requirements

- Windows, with Bryce 3D (1997 build) installed
- Python 3.10 or newer
- An MCP client such as Claude Code or Claude Desktop

## Install

Start Bryce, then double-click `setup.bat`. It installs the server into `.venv`, checks that
it can find Bryce, and prints the command that registers it. Or by hand:

```powershell
git clone https://github.com/Tensoritis/Bryce3D-MCP.git
cd Bryce3D-MCP
python -m venv .venv
.venv\Scripts\pip install -e .
.venv\Scripts\python -m bryce3d_mcp --check
```

### Connect an agent

Claude Code:

```powershell
claude mcp add bryce3d -- C:\path\to\Bryce3D-MCP\.venv\Scripts\python.exe -m bryce3d_mcp
```

Claude Desktop and other clients (`claude_desktop_config.json` or equivalent):

```json
{
  "mcpServers": {
    "bryce3d": {
      "command": "C:\\path\\to\\Bryce3D-MCP\\.venv\\Scripts\\python.exe",
      "args": ["-m", "bryce3d_mcp"]
    }
  }
}
```

Then ask the agent to call `br3_status`. The `br3_` file tools work without Bryce running.

### One-time template

New objects are copied from a scene saved by **your own** Bryce. In Bryce, create one of
each object you want from the Create palette (include a stone for custom meshes) and save it
as `templates.br3` in the output folder. See [docs/operations.md](docs/operations.md).

## Using it with agents

The agent works in a loop: edit, look at the preview, edit again, and render when it is happy.

```
br3_new / br3_edit  ->  look at the preview  ->  br3_edit again  ->  ...
        |
        +-> br3_render            the real Bryce picture, for the agent to review
        +-> br3_export_obj        geometry for other software
        +-> br3_animate           keyframes and paths, then br3_render_animation
```

A batch either applies completely or writes nothing:

```json
[
  {"op": "camera", "position": [0, 60, -190], "look_at": [0, 28, 0], "fov": 60},
  {"op": "sun", "azimuth": 235, "altitude": 38},
  {"op": "add", "kind": "terrain", "name": "Island", "position": [0, 6, 45],
   "scale": [7, 2.2, 5], "material": {"color": "#8d7652"}},
  {"op": "terrain", "name": "Island", "operations": [
    {"op": "generate", "shape": "mountain", "seed": 11},
    {"op": "edge_falloff"}, {"op": "normalize"}]},
  {"op": "add", "kind": "cylinder", "name": "Tower", "position": [-48, 22, -20],
   "size": [14, 44, 14], "material": {"color": "#e8e2d2"}}
]
```

Units are Bryce units and Y is up. The agent can call `br3_operations` for the full list of
operations and `br3_presets` for Bryce's bundled models, materials and skies.

## Settings

Environment variables, all optional:

| Variable | Default | Purpose |
| --- | --- | --- |
| `BRYCE3D_OUTPUT_DIR` | `Documents\Bryce3D-MCP` | Where scenes, renders and exports are written |
| `BRYCE3D_TEMPLATES` | `templates.br3` in the output folder | The template scene |
| `BRYCE3D_INSTALL` | found from the running Bryce | The Bryce folder, for its presets |
| `BRYCE3D_EXE` | `bryce 3d.exe` | Executable name used to find Bryce |
| `BRYCE3D_UI_ORIGIN` | auto | `x,y` screen pixel of the top-left of the 640x480 interface |
| `BRYCE3D_REAL_INPUT` | off | `1` lets the interface tools use your real mouse and keyboard when the bridge is not connected |

## Documentation

| Guide | Contents |
| --- | --- |
| [Scene operations](docs/operations.md) | Every operation `br3_edit` accepts, units, colors, template file |
| [Animation](docs/animation.md) | Keyframes, curves, motion paths, linking and tracking |
| [Terrain](docs/terrain.md) | Terrain operations and Bryce's Terrain Editor tools |
| [Tools](docs/tools.md) | All 53 tools, and how rendering works |
| [Saving and loading](docs/saving-and-loading.md) | Opening, saving and unsaved-work handling |
| [The bridge](docs/bridge.md) | The optional DLL and the interface tools |
| [Examples](docs/examples.md) | Gallery scripts and how to render them |
| [Status](docs/status.md) | What has been confirmed in Bryce and what has not |
| [Safety and limitations](docs/safety-and-limitations.md) | Guard rails and known gaps |
| [Troubleshooting](docs/troubleshooting.md) | First run checklist |
| [File formats](docs/file-formats.md) | How the `.br3` and related files work |
| [Development](docs/development.md) | Running the tests |

## Status

Version 0.20.0. The Python code has automated tests. Much of the file editing is confirmed
in a running Bryce, while some features have not been rendered yet; [docs/status.md](docs/status.md)
lists each one.

## License

GPL-3.0. See [LICENSE](LICENSE).
