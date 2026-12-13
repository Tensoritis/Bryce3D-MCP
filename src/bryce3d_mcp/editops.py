"""The Edit palette's arranging tools, done on a scene file: Align, Randomize,
Multi-Replicate, Land, Snap to Grid and Convert.

They only move, turn, resize and copy objects through the scene's own editing
methods, so everything those keep right (joins, tracking, animation refusals) holds
here too. Sizes are measured from each object's real shape, as the preview draws it.
"""

from __future__ import annotations

import random
import struct

from .br3 import (KINDS, Br3, _matmul, _number, _triple, euler_from_quaternion,
                  quaternion_from_euler, quaternion_from_matrix, rotation_matrix)
from .errors import BryceError

AXES = {"x": 0, "y": 1, "z": 2}
# Bryce's button names for each end, as well as min / max.
_ENDS = {"min": "min", "max": "max", "center": "center", "centre": "center",
         "left": "min", "right": "max", "bottom": "min", "top": "max",
         "front": "min", "back": "max"}
MAX_COPIES = 500
DEFAULT_GRID = 10.24          # half a default cube


def bounds(scene: Br3, name: str) -> tuple[list[float], list[float]]:
    """The smallest upright box around an object, in Bryce units: (low, high)."""
    from . import preview            # numpy is loaded only when needed
    kind, ref = scene.find(name)
    parts = [points for points, _, _, cuts in preview.object_parts(scene, kind, ref)
             if not cuts and len(points)]
    if parts:
        low = [min(float(p[:, a].min()) for p in parts) for a in range(3)]
        high = [max(float(p[:, a].max()) for p in parts) for a in range(3)]
        return low, high
    info = scene.describe(kind, ref)            # lights, paths: a point or a box
    centre = info["position"]
    half = [v / 2 for v in info.get("size", [0, 0, 0])] if kind == "path" else [0.0] * 3
    return [c - h for c, h in zip(centre, half)], [c + h for c, h in zip(centre, half)]


def _names(fields: dict, least: int = 1) -> list[str]:
    names = fields.get("names")
    if names is None and fields.get("name") is not None:
        names = [fields["name"]]
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise BryceError("names must be a list of object names")
    if len(names) < least or len(set(names)) != len(names):
        raise BryceError(f"give at least {least} different object name(s)")
    return names


def _shift(scene: Br3, name: str, delta, library) -> dict:
    kind, ref = scene.find(name)
    old = scene.describe(kind, ref)["position"]
    return scene.set_object(name, position=[o + d for o, d in zip(old, delta)],
                            library=library)


def _end_value(low, high, end: str) -> float:
    return low if end == "min" else high if end == "max" else (low + high) / 2


def align(scene: Br3, fields: dict, library=None) -> dict:
    """Line objects up along one axis, by their low ends, centres or high ends.

    Like Bryce's Align buttons, the line is the matching edge of the whole selection
    (the leftmost left edge, the middle of the selection, ...), unless `to` gives an
    object name or a number in Bryce units. distribute spreads them evenly instead."""
    names = _names(fields, 2 if fields.get("distribute") else 1)
    axis = AXES.get(str(fields.get("axis", "")).lower())
    if axis is None:
        raise BryceError("axis must be x, y or z")
    end = _ENDS.get(str(fields.get("end", "center")).lower())
    if end is None:
        raise BryceError(f"end must be one of {', '.join(_ENDS)}")
    boxes = {n: bounds(scene, n) for n in names}
    if fields.get("distribute"):
        if fields.get("to") is not None:
            raise BryceError("distribute spreads objects between the outer two; drop to")
        order = sorted(names, key=lambda n: _end_value(boxes[n][0][axis],
                                                       boxes[n][1][axis], end))
        first = _end_value(boxes[order[0]][0][axis], boxes[order[0]][1][axis], end)
        last = _end_value(boxes[order[-1]][0][axis], boxes[order[-1]][1][axis], end)
        step = (last - first) / (len(order) - 1)
        targets = {n: first + i * step for i, n in enumerate(order)}
    else:
        to = fields.get("to")
        if isinstance(to, str):
            low, high = bounds(scene, to)
            line = _end_value(low[axis], high[axis], end)
        elif to is not None:
            line = _number(to, "to")
        else:
            low = min(b[0][axis] for b in boxes.values())
            high = max(b[1][axis] for b in boxes.values())
            line = _end_value(low, high, end)
        targets = dict.fromkeys(names, line)
    moved = {}
    for n in names:
        here = _end_value(boxes[n][0][axis], boxes[n][1][axis], end)
        delta = [0.0, 0.0, 0.0]
        delta[axis] = targets[n] - here
        moved[n] = _shift(scene, n, delta, library)["position"]
    return {"aligned": moved, "axis": "xyz"[axis], "end": end}


