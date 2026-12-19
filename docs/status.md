# Status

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
| Linking, tracking, native path link | New in 0.16.0. Read from Mac-saved CD scenes (see [Linking and tracking](animation.md#linking-and-tracking)). **Not opened in Bryce** |
| Frame-by-frame animation | Frames and previews tested here. Rendering a series is tested against a stand-in only |
| Saving and loading | Save-box detection works on real pictures. The Save As and load steps are **not tried live** |
| The bridge | **Loaded on Windows.** Opening scenes, starting renders from the menu, noticing when each finished and capturing the picture worked for all five gallery scenes |
| Labs (`open_lab`, then click and drag) | Depends on the two rows above. **Not tried live**; the Sky Lab key is unverified |
| Terrain library (`.obp`) reading and encoding | All 32 bundled terrains re-encode byte for byte. Importing an edited one is untried |
| Real mouse and keyboard tools | Button positions measured on a running copy. The input code is untried |

## How good is the preview?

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
