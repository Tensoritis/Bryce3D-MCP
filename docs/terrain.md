# Terrain operations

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