def _amounts(value, label: str):
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return [_number(value, label)] * 3
    return list(_triple(value, label))


def randomize(scene: Br3, fields: dict, library=None) -> dict:
    """Bryce's Randomize: scatter, turn and resize objects by random amounts.

    position is the furthest an object moves on each axis (one number, or [x, y, z];
    mode 2d keeps them at their height, like Bryce's 2D Disperse). rotation is the
    most degrees added on each axis. size is how far the size may change, as a
    share: 0.3 lets it range from 70% to 130%. seed repeats a result."""
    names = _names(fields)
    shift = _amounts(fields.get("position"), "position")
    turn = _amounts(fields.get("rotation"), "rotation")
    size = fields.get("size")
    if shift is None and turn is None and size is None:
        raise BryceError("give position, rotation and/or size")
    mode = str(fields.get("mode", "3d")).lower()
    if mode not in ("2d", "3d"):
        raise BryceError("mode must be 2d or 3d")
    if shift is not None and mode == "2d":
        shift[1] = 0.0
    if size is not None:
        size = _number(size, "size")
        if not 0 <= size < 1:
            raise BryceError("size must be from 0 to under 1 (a share of the size)")
    uniform = fields.get("uniform", True)
    chance = random.Random(fields.get("seed"))
    report = {}
    for n in names:
        kind, ref = scene.find(n)
        info = scene.describe(kind, ref)
        change: dict = {}
        if shift is not None:
            change["position"] = [p + chance.uniform(-s, s)
                                  for p, s in zip(info["position"], shift)]
        if turn is not None:
            if mode == "2d":
                turn_now = [0.0, chance.uniform(-turn[1], turn[1]), 0.0]
            else:
                turn_now = [chance.uniform(-t, t) for t in turn]
            change["rotation"] = _turned(info["rotation"], turn_now)
        if size is not None:
            factors = ([chance.uniform(1 - size, 1 + size)] * 3 if uniform
                       else [chance.uniform(1 - size, 1 + size) for _ in range(3)])
            change["scale"] = [s * f for s, f in zip(info["scale"], factors)]
        report[n] = _pick(scene.set_object(n, library=library, **change))
    return {"randomized": report}


def _turned(rotation, extra) -> list[float]:
    """An object's rotation (degrees) turned further about the scene's own axes."""
    matrix = _matmul(rotation_matrix(quaternion_from_euler(rotation)),
                     rotation_matrix(quaternion_from_euler(extra)))
    return [round(v, 6) for v in euler_from_quaternion(quaternion_from_matrix(matrix))]


def _pick(info: dict) -> dict:
    return {k: info[k] for k in ("position", "rotation", "scale", "size") if k in info}


def replicate(scene: Br3, fields: dict, library=None) -> dict:
    """Bryce's Multi-Replicate: count copies, each one step on from the last.

    offset (Bryce units), rotation (degrees about the scene's axes) and scale
    (a multiplier, one number or [x, y, z]) are applied once more for every copy.
    scale_offset true grows the step with the copies, as Bryce's "Scale
    Translation" box does. Copies are named like Bryce's, "Cube 2", "Cube 3"...
    unless name_prefix is given."""
    name = fields["name"]
    count = fields.get("count")
    if not isinstance(count, int) or isinstance(count, bool) or not 1 <= count <= MAX_COPIES:
        raise BryceError(f"count must be a whole number from 1 to {MAX_COPIES}")
    offset = list(_triple(fields.get("offset", [0, 0, 0]), "offset"))
    turn = list(_triple(fields.get("rotation", [0, 0, 0]), "rotation"))
    step = fields.get("scale", 1.0)
    step = [_number(step, "scale")] * 3 if isinstance(step, (int, float)) \
        else list(_triple(step, "scale"))
    if min(step) <= 0:
        raise BryceError("scale must be positive")
    grow = bool(fields.get("scale_offset", False))
    prefix = fields.get("name_prefix")
    kind, ref = scene.find(name)
    start = scene.describe(kind, ref)
    position, rotation, scale = start["position"], start["rotation"], start["scale"]
    made = []
    travel = [0.0, 0.0, 0.0]
    factor = [1.0, 1.0, 1.0]
    for number in range(1, count + 1):
        gap = [o * f for o, f in zip(offset, factor)] if grow else offset
        travel = [t + g for t, g in zip(travel, gap)]
        factor = [f * s for f, s in zip(factor, step)]
        rotation = _turned(rotation, turn) if any(turn) else rotation
        new_name = None if prefix is None else f"{prefix} {number}"[:31]
        info = scene.duplicate(name, new_name, library,
                               position=[p + t for p, t in zip(position, travel)],
                               rotation=rotation,
                               scale=[s * f for s, f in zip(scale, factor)])
        made.append(info["name"])
    return {"copies": made}


