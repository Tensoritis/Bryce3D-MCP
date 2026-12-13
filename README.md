# Bryce3D-MCP

MCP Server to allow AI Agents to interact with the Bryce3D modeling, rendering and animation software.

Built against the original MetaCreations **Bryce 3D** (1997) on Windows. Bryce 3D has no
scripting API, so the file formats and parts of the program were reverse engineered. The
server works four ways:

1. **Scene files (preferred).** The agent builds and edits `.br3` scenes directly: objects,
   new 3D shapes, groups and booleans, materials, textures, Bryce's own preset models,
   materials and skies, terrain heights, camera, sun, sky and moon, keyframes and time
   curves on Bryce's own timeline, motion paths, plus animations as a series of scenes.
   Each edit returns a preview picture.
2. **Window messages.** To render, run menu commands, load, save, answer Windows file
   dialogs and take pictures, the server talks to Bryce's window directly. Bryce can stay
   behind your other windows.
3. **The bridge (optional).** A small DLL from this repository, loaded into the running
   Bryce, gives it a virtual mouse and keyboard that only Bryce sees, reports unsaved
   work and shows when Bryce is busy. This reaches inside the Terrain Editor, Materials
   Lab, Sky Lab and Motion Lab while your own mouse stays yours.
4. **Real mouse and keyboard.** Off unless you set `BRYCE3D_REAL_INPUT=1`.

Ways 1 to 3 never move your mouse or type on your keyboard.

## The agent loop

```
br3_new / br3_edit  ->  look at the preview  ->  br3_edit again  ->  ...
        |
        +-> br3_render            the real Bryce picture, for the agent to review
        +-> br3_export_obj        geometry for other software
        +-> br3_animate           keyframes and paths, then br3_render_animation
```

Every edit writes a **new** file, so any earlier step can be reopened. A batch either
applies completely or writes nothing.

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
   "size": [14, 44, 14], "material": {"color": "#e8e2d2"}},
  {"op": "add", "kind": "cone", "name": "Roof", "position": [-48, 53, -20],
   "size": [20, 18, 20], "material": {"color": "#b32a1e"}}
]
```

| Operation | What it does |
| --- | --- |
| `add` | New plane, cube, sphere, torus, cylinder, pyramid, cone, disk, 2D face (`2d_face`), terrain, lattice, mesh or one of four lights. Also every other Create palette button: `ellipsoid`, `squashed_sphere`, `tuboid`, `stretched_cylinder`, `squashed_cylinder`, `stretched_cube`, `brickoid`, `stretched_pyramid`, `squashed_pyramid`, `stretched_cone`, `squashed_cone`, `water_plane`, `cloud_plane`, `ground_plane`, `stone`, `symmetrical_lattice` (see [Create palette variants](#create-palette-variants)) |
| `align` | **Bryce's Align**: line objects up along x, y or z by their low ends, centres or high ends (`end`: min/center/max, or Bryce's left/right, bottom/top, front/back), measured on their real outlines. The line is that edge of the whole selection unless `to` names an object or gives a number. `distribute` spreads them evenly instead |
| `randomize` | **Bryce's Randomize**: scatter (`position`), turn (`rotation`) and resize (`size`, a share) by random amounts; `mode` 2d keeps heights (2D Disperse); `seed` repeats a result |
| `replicate` | **Multi-Replicate**: `count` copies, each moved by `offset`, turned by `rotation` and sized by `scale` once more than the last; `scale_offset` is Bryce's Scale Translation box |
| `land` | **Land**: drop objects onto the ground or the highest object below them, or onto the object named `on` |
| `snap` | **Snap to Grid**: put centres (or bases, with `base`) on a grid of `grid` Bryce units (10.24 by default) |
| `convert` | **Convert**: replace an object with another kind in the same place, size, turn, boolean role and material (textures included) |
| `attributes` | **Object Attributes**: true/false `hidden` (not rendered), `locked`, `show_as_box`, `show_origin`; the Animation tab's `trajectory` (hidden, selected, always), `handles`, `tangents`, `ribbon`, `align_to_path`, and `motion` (`one_shot`, `circular`, `pendulum`, `repeat`: how an animated object plays past its last key) |
| `torus` | **Edit Torus**: `radius` 1 (a thin ring) to 512 (the hole closes); Bryce's default is 256 |
| `light_gel` | **Texture Gels and Pict Gels** of Edit Light: the light shines through a material `preset`, a procedural `texture`, a `picture` file, or plain `material` settings (`color` tints the light). `remove` takes the gel off |
| `set` | Rename, move, scale or size, rotate, recolor an object |
| `duplicate`, `delete` | Copy or remove an object or group |
| `group`, `ungroup` | Group objects. `negative` and `intersect` make booleans |
| `join`, `unjoin` | **Bryce's object linking**: a parent carries what is joined to it (see [Linking and tracking](#linking-and-tracking)) |
| `track`, `untrack` | Keep an object, a spot light or the camera facing another object |
| `insert_preset` | One of Bryce's ready-made models: 30 mountains, 30 boolean models, tutorial scenes |
| `material_preset` | One of Bryce's 48 bundled materials (Mirror, Metallic Chrome, checkerboards, woods, metals), then adjust it |
| `texture` | Drive a material channel with a named Bryce texture. `BasicSin24` on `bump` makes ripples |
| `document` | **Picture size and render settings**, saved in the scene: `size` (any width and height from 64 to 4096, or one of Bryce's six sizes), `antialiasing` (off, normal, fine art), spatial `optimisation` (off, low, high), `render_type` (normal, mask, distance, altitude, or panorama for Bryce's 360 Panorama Render) and `report_render_time` (turn it off so a report box does not appear after rendering) |
| `picture` | **Your own picture** (PNG, JPEG...) on an object, stored inside the scene, up to 1024 pixels a side. Choose the `channels` (color and ambient color by default), how often it tiles (`repeat`) and the wrapping `mapping`. The first picture is built from one in Bryce's `Tutorial.obp` preset file, so `BRYCE3D_INSTALL` must be found |
| `sky_preset` | The sky and sun of one of Bryce's 42 sky presets |
| `light` (a field of `add`, `set`, `duplicate`) | A light's `color`, `intensity` (0 to 100, as in Bryce's Edit Light box; new lights have 25), `falloff` (`linear`, `squared`, `none`), `edge_softness` for spot, square spot and parallel lights, and true/false `casts_shadows`, `infinite` and `visible` |
| `terrain` | Reshape a terrain from its own heights or any picture, using the terrain operations below; `clip` [low, high] is the Terrain Editor's clipping bracket (0 to 1 of its height) |
| `mesh` | A **new 3D shape** written straight into the scene: `extrude` an outline, `lathe` a profile, `custom` points and faces, or an `obj` file. Edges sharper than `smooth_angle` (40) stay crisp |
| `texture_scale` | Multiply a procedural texture's three scale numbers. They count how often the pattern repeats, so 2 makes it half as big |
| `texture_edit` | How a procedural texture wraps (`mapping`: object_space, world_space, parametric, parametric_scaled, world_top, spherical, cylindrical, reflection_map, random, object_top, object_front), its `scale`, `offset` and `rotation`, and its colors: `replace_colors` swaps one color for another, `color_sets` sets any of its four sets of three |
| `keyframes` | **Animate on Bryce's own timeline**: objects, the camera, sun, sky, materials, lamps (color, intensity, edge softness), the placement of procedural textures (scale, offset, rotation), a torus's radius and a terrain's clipping, with a `curve` that shapes the timing (see [Animation](#animation)) |
| `deep_texture` | What Bryce's Deep Texture Editor does: 1 to 3 components and how they blend (19 blend modes), and for each component its noise (27 types, 13 modes, octaves, 1D/2D/3D, direction, frequency), phase, filter (14 types with a, b, c), color mode (17), RGB or HLS, three colors and outputs (color, alpha, bump); the combination's phase, filter, color mode and colors |
| `path` | A new Bryce path object through your points, open or closed |
| `follow_path` | Move an object or the camera along a path: one in the scene, one of Bryce's 30, or a list of points |
| `time_marker` | Move Bryce's time marker, so the scene opens, previews and renders at that moment |
| `camera` | Position, heading, pitch or `look_at`, `bank` (tilt: positive drops the right end of the horizon), field of view, and the 2D Projection: `pan` [x, y] in picture widths and heights (Bryce's Pan H and Pan V; positive x moves the picture right, positive y down) and `scale` (Bryce's Scale %, 100 unchanged) |
| `sun` | Azimuth (relative to the camera: 0 ahead, 90 right, 180 behind), altitude, colors |
| `sky` | `settings`: single sky values by name, including the moon phase (`MoonPhAng`, `MoonPhTA`, `MoonPhES`, `MoonPhHard`). `switches`: the sky mode (`soft`, `darker`, `custom`, `off`), `volumetric` (`off`, `rough`, `fine`) and true/false for stratus and cumulus clouds, cloud shadows, linked or fixed clouds, sun linked to view, haze and fog blended with the sun, rainbow and secondary rainbow, halo rings, illusion, moon image and phase, stars and comets |

`br3_presets` lists every preset by name, read from your own Bryce folder (found from the
running program, or set `BRYCE3D_INSTALL`).

Units are Bryce units and Y is up. `position` is the object's center. A cube at scale 1 is
20.48 on each side; a terrain at scale 1 is 20.48 wide and 10.24 tall, so one placed at half
its height stands on the ground. Giving `size` avoids the difference. Material colors are `#rrggbb`. Material numbers (`diffuse`, `ambient`,
`specular`, `transparency`, `reflection`, `bump`, `metallic`, `density`) use 1.0 for 100%;
`refraction` is the index (1.0 bends nothing, 1.33 is like water). Giving a plain value to a
textured channel removes the texture from that channel only.

