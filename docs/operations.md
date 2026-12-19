# Scene operations

Every `br3_edit` batch is a list of operations like these. `br3_operations` returns the same list from the server.

| Operation | What it does |
| --- | --- |
| `add` | New plane, cube, sphere, torus, cylinder, pyramid, cone, disk, 2D face (`2d_face`), terrain, lattice, mesh or one of four lights. Also every other Create palette button: `ellipsoid`, `squashed_sphere`, `tuboid`, `stretched_cylinder`, `squashed_cylinder`, `stretched_cube`, `brickoid`, `stretched_pyramid`, `squashed_pyramid`, `stretched_cone`, `squashed_cone`, `water_plane`, `cloud_plane`, `ground_plane`, `stone`, `symmetrical_lattice` (see [Create palette variants](operations.md#create-palette-variants)) |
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
| `join`, `unjoin` | **Bryce's object linking**: a parent carries what is joined to it (see [Linking and tracking](animation.md#linking-and-tracking)) |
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
| `keyframes` | **Animate on Bryce's own timeline**: objects, the camera, sun, sky, materials, lamps (color, intensity, edge softness), the placement of procedural textures (scale, offset, rotation), a torus's radius and a terrain's clipping, with a `curve` that shapes the timing (see [Animation](animation.md)) |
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

## One-time setup: the template file

New objects are copied from a scene saved by **your own** Bryce, so none of Bryce's data is
shipped here. In Bryce, create one of each object you want from the Create palette, then
save the scene as `templates.br3` in the output folder (or point `BRYCE3D_TEMPLATES` at it).
`br3_status` reports which kinds it can supply. **The `mesh` operation needs one mesh in
it, so include a stone.**

## Create palette variants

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