def land(scene: Br3, fields: dict, library=None) -> dict:
    """Bryce's Land: drop objects straight down until they rest on the ground (y 0)
    or the highest object beneath them. on names the object to land on; gap leaves
    space below. Objects can land only downward unless on is given."""
    names = _names(fields)
    gap = _number(fields.get("gap", 0), "gap")
    on = fields.get("on")
    landed = {}
    for n in names:
        low, high = bounds(scene, n)
        if on is not None:
            surface = bounds(scene, on)[1][1]
        else:
            surface = 0.0
            for _, other in scene._objects():
                other_name = scene._name(other)
                if other_name in names or other_name == n or other[0] == "C3dBaseCamera":
                    continue
                o_low, o_high = bounds(scene, other_name)
                overlaps = all(o_low[a] < high[a] and low[a] < o_high[a] for a in (0, 2))
                if overlaps and surface < o_high[1] <= low[1] + 1e-6:
                    surface = o_high[1]
        landed[n] = _shift(scene, n, [0.0, surface + gap - low[1], 0.0],
                           library)["position"]
    return {"landed": landed}


def snap(scene: Br3, fields: dict, library=None) -> dict:
    """Snap to Grid: move objects so their centres (or their bases, with base true)
    sit on a grid of `grid` Bryce units (10.24 unless given; one number or [x,y,z])."""
    names = _names(fields)
    grid = fields.get("grid", DEFAULT_GRID)
    grid = [_number(grid, "grid")] * 3 if isinstance(grid, (int, float)) \
        else list(_triple(grid, "grid"))
    if min(grid) <= 0:
        raise BryceError("grid must be positive")
    base = bool(fields.get("base", False))
    snapped = {}
    for n in names:
        kind, ref = scene.find(n)
        position = scene.describe(kind, ref)["position"]
        anchor = list(position)
        if base:
            anchor[1] = bounds(scene, n)[0][1]
        delta = [round(a / g) * g - a for a, g in zip(anchor, grid)]
        snapped[n] = _shift(scene, n, delta, library)["position"]
    return {"snapped": snapped}


_CONVERTIBLE = ("cube", "sphere", "torus", "cylinder", "pyramid", "cone", "disk",
                "plane", "mesh", "lattice", "terrain", "2d_face")


def convert(scene: Br3, fields: dict, library=None) -> dict:
    """Convert an object to another kind (Bryce's Convert buttons): the new shape
    takes its place, name, size, turn, boolean role and material, textures included."""
    name, kind = fields["name"], fields["kind"]
    if kind not in _CONVERTIBLE or kind not in KINDS:
        raise BryceError(f"kind must be one of {', '.join(_CONVERTIBLE)}")
    old_kind, old = scene.find(name)
    if old_kind not in _CONVERTIBLE:
        raise BryceError(f"{name!r} is a {old_kind}; only solids can be converted")
    if old_kind == kind:
        return scene.describe(old_kind, old)
    if scene.animated_channels(old) or scene.parent_of(old) is not None \
            or scene.children_of(old):
        raise BryceError(f"{name!r} is animated or joined; still and free objects "
                         "can be converted")
    info = scene.describe(old_kind, old)
    role = scene.boolean_of(old)
    material = struct.unpack_from("<I", scene._payload(old), 280)[0]
    temporary = scene._unique_name(name)
    scene.add_object(kind, name=temporary, library=library, position=info["position"],
                     size=info["size"], rotation=info["rotation"])
    _, new = scene.find(temporary)
    own = scene._linked(new, "C3dBaseMaterial")
    scene._write(new, 280, struct.pack("<I", material))
    scene._reindex()
    if own is not None:
        scene._discard(set(scene._closure(own)))
    scene.delete(name)
    scene._rename(scene.find(temporary)[1], name)
    _, new = scene.find(name)
    if role != "neutral":
        scene.set_boolean(new, role)
    return {"converted": name, "from": old_kind, **scene.describe(kind, new)}


def run(scene: Br3, op: str, fields: dict, library=None) -> dict:
    return {"align": align, "randomize": randomize, "replicate": replicate,
            "land": land, "snap": snap, "convert": convert}[op](scene, fields, library)

