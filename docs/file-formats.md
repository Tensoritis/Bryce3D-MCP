# How the files work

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


# Interface notes

Coordinates are in `src/bryce3d_mcp/layout.py`, measured on a 1920x1080 display. Done by
hand on a running copy: naming a control by hovering (bottom-left text), creating a cube,
exact values in Object Attributes, applying a Simple&Fast preset, rendering with the large
sphere, opening the object library, Ctrl+D, Ctrl+A, Ctrl+Z, Delete, and selecting in the
viewport with a held click. Ctrl+S on an unnamed scene opens a standard Windows Save As box.
Sky Lab, view, zoom and next-object shortcuts are not in the menu table and come from a
[Bryce 7 list](https://tutorialtactic.com/blog/bryce-7-shortcuts/).
