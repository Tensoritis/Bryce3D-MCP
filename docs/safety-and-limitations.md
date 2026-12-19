# Safety and limitations

# Safety

- Real input needs `BRYCE3D_REAL_INPUT=1`. It is sent only while a Bryce window is in the foreground. Clicks are also refused if
  another window covers the target point.
- Move the mouse during a running sequence and it stops.
- Nothing is typed into a dialog or clicked in a preset library unless that pop-up is
  detected on screen. Failed object creation stops the build, so the previous object is not
  edited by mistake.
- File tools never change the source file or overwrite an existing one.
- Commands that can discard work or write files, delete keys, and answering a Bryce question
  need `confirm=true`. Alt+Tab,
  Alt+F4, the Windows key and similar are blocked.
- Pictures are drawn by Bryce's own windows (`PrintWindow`), never copied from the screen,
  so other programs cannot appear in them. (An earlier version captured the screen and
  could save a picture of whatever was in front.)
- Raw `click` and `drag` cannot know what a button does. Keep your client's tool approval on
  for work you care about, and save a copy of important scenes first.

`confirm` and `overwrite` are guard rails against accidents. They are set by the agent, so
they are not a security boundary.


# Limitations

Not everything in Bryce 3D is covered by the file tools:

- Not every Bryce 3D feature can be driven from files. New in 0.19.0: the Deep Texture
  Editor (deep_texture op), keys on texture placement and on light edge softness. Bryce
  itself keeps no tracks for the sky's on/off switches or a texture's noise and colors,
  so those cannot be keyed in Bryce either. New in 0.20.0: the camera's 2D pan and
  scale (set and keyed), keys on torus radius, and terrain clipping (set and keyed).
  New in 0.18.0: families and family colours (attributes op),
  Pict Objects (pict_object op), camera memory dots (memory_dot op), keys on joined
  objects, Bryce's Preferences box (bryce_preferences tool) and Mac-saved scenes
  (br3_resave_in_bryce tool, which has Bryce re-save them the Windows way). Some of these
  can be reached by clicking through the bridge. This list may not be complete.
- Object presets saved on a Mac (all 31 in `Rocks&Trees.obp`) cannot be inserted by the
  file tools; insert them with insert_library_object and save the scene.
- Inside the Labs, the agent works by looking and clicking; there are no per-control tools.
- New meshes carry no texture coordinates; up to 50,000 triangles each. In a real render,
  new meshes with a procedural color texture drew bright rectangles around themselves.
  The cause is not known, so give meshes plain colors and use textures for bump.
- Which way a terrain's rows run against the scene's axes has not been settled from a
  render. The preview and a heightmap you import could be turned a quarter circle from
  what Bryce shows.
- Only some Terrain Editor tools are rewritten (see Terrain operations); the other terrain
  operations are this project's own.
- `br3_open_in_bryce` needs a path made of Windows ANSI characters, under 260 bytes.
- Only Bryce 3D is supported, and the bridge only the build it was made for.
- Without the bridge, unsaved work cannot be detected in advance.
- Interface coordinates were measured at 1920x1080. Windows display scaling is untested.
- If Bryce runs as administrator, the server must too.