**Ambient color matters.** Bryce lights a surface's shaded side with `ambient_color` times
`ambient`, whatever `color` is, and its flat preset materials have a white ambient color
that washes everything out. So when you give `color` alone and the ambient color is still
a grey, or the same as the old color, it takes the new color too (color keys included). An
ambient color you chose, textured or animated differently is left alone. For soft, deep
shadows give a darker or bluer `ambient_color` yourself.

### One-time setup: the template file

New objects are copied from a scene saved by **your own** Bryce, so none of Bryce's data is
shipped here. In Bryce, create one of each object you want from the Create palette, then
save the scene as `templates.br3` in the output folder (or point `BRYCE3D_TEMPLATES` at it).
`br3_status` reports which kinds it can supply. **The `mesh` operation needs one mesh in
it, so include a stone.**

### Create palette variants

Bryce's stretched and squashed buttons do not scale an object: they give the plain shape
a **base matrix** (at 284 in the object record) that stretches it before anything else.
A plain object has 2 there for cubes and pyramids and 1 for the others. The variants
were read from a scene in which Bryce 3D made one of each:

| Kind | Made from | Stretch (x, y, z) |
| --- | --- | --- |
| `ellipsoid`, `squashed_sphere` | sphere | 1, 2, 1 / 1, 0.5, 1 (turned) |
| `tuboid` | cylinder | 2, 0.25, 0.25 (lying along x) |
| `stretched_cylinder`, `squashed_cylinder` | cylinder | 1, 2, 0.5 / 1, 0.25, 1 |
| `stretched_cube`, `brickoid` | cube | 0.5, 2, 1 / 0.25, 0.25, 1 |
| `stretched_pyramid`, `squashed_pyramid` | pyramid | 0.5, 2, 1 / 1, 0.25, 1 |
| `stretched_cone`, `squashed_cone` | cone | 0.5, 2, 1 / 0.5, 0.5, 2 (turned) |

They stand on the ground unless given a `position`, and `size` and `scale` work on top
of the stretch. `water_plane` and `cloud_plane` copy their material from a plane of that
kind in the template (a plane with a bump or refraction, and one with a textured
transparency); `ground_plane` uses a plain one. `stone` and `symmetrical_lattice` are
the template's mesh and lattice. To use `2d_face` and `water_plane`, save one of each in
the template file.

## Animation

There are two ways. **Bryce's own timeline** puts keys inside one scene, which you can play,
change and render in Bryce:

```json
[
  {"op": "keyframes", "name": "Ball", "duration": 4,
   "keys": [{"frame": 0, "position": [-40, 10, 0]},
            {"frame": 30, "position": [0, 40, 0]},
            {"time": 4, "position": [40, 10, 0]}]},
  {"op": "time_marker", "frame": 30}
]
```

- A `keyframes` operation replaces the keys of the channels it names. A channel given only
  one key stops being animated.
- The length always reaches the last key; `duration` can make it longer. Frames run at the
  scene's own rate (15 a second in Bryce's new scenes).
- `br3_info` lists what is animated, with its keys and curves. To look at any moment, use
  `time_marker`, then preview or render.
- `set` with a new `position` moves the **whole motion**. An animated rotation or scale is
  changed with `keyframes`. The `camera`, `sun`, `sky`, `material` and light operations
  refuse to overwrite an animated setting. Animated objects cannot be grouped or
  ungrouped. `duplicate` keeps the motion; an object newly added from a template starts
  still.
- Put rotation keys less than 180 degrees apart: each turn takes the short way.

### What can be keyed

| `target` | Settings a key may set |
| --- | --- |
| `object` (default, with `name`) | `position`, `rotation`, `scale` |
| `camera` | `position`, `heading`, `pitch`, `bank`, `look_at`, `fov`, `pan`, `scale`. Heading, pitch and bank share one Bryce track. Headings are taken literally (0 to 360 is one full turn); `look_at` turns the short way |
| `sun` | `azimuth`, `altitude`, `disc_color`, `halo_color` |
| `sky` | Bryce's sky values by name, the same ones the `sky` operation takes. On/off switches cannot be keyed |
| `material` (with `name`) | `color`, `ambient_color`, `diffuse`, `ambient`, `transparency`, `reflection`, `bump` and the other material numbers and colors |
| `light` (with `name`) | `color`, `intensity`, `edge_softness` (0-100; [x, y] for square spot and parallel lights). Bryce had saved no such records on its lamps in the scenes seen, so they are built here |
| `texture` (with `name`) | `scale`, `offset`, `rotation` of the object's procedural textures |
| `shape` (with `name`) | A torus's `radius` (1-512) or a terrain's `clip` [low, high] |

