# Animation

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
