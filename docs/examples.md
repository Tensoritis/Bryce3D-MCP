# Example galleries

![Example scenes](../examples/gallery.png)

[examples/gallery.py](../examples/gallery.py) holds five scenes written only with the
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

## y2k_gallery - twenty-five scenes

[examples/y2k_gallery.py](../examples/y2k_gallery.py) is a second gallery, of short scenes in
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

## nostalgia_gallery - ten landscape scenes

[examples/nostalgia_gallery.py](../examples/nostalgia_gallery.py) is a third gallery, of wide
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
