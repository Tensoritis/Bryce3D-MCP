# The bridge

`bryce_connect_bridge` (with your agreement) loads `bryce3d_bridge.dll` into the running
Bryce. Source: [bridge/bridge.c](bridge/bridge.c). To check it on your PC first, without
any input or scene changes:

```powershell
.venv\Scripts\python -m bryce3d_mcp --check-bridge
```

It writes `bridge-report.json` and `bridge-capture.png` to the output folder.

- It intercepts the Windows calls Bryce and `Axiom.dll` use to read the mouse and keyboard,
  and two Axiom functions (is Bryce in front, is input waiting). While virtual input is off
  they all pass straight through. It is switched off after each tool call, when the
  connection ends, and after 30 idle seconds.
- It talks over a local named pipe for that one process and refuses remote clients.
- Apart from the temporary hooks in memory, it changes one thing in Bryce only when asked:
  the "unsaved changes" flag, when you agree to discard work. No file on disk is modified.
  Closing Bryce removes it.
- It supports **only this build** of Bryce 3D and refuses anything else (it checks the
  files' hashes and the code it is about to patch).
- Loading a DLL into another program is something antivirus software may block or flag.
- The built DLL is included. To rebuild it you need LLVM (`clang`, `lld-link`,
  `llvm-dlltool`): `python bridge/build.py`. The build is reproducible byte for byte.


## Interface tools

With the bridge connected, these use its virtual mouse and keyboard. The interface tools can create all 30 objects on the Create palette (planes, terrain,
stone, lattice, solids, 2D objects, lights) with exact values and material presets.
Anything else can be reached through `screenshot`, `hover`, `click`, `drag` and keys.

### `build_scene` description

```json
[
  {"type": "cylinder", "name": "Column", "position": [0, 6, 0], "size": [8, 50, 8],
   "on_ground": true, "material": "white", "repeat": {"count": 10, "radius": 55}}
]
```

Units are Bryce units and Y is up. `position` is the object's center, unless `on_ground` is
set, which makes the Y value the base. A default cube is 20.48 on each side. See
[examples/temple.json](../examples/temple.json) (13 objects). The whole list is validated before
any input is sent. If a step fails, the result says where, and `start_at` resumes.