A scene saved by Bryce already holds these records with one key each, so use a scene or
template that came from your Bryce.

### How Bryce moves between keys

The preview and `time_marker` work this out as follows (how well each rule is checked is
under Status):

| What is keyed | Between two keys |
| --- | --- |
| Position | **A smooth curve through all the keys**, so three or more keys swing wide at a turn. With only two keys the line is straight, but the motion starts and ends at 1.5 times its average speed and drops to 0.75 times in the middle. The camera's position works the same way |
| Rotation of an object | A smooth turn at an even rate (quaternion blend). Not every Bryce scene agrees; see Status |
| Direction of the sun | A straight blend, kept at length 1 |
| Size, camera angles and field of view, colors, material, sky and lamp numbers | Straight lines |

To keep an object on straight legs, put an extra key close to each side of a corner.

### The shape of Bryce's curves

`curve` shapes the **timing** of a channel: how far along its keys it has got at each
moment, from its first key to its last. This is the curve Bryce stores on a track. It
changes when things happen, and the table above still decides the route.

```json
[
  {"op": "keyframes", "name": "Ball", "curve": "ease",
   "keys": [{"frame": 0, "position": [-40, 10, 0]}, {"frame": 60, "position": [40, 10, 0]}]},
  {"op": "keyframes", "target": "camera", "curve": {"fov": "hold"},
   "keys": [{"frame": 0, "fov": 60}, {"frame": 60, "fov": 30}]},
  {"op": "keyframes", "name": "Ball", "curve": [[0, 0], [0.3, 0.8, "smooth"], [1, 1]]}
]
```

- Named shapes: `linear` (removes the curve), `ease`, `ease_in`, `ease_out` and `hold`.
- Or give your own points `[time, progress, "smooth" or "straight"]`, from `[0, 0]` to
  `[1, 1]`. The word says whether the stretch **starting** at that point is curved.
- One curve for every channel, or an object naming channels. `curve` without `keys`
  reshapes motion that is already there.
- The handles of the curve are built by rules read from Bryce's code. They agreed with
  Bryce's own routine, run in an emulator, on 20,000 random curve stretches.
- The curve spans the whole motion, from first key to last, not each gap between keys. To
  slow down at a middle key, put curve points around that key's time.

### Motion paths

```json
[
  {"op": "path", "name": "Track", "closed": true,
   "points": [[60, 15, 0], [0, 25, 60], [-60, 15, 0], [0, 8, -60]]},
  {"op": "follow_path", "name": "Ball", "path": "Track", "end": 90, "face": true},
  {"op": "path", "name": "Bounce", "smooth": false,
   "points": [[0, 48, 0], {"at": [18, 6, 0], "tension": 0.9}, [32, 34, 0],
              {"at": [46, 6, 0], "tension": 0.9}, [56, 22, 0], [66, 6, 0]]},
  {"op": "follow_path", "target": "camera", "preset": "Horse Shoe", "centre": [0, 40, 0],
   "scale": 1.5, "end": 90, "look_at": [0, 10, 0], "curve": "ease"}
]
```

- `path` makes a real Bryce path object. Bryce's 30 ready-made ones can be added with
  `insert_preset` and `"library": "Paths"`. A path can be moved, but not resized or turned.
- **Fixed in 0.15.0:** the first path in Bryce's `Paths.obp` holds about two billion in
  the matrix Bryce draws a path through, where 1 belongs. Versions before 0.15.0 copied
  it into every new path. That is very likely why Bryce drew one of our check scenes
  with very long upright lines. New paths and inserted path presets now get a clean
  matrix. Scenes made earlier keep the bad value: build them again. The fix has not yet
  been seen in Bryce.
- With `smooth` true (the default), many points are saved along an even curve through
  yours, which never loops back on itself.
- With `smooth` false, exactly your points are saved and Bryce draws **its own curve**
  through them. Each point may be `{"at": [x, y, z], "tension": t, "continuity": c,
  "bias": b}`, each from -1 to 1. Tension tightens the curve (1 on every inner point gives
  straight lines), continuity breaks it into a corner and bias leans it to one side of the
  point. Widely uneven spacing can make Bryce's curve loop.
- `follow_path` writes ordinary position keys along the route at a steady speed (a `curve`
  changes the speed), one for every frame by default. On a sharp bounce that stayed
  within 0.01% of the route's size and 1% of an even speed; about a third as many keys
  drifted 0.4% and varied in speed from 64% to 123%. `keys` sets the number. `face` turns
  the follower the way it travels; `look_at` keeps the camera on one spot; `centre`,
  `scale` and `turn` refit the route.
- A path object or preset is followed along the curve Bryce draws for it.
- By default the follower gets its own position keys, so editing the path in Bryce
  afterwards does not move it. With `"native": true` it is put on **Bryce's own path
  link** instead (see below). A point's twist is not used either way.

### Linking and tracking

```json
[
  {"op": "join", "name": "Moon", "to": "Planet"},
  {"op": "keyframes", "name": "Planet", "duration": 3, "keys": [
    {"frame": 0, "rotation": [0, 0, 0]}, {"frame": 90, "rotation": [0, 120, 0]}]},
  {"op": "track", "name": "camera", "target": "Planet"},
  {"op": "track", "name": "Spot 1", "target": "Moon"},
  {"op": "follow_path", "name": "Ship", "path": "Orbit", "native": true, "end": 90}
]
```

- `join` makes one object the child of another. Nothing moves when they are joined.
  Afterwards, moving, turning or resizing the parent (by hand or by keys) carries the
  child along. Links can be chained. Positions, sizes and rotations are still given and
  reported in scene terms.
- A joined object cannot have keys of its own yet: key the parent. It cannot be grouped
  or duplicated until it is unjoined, and a group cannot be a parent. A parent stretched
  unevenly cannot take a child that is turned inside it, because that needs a slant.
  Deleting a parent leaves its children where they are.
- `track` turns the follower to face its target and keeps it that way as either moves.
  Objects face it with their **+z side** (a cone's tip does not point at it; a long box
  built along z does), spot and square spot lights with their beam, and the camera looks
  at it. `untrack` gives an object its earlier rotation back. Parallel light tracking
  has no saved example to check against.
- `follow_path` with `native` joins the object to a path object in the scene and stores
  how far along it is at each time, as Bryce does. Move the path and the object comes
  too. It takes `start`, `end`, `reverse`, `curve` and `duration`, and the follower is
  not turned to face its direction of travel (the `face` option belongs to ordinary keys).

**How sure is this?** The layouts were read from the Mac-saved scenes on the Bryce CD,
which hold 75 joins, riders on paths and many tracking links. Of 73 tracking links
tested, 72 point at their target within 0.001 degrees when worked out as here; one camera
is about 4.5 degrees off. The 18 Windows-saved CD scenes hold only groups; their lists match
what is written here, but **none has a tracking list or a path link, and none of these
three features made here has been opened in Bryce.**

**One scene per frame** works for everything, including the camera and sky. `br3_animate` takes keyframes and paths and writes **one ordinary scene per frame**, with a
preview GIF. `br3_render_animation` renders the frames in Bryce a few at a time (it can be
resumed) and joins them into `render.gif`.

```json
[
  {"target": "camera", "look_at_object": "Vase",
   "path": {"points": [[0, 70, -160], [160, 55, 0], [0, 90, 160], [-160, 55, 0]],
            "closed": true},
   "keys": [{"frame": 0, "bank": -9}, {"frame": 12, "bank": 9}, {"frame": 23, "bank": -9}]},
  {"target": "object", "name": "Star",
   "keys": [{"frame": 0, "rotation": [-70, 0, 0]}, {"frame": 23, "rotation": [-70, 345, 0]}]}
]
```

Tracks can drive the camera (position, look_at, heading, pitch, bank, fov), any object
(position, rotation, scale, size, material, a light's numbers and color), the sun and sky
settings. A camera or object can follow a smooth path at a steady speed, optionally facing
the way it travels. Easing is `linear`, `ease` or `smooth`. Up to 600 frames; each is a
full scene file, so large scenes use a lot of disk space.

## Saving and loading

| Tool | What it does |
| --- | --- |
| `load_file` | Open a scene, merge one into the current scene, or import a model into the running Bryce. For unsaved work choose `stop` (default), `save` (to `save_current_to`, then open) or `discard` |
| `save_scene` | Save, or Save As to a `.br3` path. With a path, success is reported only once a complete scene file has been written. Existing files need `overwrite` |
| `answer_save_box` | Press Don't Save, Cancel or Save on Bryce's own "Do you want to save your changes?" box (needs the bridge) |

That box is drawn by Bryce, so Windows tools cannot see it. The server recognizes it in a
picture of Bryce's window (checked against the two pictures of it from a real run). The
`br3_` file tools read and write scene files without Bryce running at all.

## The bridge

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

## Examples

[examples/gallery.py](examples/gallery.py) holds five scenes written only with the
operations above, using textured materials, eroded terrains, preset skies and new meshes
that the script builds itself:

- **dream_sea** - mirrored checkerboard water, a glass stairway, a fluted column with a
  carved jar, a curved slide, jagged pink peaks and a ribbon of 6,000 rainbow flecks
- **silver_drops** - chrome spheres over rippled water under a tilted horizon
- **orrery** - a gyroscope of thin chrome rings beside a crystal citadel on eroded crags
- **far_world** - Bryce's banded Jupiter material as a giant planet, a rock massif with a
  hole through it (one new mesh), broken ground from 512 x 512 terrains whose heights the
  script computes, two sheets of mist, layered blue ranges, boulders and asteroids
- **colour_generation** - tilted glass cubes, one carved by a boolean

They are rendered in the order that tests plain shapes first and new meshes last. The
larger scenes are 10 to 15 MB each.

On Windows, start Bryce and double-click `render-gallery.bat`. Your template needs a stone.
It asks whether to load the bridge, never discards unsaved work unless you type `DISCARD`,
stops at the first problem and writes the pictures and a `render_log.json` to
`workspace\gallery`. To redo one scene, run `render-gallery.bat 04_far_world`.

All five rendered on Windows with version 0.5.1, with no dialogs, in 8 seconds to 10
minutes each. Those renders showed that new meshes came out at double size and terrains at
half the stated height, plus a missing boolean part; all three were fixed in 0.6.0.

**far_world was rebuilt in 0.15.0 and has not been rendered in Bryce since.** Its last
render showed a flat grey planet, because the scene set the main color and left the
material's white ambient color in place, and bright rectangles around the meshes that had
a color texture. The new scene sets both colors and keeps color textures off its meshes.
It needs Bryce's own preset files, builds in a minute or two and is about 23 MB.

### y2k_gallery - twenty-five scenes

[examples/y2k_gallery.py](examples/y2k_gallery.py) is a second gallery, of short scenes in
the 1990s CG style: chrome rings over mirrored checkerboards, low-poly islands, glowing
crystal caverns, bowling lanes in space and magenta sunsets with neon grids. It uses the
same operations, plus a few helpers it defines itself (a lathe for turned shapes, faceted
ranges, neon dashes, a sky with a lit sun disc):

```
python examples/y2k_gallery.py build             # .br3 and preview per scene
python examples/y2k_gallery.py render            # through a running Bryce
python examples/y2k_gallery.py render 05_neon_grid_horizon   # just one
```

`build` writes `<name>.br3` and `<name>_preview.png` into `workspace\gallery\example`;
`render` opens each scene in Bryce through the bridge, saves `<name>_render.png` beside it
and keeps `render_log.json`. Both default to all twenty-five scenes and stop at the first
problem. All twenty-five built and rendered on version 0.16.0, in a few seconds each.

Two lessons from that pass are worth repeating. A sphere painted with a `glow` material is
a bright object, not a light: in a scene whose ground sits in shadow it still reads as a
dark disc, so suns and moons are drawn by the sky instead (`{"op": "sun", ...}` for a disc)
or made of chrome, which reflects the sky. And a document size above the default makes
Bryce's render window larger than the area the bridge captures, which returns black
pictures: leave the document at its own size and let the render window follow it.

### nostalgia_gallery - ten landscape scenes

[examples/nostalgia_gallery.py](examples/nostalgia_gallery.py) is a third gallery, of wide
1990s Bryce landscapes: an ember canyon, frozen peaks, a basalt volcano, a ringed giant, a
pearl moon over a mirror sea, a desert arch, floating islands, a neon crystal hollow, a
wireframe dune sea and a chrome-framed sunset. Each uses eroded heightfield terrains,
Bryce's preset skies and sun discs, mirror water and a few new meshes. Two scenes carry
keyframes on Bryce's own timeline (a slow camera drift and a rising sun), held at frame 60:

```
python examples/nostalgia_gallery.py build
python examples/nostalgia_gallery.py render --discard
python examples/nostalgia_gallery.py render 03_black_sand_isle
```

Scenes are written at 960x540 with the render report turned off, and each picture is the
bitmap Bryce writes when the scene is saved after rendering. The interface grows with the
document size, so this gallery's render watcher follows the frame window's own picture
instead of the 640x480 layout points. All ten built and rendered on Windows with version
0.16.0; the crystal scene, with thirty translucent gems, is the slow one (about six
minutes), the rest took seconds to two minutes.

## Status - read this first

Version 0.20.0. The Python code has automated tests, run on Linux. The bridge DLL is tested
in a harness that loads your real `Bryce 3D.exe` and `Axiom.dll` on Linux with stand-ins for
Windows. **Parts of it have not run on Windows yet; see the table.**

| What | State |
| --- | --- |
| Opening and rendering scenes edited by this code | **Confirmed in Bryce** (earlier version) |
| Adding sphere, cube, torus, cylinder, cone and pyramid; duplicate; move, scale, delete; rotation about X and Y; material color; sun direction | **Confirmed in Bryce** (a 13-object demo matched within about 2 pixels) |
| A generated terrain | **Confirmed in Bryce** to appear. Heights survived Bryce re-saving the file exactly |
| Opening a scene, rendering from the menu by message, and pictures of Bryce's window | **Confirmed in Bryce** with the bridge loaded |
| New mesh shapes | **Rendered in Bryce.** **Fixed in 0.6.0:** they were double size. With that one change the preview matches the renders shape for shape |
| Terrain height | **Fixed in 0.6.0:** terrains are half as tall as earlier versions said. Bryce's mountain presets sit at half their height, and a render agrees |
| Sky and sun settings | **Fixed in 0.5.0:** earlier versions did not write the copy Bryce draws from. All 38 cached positions agree with the settings in four Bryce-saved scenes. Preset skies and the sun direction rendered; single values not checked in a render |
| Sky mode and switches | New in 0.6.0. Each bit was read from the code that fills Bryce's menu and Sky & Fog window, and every preset sky with its atmosphere on has exactly one mode. **Not rendered** |
| Light settings | New in 0.7.0. Each was read from the code behind Bryce's Edit Light window, and lights saved by Bryce read back as new lights do in Bryce (white, intensity 25). Where Bryce saved separate color and intensity records for a light (seen once, on a scene's sun), they match the values read from the light. Light gels and the light radius and shadow ambience values that animations can drive are not covered. **Not rendered** |
| Picture textures | New in 0.9.0. The picture format was read from Bryce's graphics library: its tutorial pictures and interface art decode with correct colors and readable text, and pictures written here decode back exactly. A picture stored in a scene Bryce itself saved (64 x 64), decoded and written again, matches **byte for byte**, size record included. **Not rendered**, so how `repeat` looks on a surface is unconfirmed |
| Terrain Editor tools | New in 0.10.0. Read instruction by instruction and checked here for behavior on Bryce's mountain presets. **Not compared with Bryce's editor** on the same terrain, and the drag direction of two-way buttons is a choice made here |
| Document and render settings | New in 0.11.0. Matched field by field to the code with which Bryce loads them and to its Render Options menu, and the settings of ten saved scenes read correctly. **Changed settings have not been opened in Bryce**, except the 360 panorama render (0.18.0), which rendered as a panorama. Capturing the rendered picture is only measured for the default size |
| Camera including bank | Reading matches a real render within 1.7 pixels. Writing and bank **rendered**: a negative bank raises the right end of the horizon |
| Textures from the `texture` operation | **Rendered** (water ripples, rock color) after the 0.5.1 fix: each texture link needs its type marker |
| Texture scale and wrapping | New in 0.8.0. Read from Bryce's mapping code: the coordinate is multiplied by the scale, so bigger numbers repeat more often. The 11 wrapping modes follow the order in Bryce's help file, which agrees with what the code computes for each. All of Bryce's own textures read as world space with no offset or rotation. Colors are stored blue first (checked with the wood and desert textures). **No edited texture has been rendered.** Which of the four color sets a given texture draws with depends on how it is built |
| Preset materials and skies, rotation about Z | **Rendered** |
| Booleans | In the first render the carved cube was missing. 0.6.0 writes the extra flags Bryce's own boolean parts have. **Not rendered since** |
| Preset models, plain groups, lights, disk, lattice | Layouts read from Bryce's own files; all 154 bundled presets load with every link intact. **Not opened in Bryce yet** |
| Position, rotation and scale keyframes | **Confirmed moving in Bryce** with a test scene that animates one object each way. Rebuilding two-key position records that Bryce saved matches them **byte for byte** |
| Material colors | **Changed in 0.15.0.** The shaded side of a surface in a Bryce render matched ambient color times ambient value (159 to 161 measured, 158 predicted), so `color` now takes the ambient color along. **Fixed:** material tracks that this server had to create (for a material without one) were too short for a color; new ones now repeat the material's channel block, as all of Bryce's own tracks in the template do. Neither change has been rendered |
| Time curves | Layout and handle rules read from Bryce's code, and the rules match its own curve routine. Positions worked out through a curve match what Bryce saved in a CD scene. **A curve made here has not been played in Bryce** |
| Movement between keys | **Changed in 0.14.0:** earlier versions moved positions in straight lines, which Bryce does not. Checked against the values Bryce saved at its time marker in the animated scenes on the Bryce CD: all of more than 400 in-between positions agree to within a millionth of a file unit. Straight blending agrees for the field of view, a lamp's brightness, a material color, the sky and sun colors and numbers tested (in one or a few cases each) and 4 of 5 camera angles (the fifth lies outside both of its keys). The sun's direction agrees in both cases. **Object rotation is only partly settled:** it agrees exactly in 3 poses from 2 scenes, but differs by 0.2 to 85 degrees in 3 other scenes, and why is not known. Lamp color and the local origin had no in-between case; the origin uses the position rule because its records are laid out the same way |
| Camera, sun, sky, material and lamp keys | Written into the records Bryce itself keeps for them (lamp records are built here; where the CD's scenes attach lamp records agrees in all 40 cases). **Keys made here have not been played in Bryce** |
| Path objects and `follow_path` | The record was read from Bryce's 30 path presets, which all load and can be followed. **Changed in 0.14.0:** the curve between path points was read from Bryce's code. In two CD scenes, objects on Bryce's own path link sit within 0.00002 file units of that curve; the bounding boxes Bryce saved agree with it, including the effect of tension (one box is about 0.003 off on one side). How far along the path Bryce puts a follower agrees to about 0.03% of its length. Continuity and bias were read from code only, with no saved case. **Fixed in 0.15.0:** paths made here were drawn wrongly in Bryce because of a damaged value copied from one preset; the corrected record has not been opened in Bryce |
| Create palette variants, 2D face | New in 0.18.0. Bryce 3D made one of each in a live session and saved it; the stretch of each variant was read from the scene. Stretched cube, ellipsoid, tuboid and brickoid made here **rendered in Bryce** as expected. Reading scenes Bryce made with these variants now gives their true size (earlier versions reported the plain shape's) |
| Object Attributes, motion modes | New in 0.18.0. Each switch was set alone in Bryce on a fresh cube (motion modes on four animated cubes), saved and compared. A hidden sphere made here **did not render in Bryce**, as it should. The other switches have not been opened in Bryce. Families are not covered |
| Torus thickness, light gels | New in 0.18.0. Found the same way (Edit Torus at three values; a red Simple&Fast Texture Gel). A thin torus and a red gel made here **rendered in Bryce** |
| Camera 2D Projection, torus radius and terrain clipping keys | New in 0.20.0. Pan and scale were set in a scene and Bryce's Camera & 2D Projection box showed them (Pan H 144, Pan V -72, Scale 58.82% for 0.3, -0.2 and a zoom of 1.7). Pan and scale, torus radius and terrain clipping, each set and keyed, **rendered in Bryce** as expected at both ends of the animation, and Bryce kept every new key when it opened and re-saved the scenes |
| Deep Texture Editor, texture and edge-softness keys | New in 0.19.0. Each Deep Texture Editor control was changed alone in Bryce, saved and compared; a record with everything Bryce works out for itself zeroed came back identical, so only the settings are written. A two-component texture made here **rendered in Bryce**, and Bryce's editor showed the values written. Texture scale and rotation keys and spotlight softness keys **rendered in Bryce** at their end frame and survived Bryce opening and saving the scene |
| Edit palette operations (align, randomize, replicate, land, snap, convert) | New in 0.18.0. Built from the existing move, copy and size code, measured on each object's real outline. Distributed, landed and replicated objects **rendered in Bryce** where expected |
| Linking, tracking, native path link | New in 0.16.0. Read from Mac-saved CD scenes (see [Linking and tracking](#linking-and-tracking)). **Not opened in Bryce** |
| Frame-by-frame animation | Frames and previews tested here. Rendering a series is tested against a stand-in only |
| Saving and loading | Save-box detection works on real pictures. The Save As and load steps are **not tried live** |
| The bridge | **Loaded on Windows.** Opening scenes, starting renders from the menu, noticing when each finished and capturing the picture worked for all five gallery scenes |
| Labs (`open_lab`, then click and drag) | Depends on the two rows above. **Not tried live**; the Sky Lab key is unverified |
| Terrain library (`.obp`) reading and encoding | All 32 bundled terrains re-encode byte for byte. Importing an edited one is untried |
| Real mouse and keyboard tools | Button positions measured on a running copy. The input code is untried |

### How good is the preview?

`br3_preview` draws shapes, the ground, a stand-in sky, the sun and ground shadows in a
few seconds (a large scene with many terrains takes longer: about 15 seconds at 480 x 360 for far_world). It lights each
surface from its color, ambient color, diffuse and ambient settings, and draws a
see-through plane below the camera (mist, shallow water) as a flat tint. It also says for each object whether it is in frame, off an edge,
behind the camera or hidden. Against Bryce's render of a test scene, object outlines lined
up within about 2 pixels, and new meshes and terrains line up with the gallery renders. It does **not** show textures (a textured channel shows grey), ripples, Bryce's skies and clouds,
atmosphere, reflections, see-through objects, boolean cuts, object-on-object shadows or light
from light objects.
It draws new meshes and camera tilt. Use it for layout, and `br3_render` for the look: a
textured, reflective scene looks flat and plain in the preview.

## Install (Windows)

Needs Python 3.10 or newer on the same PC as Bryce 3D. Start Bryce, then double-click
`setup.bat`. It installs the server into `.venv`, checks that it can find and picture
Bryce, sets
the output folder to `workspace` inside this folder, and prints the command that registers it.
To do the same by hand:

```powershell
git clone https://github.com/Tensoritis/Bryce3D-MCP.git
cd Bryce3D-MCP
python -m venv .venv
.venv\Scripts\pip install -e .
.venv\Scripts\python -m bryce3d_mcp --check
```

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

### Settings (environment variables)

| Variable | Default | Purpose |
| --- | --- | --- |
| `BRYCE3D_OUTPUT_DIR` | `Documents\Bryce3D-MCP` | Where scenes, terrain files, renders and exports are written |
| `BRYCE3D_TEMPLATES` | `templates.br3` in the output folder | The template scene |
| `BRYCE3D_INSTALL` | found from the running Bryce | The Bryce folder, for its presets |
| `BRYCE3D_EXE` | `bryce 3d.exe` | Executable name used to find Bryce |
| `BRYCE3D_UI_ORIGIN` | auto | `x,y` screen pixel of the top-left of the 640x480 interface |
| `BRYCE3D_REAL_INPUT` | off | `1` lets the interface tools use your real mouse and keyboard when the bridge is not connected |

## Tools (53)

| Group | Tools | Input needed |
| --- | --- | --- |
| Scene files | `br3_status`, `br3_operations`, `br3_presets`, `br3_new`, `br3_edit`, `br3_info`, `br3_preview`, `br3_animate`, `br3_terrain_picture`, `br3_export_obj`, `br3_render_result` | None |
| Run Bryce | `br3_render`, `br3_render_animation`, `br3_open_in_bryce`, `bryce_command`, `open_lab` (Sky Lab needs input), `bryce_file_command`, `list_menus`, `bryce_dialogs`, `press_dialog_button`, `submit_file_dialog` | None (window messages) |
| Files | `load_file`, `save_scene`, `answer_save_box` (needs input) | None |
| Look | `bryce_status`, `screenshot`, `save_render_image`, `render_status`, `render` (`mode="button"` needs input) | None |
| Bridge | `bryce_connect_bridge`, `bryce_disconnect_bridge` | None |
| Terrain libraries | `terrain_list`, `terrain_preview`, `terrain_operations`, `terrain_edit`, `terrain_export` | None |
| Geometry files | `generate_mesh` (OBJ or DXF), `generate_heightmap` | None |
| Reference | `set_ui_origin`, `list_catalog`, `list_commands` | None |
| Build by interface | `build_scene`, `create_object`, `set_attributes`, `apply_material`, `browse_object_library`, `insert_library_object`, `run_command` | Bridge or real input |
| Reach anything else | `hover`, `click`, `drag`, `press_keys`, `type_text` | Bridge or real input |

### Rendering

Bryce does the real rendering. `br3_render` opens a scene in the running Bryce, chooses
Clear and Render from its menu, waits until the picture stops changing and returns it at
on-screen size. All of it is window messages and a picture of Bryce's own window. Bryce
must not be minimized. It refuses to replace unsaved work (known only with the bridge)
unless `discard_changes` is set, and never reports a blank picture as finished. A Windows question box is reported with its buttons; a box that
Bryce draws itself, such as the Render Report, shows only in the picture.

`br3_render_result` reads the `.bmp` that Bryce writes beside a scene (same name), straight
from disk. In testing the bitmap sometimes appeared only after saving in Bryce. For other
formats, `bryce_file_command` runs Export Image or Render to Disk and fills in the file
name; any options box Bryce then shows still needs handling.

### Terrain operations

The `terrain` scene operation and the `terrain_edit` tool (for terrain libraries) share these
operations. Either can start from any picture (a 16-bit PNG keeps full precision):

```json
[
  {"op": "generate", "shape": "mountain", "seed": 11},
  {"op": "ridges", "amount": 0.3},
  {"op": "hydraulic_erosion", "droplets": 40000},
  {"op": "path", "points": [[0, 0.75], [0.45, 0.8], [1, 0.9]], "level": 0.04},
  {"op": "plateau", "x": 0.72, "y": 0.3, "radius": 0.07, "height": 0.42},
  {"op": "edge_falloff", "width": 0.06}
]
```

Operations: `generate`, `hill`, `crater`, `plateau`, `path`, `noise`, `ridges`,
`thermal_erosion`, `hydraulic_erosion`, `terrace`, `smooth`, `sharpen`, `normalize`,
`scale`, `offset`, `gamma`, `clip`, `invert`, `flip`, `rotate`, `edge_falloff`.

**Bryce's own Terrain Editor tools**, rewritten from the program's code (the filter weights,
rounding, pass order and border handling are Bryce's):

| Operation | Editor button |
| --- | --- |
| `bryce_erode` | Erode: 1500 raindrops a press, each cutting the channel it runs down |
| `bryce_smooth`, `bryce_sharpen` | Smoothing, Sharpening |
| `bryce_raise_lower` | Raise/Lower |
| `bryce_gaussian_edges` | Gaussian Edges |
| `bryce_height_noise`, `bryce_slope_noise` | Height Noise, Slope Noise |
| `bryce_equalize`, `bryce_subplateaus` | Equalize / Subplateaus |
| `bryce_spikes` | the Spikes half of Spikes / Blob Maker |
| `bryce_sawtooth` | the Sawtooth half of Sawtooth / Cross Ridge2 |
| `bryce_relief_noise` | the Relief Noise half of Mounds / Relief Noise |

Where you would drag a button, `strength` 1 is the finished effect. `low` and `high` are the
editor's filtering range. `seed` makes random patterns repeatable; Bryce's own differ from
run to run. Which half of a two-name button is which was read from its click code.
**Not rewritten:** Fractal, Eroded, Mounds, Dampen / Raise Edges, Posterize, Subcontours,
the brush tools (Square Edges, Round Edges, Basic Noise, painting with the mouse) and the
Filtering tab's curve. The operations above them cover similar ground with this project's
own methods.

The grid size is that of the terrain you start from. Bryce's own libraries include 128, 256
and 512 grids.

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
[examples/temple.json](examples/temple.json) (13 objects). The whole list is validated before
any input is sent. If a step fails, the result says where, and `start_at` resumes.

## How the files work

Worked out by static analysis of an installed Bryce 3D (built November 1997) with
`objdump`. No Bryce code or data is in this repository, the program was not modified, and
licensing data was not examined.

**Container ("CCmF Composite File": `.br3`, `.obp`, `.mat`, `.bsk`, `Data/*.dat`).** Taken from
`CCmFile` in `Axiom.dll`. Container integers are big-endian. `0x24C` and `0x250` give the
directory's size and first block. A block is `allocated, used, next` (u32) and a payload. A
directory entry is 12 bytes: flags, size, offset; `0x260`, `0x264` and `0x268` hold its
capacity, used count and growth step. In `.obp` and `.br3` files, entry 16 lists class names
and entry 17 describes that list; each class row names a data entry and a descriptor entry;
descriptors give record size (offset 0) and count (offset 12); the u32 at offset 4 of a
record is the entry holding that object's data. Container integers are big-endian, but the
contents of records are little-endian.

**Ids.** Every record has a 32-bit id that is unique only within its class. A group and its
member list share one, as do a sky preset and its sun, and preset libraries reuse old ids
across classes. Links are therefore resolved by the class expected at that position, and
object list entries by their tag.

**Scenes (`.br3`).** Each object is one record with its name at 8, a material link at 280 and
links to separate *track* records that hold its settings. Position, orientation (a
quaternion), scale and origin are separate tracks (links at 492-508), and an object is drawn
with its center at:

```
(Origin * Scale) rotated by Orientation, then + Position
```

File units are Bryce units divided by 10.24. A new record gets its own copies of every
track, a fresh id, a row in its class table (the table is created if needed) and, for scene
objects, an item in the root object list.

- **Camera:** each view has its own record; the Director's View (`director`) and Camera
  View (`perspective`) are both written. Cameras share the objects' coordinates. Bryce
  draws from the record's cache: an offset (356) turned by a matrix (380) plus a
  translation (452), angles at 644 as pitch (positive is down), heading and bank, and the
  field of view at 724. The field of view spans the picture's diagonal; against a real
  render the focal length is 1.037 times the plain pinhole value.
- **Sun:** the direction is stored relative to the camera as (right, up, forward), in a track
  and in a cached copy in the sun record.
- **Object cache:** objects keep the same matrix and translation cache. Objects from
  Bryce's preset libraries often have no setting records at all, only the cache.
- **Groups and booleans:** a group is an object plus a member list with the same id.
  Members are positioned relative to the group. Bits `0x08`, `0x10` and `0x20` of the word
  at 272 mean positive, negative and intersect.
- **Materials:** the 976-byte record has a block per channel: a texture link, a "textured"
  flag (`0x10000000`) 20 bytes in and the plain value 24 bytes in. Color blocks are 56
  bytes from 276, number blocks 40 bytes from 556.
- **Sky and sun:** each value is kept in a setting record and cached in the sky or sun
  record, which is what Bryce draws from, so both are written. 35 sky offsets (the four moon
  phase values at 680-704) and 3 sun offsets agree with Bryce-saved scenes. The Sky Lab's
  on/off switches are bits of the word at 268 in the sky record (stars and comets are two
  whole numbers at 868 and 872).
- **Sizes:** primitives span -1 to 1 before scaling. A mesh's stored points count double,
  and a terrain's heights run from -0.5 to 0.5 (a symmetric lattice's from -1 to 1). One
  file unit is 10.24 Bryce units.
- **Texture placement:** a procedural texture record keeps the wrapping mode at 268, an
  offset at 300, a rotation quaternion at 324 and four sets of three blue-green-red colors
  at 572, 668, 940 and 1212.
- **Document settings:** the 416-byte companion of the `brycedocset` record, **big-endian**:
  width and height twice, the picture frame at 16, render flags at 56 (`0x2000` normal
  antialiasing, `0x400` mask, `0x800` distance, `0x1000` altitude), the frame rate (float) at
  64, antialiasing at 80, optimisation at 84 and the render report switch at 88.
- **Pictures:** a picture texture (`pctx`) links to a stored picture at 504. Its scale is
  `(repeat - 1) / 17`, or `1 - repeat` when bit `0x2` of the word at 272 is set. The
  picture is `rle2`: four run-length coded planes (alpha, red, green minus red, blue minus
  red), with an 80-byte size record. See `src/bryce3d_mcp/picture.py`.
- **Textures:** in a material, each textured channel block is preceded by a four-byte type
  (`brtx` procedural, `pctx` picture), then the texture's id; bit `0x40` of the word at 268
  is set. A procedural texture record keeps three scale numbers (doubles at 276).
- **Terrain:** a scene keeps heights twice: in the terrain record, and as big-endian u16 in
  a second record (`HF_eHFMem`, from offset 208). Both are written.

**Keyframes.** Every setting record is a 148-byte header, whose third u32 is the key count,
then keys of equal size: the time in seconds (double), a u32 that is 2, and the value at
+44 (+72 in material records). A one-key record is an ordinary setting. An object also keeps the pose at the time
marker in its own record, which is what Bryce draws. In the document settings (big-endian
floats, seconds) the duration is at 60, frames per second at 64, the time marker at 68 and
the working range at 72 and 76. See `src/bryce3d_mcp/keyframes.py`. The independent
[bryce3d-re](https://github.com/bhuaysan/bryce3d-re) notes on this version of Bryce agree
on the header, the key sizes and the order of the material channels.

**Time curves.** A track's curve follows its keys, and the u32 at 16 in the track header
is its length: a 44-byte header (1, 1, point count) and 28 bytes per point, of which the
first 12 are used: time and progress as fractions (floats) and a flag whose bit `0x2`
curves the stretch that starts there. See `src/bryce3d_mcp/curve.py`.

**Paths (`C3dPath`).** At 640: 1, 2, the point count; at 652 the bounding box of the drawn
curve; from 700, 100 bytes a point: position (doubles), then tension, continuity, bias and
twist (floats). Points are saved already resized and turned. See
`src/bryce3d_mcp/motion.py`. A follower on Bryce's own link has a track of 48-byte keys
whose value is a float from 0 to the number of points less one, a share of the path's
length. A follower is a child of the path in the object lists; see Links below.

**Links (`src/bryce3d_mcp/links.py`).** A joined object leaves the root list for a list
(`C3dObjList`) with its parent's id; the parent's own entry then holds that id in its last
word, as a group's does, and the child's flag word at 272 gains `0x4`. A child's cached
matrix and centre are measured inside its parent. Tracking is one record
(`C3dObjTrackList`, id 1): a 12-byte header and 24 bytes a link (follower tag and id,
target tag and id). It changes only the follower's cached matrix, and sets `0x1000` in the
word at 268 of ordinary objects (the same bit Bryce 3D sets for Show Origin Handle). A path rider is a child of the path with `0x800` set in
that word, a track at 488 (`Obj_ePathT`) and no position track.

**Bryce's spline.** Each stretch is a cubic Bezier. Its handles are those of a
tension-continuity-bias (Kochanek-Bartels) spline with a factor of **0.19 between position
keys** and **0.25 along path objects** instead of the textbook 0.5. At the ends of an open
curve the end handle is `end + (tension + factor) * (lean - end)`, where `lean` is the
handle at the other end of the stretch (moved by continuity), and two points get both
handles halfway. The handles ignore the time between keys. See `src/bryce3d_mcp/spline.py`.

**Mac scenes.** 36 of the 54 scenes on the Bryce CD were saved on a Mac, with their
records in the other byte order. This server says so and does not open their objects.

**Meshes (`C3dTriMeshType2`).** After the 640-byte object header: `2, points, normals,
triangles, 0`; at 660 a bounding box padded by 1% per side; from 860 the points and then
the normals as doubles; then 76 bytes per triangle (three point numbers, three normal
numbers, 12 unused bytes, the face normal, and `2, 2, 2, 1`). Face normals are
`(b - a) x (c - a)` and point inward; a point's normal is the plain average of the face
normals around it. The layout is described in `src/bryce3d_mcp/trimesh.py`.

**Opening a file.** When Bryce is launched while already running, the new copy finds the
window of class `CWinAppl`, sends `WM_COPYDATA` holding the quoted file path, and exits.
`br3_open_in_bryce` sends that same message.

**Running a menu command.** Bryce notes which submenu is highlighted from `WM_MENUSELECT`,
and runs item number *n* of it on `WM_COMMAND` with a zero `lParam`
(`CWinApplWndProc` in `Axiom.dll`, handlers at `0x4f66e0` and `0x4f6630` in the program).
So the server sends `WM_MENUSELECT` with the submenu handle and posts `WM_COMMAND`, to the
window that owns the menu. Menu commands are four-letter codes dispatched inside the
program. File dialogs are the standard Windows ones and are filled with `WM_SETTEXT`.

**Terrain (`C3dHeightField`).** Name at 8; u32 at 272 is 8 when heights use the top 11 bits;
grid size N (u16 little-endian) at 736; `_elr` at 744 and the length at 748 when compressed;
heights from 900: N x N little-endian u16, or big-endian (run, height) pairs followed by four
zero bytes. All 32 terrains in the bundled `Mountains.obp` and `Tutorial.obp` decode to
recognizable shapes and re-encode **byte for byte**. To repeat that on your copy, set
`BRYCE3D_INSTALL` to the Bryce folder and run `pytest`.

**Menus (`Data/menus.dat`).** 40-byte records: label (0-32), shortcut character (33), Shift
(34), modifier bits (35: `0x10` has shortcut, `0x20` Ctrl, `0x40` Alt), command code
(36-39). Save As, Merge, Import Object, Export Image and Render to Disk have no shortcut.
The executable has no menu resources; it builds its Windows menu
from this table as it runs (50 items, which matches what a live connection counted).

**Memory.** The executable has no relocations, so it loads at `0x400000`. A pointer to the
open document is at `0x635018`; bit 0 of the word at offset `0x4d8` in it means unsaved
changes. Only the bridge reads it.

## Interface notes

Coordinates are in `src/bryce3d_mcp/layout.py`, measured on a 1920x1080 display. Done by
hand on a running copy: naming a control by hovering (bottom-left text), creating a cube,
exact values in Object Attributes, applying a Simple&Fast preset, rendering with the large
sphere, opening the object library, Ctrl+D, Ctrl+A, Ctrl+Z, Delete, and selecting in the
viewport with a held click. Ctrl+S on an unnamed scene opens a standard Windows Save As box.
Sky Lab, view, zoom and next-object shortcuts are not in the menu table and come from a
[Bryce 7 list](https://tutorialtactic.com/blog/bryce-7-shortcuts/).

## Safety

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

## First run checklist

Nothing here uses your mouse or keyboard. Keep a saved copy of any scene you care about.

1. Run `setup.bat` again after updating.
2. Save your work in Bryce, then run `.venv\Scripts\python -m bryce3d_mcp --check-bridge`
   and look at the two files it writes.
3. Double-click `render-gallery.bat` (your template needs a stone).
4. If anything fails, send `workspace\gallery\render_log.json`, the pictures beside it and
   `bridge-report.json`.

## Limitations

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

## Development

```bash
pip install -e ".[dev]"
pytest
```

Tests need no Windows or Bryce: they build small synthetic scene files and simulate the
screen. The bridge harness tests run on Linux with `clang` when `BRYCE3D_INSTALL` is set.
A few extra tests use your own copy if you set `BRYCE3D_INSTALL` (the Bryce folder),
`BRYCE3D_SAMPLE_SCENE` (a `.br3` saved by Bryce) or `BRYCE3D_CD_SCENES` (a folder holding
the scenes from the Bryce CD, against which the movement between keys is checked).
