"""The Deep Texture Editor's settings inside a procedural texture (C3dTexture) record.

Found by changing one control at a time in Bryce's Deep Texture Editor, saving, and
comparing the texture records. A record holds a header for the combination and three
component blocks of 272 bytes, starting at 584, 856 and 1128:

header  504 number of components (1 to 3); 512 blend of components 1 and 2; 516 blend
        of that with component 3; 520 to 547 the combination's phase; 548 its filter;
        564 its colour mode; 568 0x40 for HLS colours; 572 its three colours.
block   +0 outputs (alpha 1, color 2, bump 4); +8 noise; +12 direction XY; +16
        direction YZ; +20 three frequencies; +32 phase; +36 phase amplitude; +40
        phase XY; +44 phase YZ; +48 three phase frequencies; +60 filter; +64 filter c;
        +68 filter a (float); +72 filter b (float); +76 colour mode; +80 0x40 for HLS;
        +84 three colours.

A noise or phase word packs the type and dimension in its low byte (type * 4 + 0 for
1D, 1 for 2D, 2 for 3D) and the mode and octaves in the next (mode * 10 + octaves).
Everything else in the record (the noise and phase matrices, the copies of the
dimensions, the output table near the end and a preview cache) is worked out again by
Bryce when it opens the file: a record with all of it zeroed came back identical.
"""

from __future__ import annotations

import struct

from .errors import BryceError

NOISE_TYPES = (
    "Nothing", "Sine", "Square", "Triangle", "RND Discrete", "RND Linear",
    "RND Continuous", "RND Saw", "Vortex Noise", "Fractal", "Turbulence", "Spots",
    "Fract Stone", "Triangles Discrete", "Square Lines", "Sparse RND Paths", "RND Lines",
    "Waves", "Liquid", "Linear Sine", "Stucco Noise", "Stone Cliff", "Multifractal",
    "Leopard", "Techno", "Distance Origin", "Time Random")
NOISE_MODES = (
    "Standard", "Irregular", "More Irregular", "Maximum", "MultiFractal",
    "With Rotation", "Minimum", "Multiply", "Difference", "Minimum90", "Maximum90",
    "Auto-phased", "Displaced Max")
FILTERS = (
    "None", "Quantize", "SawWave", "Sin", "Abs", "Power", "Gaussian", "Clip",
    "Altitude-Slope", "Slope", "Altitude", "Orientation", "Smooth Clip", "Snow Puddles")
FILTER_FORMULAS = (
    "", "Quantize (Xa+b, c)", "SawWave(Xa+b)", "Sin(aX)+b", "Abs(aX+b)", "(X pwr a)+b",
    "Gaussian(a(X+b))", "Clip aX+b", "Xb+a(Altitude-Slope)", "X(a*Slope+b)",
    "X(a*Altitude+b)", "X(a*Orientation+b)", "Smooth Clip aX+b", "Snow Puddles")
COLOR_MODES = (
    "None", "Red or Hue", "Green or Light", "Blue or Saturation", "Spline Interpol",
    "Linear Interpol2", "Linear Interpol3", "Randomized", "EarthMap", "Banded",
    "Perturbed", "Interferences", "Interpol+Interferences", "Altitude",
    "Spline with Snow", "Slope", "Orient")
BLENDS = (
    "Parallel", "Combine", "Average", "Multiply", "Maximum", "Minimum", "Add", "Sub",
    "Blend v1", "Blend v2", "Blend Slope", "Blend Altitude", "Blend Orientation",
    "Fast Slope", "Blend Random", "Blend Min", "Blend Max", "Proc Blend", "Difference")
DIMENSIONS = ("1D", "2D", "3D")
OUTPUTS = (("alpha", 1), ("color", 2), ("bump", 4))

_COUNT, _BLENDS = 504, (512, 516)
_COMBINATION = {"phase": 520, "filter": 548, "color_mode": 564, "hls": 568, "colors": 572}
_BLOCKS = (584, 856, 1128)
_PART = {"outputs": 0, "noise": 8, "phase": 32, "filter": 60, "color_mode": 76,
         "hls": 80, "colors": 84}
_HLS = 0x40
_LAST = 1212 + 12                      # the end of the last colour set

COMPONENT_KEYS = ("outputs", "noise", "phase", "filter", "color_mode", "hls", "colors")
COMBINATION_KEYS = ("phase", "filter", "color_mode", "hls", "colors")
NOISE_KEYS = ("type", "mode", "octaves", "dimension", "direction", "frequency")
PHASE_KEYS = NOISE_KEYS + ("amplitude",)
FILTER_KEYS = ("type", "a", "b", "c")


def _pick(value, names: tuple, label: str) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < len(names):
        return value
    if isinstance(value, str):
        wanted = value.strip().lower().replace("_", " ")
        for index, name in enumerate(names):
            if name.lower() == wanted:
                return index
    raise BryceError(f"{label} must be one of: {', '.join(names)}")


def _whole(value, label: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or value != int(value) or not low <= value <= high:
        raise BryceError(f"{label} must be a whole number from {low} to {high}")
    return int(value)


def _real(value, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or abs(value) > 1e6:
        raise BryceError(f"{label} must be a number")
    return float(value)


def _fields(given, keys: tuple, label: str) -> dict:
    if not isinstance(given, dict):
        raise BryceError(f"{label} is an object with some of: {', '.join(keys)}")
    unknown = sorted(set(given) - set(keys))
    if unknown:
        raise BryceError(f"{label} does not take {', '.join(unknown)}; it takes "
                         f"{', '.join(keys)}")
    return given


def _signal(payload: bytes, at: int, phase: bool) -> dict:
    low, high = payload[at], payload[at + 1]
    extra = 4 if phase else 0
    out = {
        "type": NOISE_TYPES[low >> 2] if low >> 2 < len(NOISE_TYPES) else low >> 2,
        "dimension": DIMENSIONS[low & 3] if low & 3 < 3 else low & 3,
        "mode": NOISE_MODES[high // 10] if high // 10 < len(NOISE_MODES) else high // 10,
        "octaves": high % 10,
        "direction": list(struct.unpack_from("<2i", payload, at + 4 + extra)),
        "frequency": list(struct.unpack_from("<3i", payload, at + 12 + extra)),
    }
    if phase:
        out["amplitude"] = struct.unpack_from("<i", payload, at + 4)[0]
    return out


def _put_signal(payload: bytearray, at: int, given, phase: bool, label: str) -> None:
    given = _fields(given, PHASE_KEYS if phase else NOISE_KEYS, label)
    low, high = payload[at], payload[at + 1]
    kind, dimension = low >> 2, low & 3
    mode, octaves = high // 10, high % 10
    if "type" in given:
        kind = _pick(given["type"], NOISE_TYPES, f"{label} type")
    if "dimension" in given:
        value = given["dimension"]
        if isinstance(value, int) and not isinstance(value, bool) and value in (1, 2, 3):
            value = f"{value}D"
        dimension = _pick(value.upper() if isinstance(value, str) else value,
                          DIMENSIONS, f"{label} dimension")
    if "mode" in given:
        mode = _pick(given["mode"], NOISE_MODES, f"{label} mode")
    if "octaves" in given:
        octaves = _whole(given["octaves"], f"{label} octaves", 0, 9)
    payload[at] = kind * 4 + dimension
    payload[at + 1] = mode * 10 + octaves
    extra = 4 if phase else 0
    if phase and "amplitude" in given:
        struct.pack_into("<i", payload, at + 4,
                         _whole(given["amplitude"], f"{label} amplitude", -100000, 100000))
    if "direction" in given:
        value = given["direction"]
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            raise BryceError(f"{label} direction is [XY, YZ] in degrees")
        struct.pack_into("<2i", payload, at + 4 + extra,
                         *(_whole(v, f"{label} direction", -360, 360) for v in value))
    if "frequency" in given:
        value = given["frequency"]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            value = [value] * 3
        if not isinstance(value, (list, tuple)) or len(value) != 3:
            raise BryceError(f"{label} frequency is one number or [x, y, z]")
        struct.pack_into("<3i", payload, at + 12 + extra,
                         *(_whole(v, f"{label} frequency", 0, 100000) for v in value))


def _filter(payload: bytes, at: int) -> dict:
    kind, c = struct.unpack_from("<2i", payload, at)
    a, b = struct.unpack_from("<2f", payload, at + 8)
    return {"type": FILTERS[kind] if 0 <= kind < len(FILTERS) else kind,
            "a": round(a, 4), "b": round(b, 4), "c": c}


def _put_filter(payload: bytearray, at: int, given, label: str) -> None:
    given = _fields(given, FILTER_KEYS, label)
    if "type" in given:
        struct.pack_into("<i", payload, at, _pick(given["type"], FILTERS, f"{label} type"))
    if "c" in given:
        struct.pack_into("<i", payload, at + 4, _whole(given["c"], f"{label} c", -100000, 100000))
    for key, where in (("a", 8), ("b", 12)):
        if key in given:
            struct.pack_into("<f", payload, at + where, _real(given[key], f"{label} {key}"))


def _colors(payload: bytes, at: int) -> list[str]:
    return ["#" + payload[at + 4 * i:at + 4 * i + 3][::-1].hex() for i in range(3)]


def _put_colors(payload: bytearray, at: int, given, colour, label: str) -> None:
    if not isinstance(given, (list, tuple)) or len(given) != 3:
        raise BryceError(f"{label} colors is a list of three colors (null keeps one)")
    for i, value in enumerate(given):
        if value is not None:
            red, green, blue = (round(c * 255) for c in colour(value, f"{label} color"))
            payload[at + 4 * i:at + 4 * i + 4] = bytes((blue, green, red, 0))


def _put_common(payload: bytearray, where: dict, given: dict, colour, label: str) -> None:
    if "phase" in given:
        _put_signal(payload, where["phase"], given["phase"], True, f"{label} phase")
    if "filter" in given:
        _put_filter(payload, where["filter"], given["filter"], f"{label} filter")
    if "color_mode" in given:
        struct.pack_into("<i", payload, where["color_mode"],
                         _pick(given["color_mode"], COLOR_MODES, f"{label} color_mode"))
    if "hls" in given:
        if not isinstance(given["hls"], bool):
            raise BryceError(f"{label} hls is true (hue, lightness, saturation) or false (RGB)")
        struct.pack_into("<i", payload, where["hls"], _HLS if given["hls"] else 0)
    if "colors" in given:
        _put_colors(payload, where["colors"], given["colors"], colour, label)


def describe(payload: bytes) -> dict | None:
    """The Deep Texture Editor settings of a procedural texture record."""
    if len(payload) < _LAST:
        return None
    count = struct.unpack_from("<i", payload, _COUNT)[0]
    if not 1 <= count <= 3:
        return None
    blends = [struct.unpack_from("<i", payload, at)[0] for at in _BLENDS]
    out = {"components": count,
           "blend": [BLENDS[b] if 0 <= b < len(BLENDS) else b for b in blends[:count - 1]]}
    layers = []
    for base in _BLOCKS[:count]:
        mask = struct.unpack_from("<i", payload, base)[0]
        layers.append({
            "outputs": [name for name, bit in OUTPUTS if mask & bit],
            "noise": _signal(payload, base + _PART["noise"], False),
            "phase": _signal(payload, base + _PART["phase"], True),
            "filter": _filter(payload, base + _PART["filter"]),
            "color_mode": _mode_name(payload, base + _PART["color_mode"]),
            "hls": bool(payload[base + _PART["hls"]] & _HLS),
            "colors": _colors(payload, base + _PART["colors"]),
        })
    out["component"] = layers
    out["combination"] = {
        "phase": _signal(payload, _COMBINATION["phase"], True),
        "filter": _filter(payload, _COMBINATION["filter"]),
        "color_mode": _mode_name(payload, _COMBINATION["color_mode"]),
        "hls": bool(payload[_COMBINATION["hls"]] & _HLS),
        "colors": _colors(payload, _COMBINATION["colors"]),
    }
    return out


def _mode_name(payload: bytes, at: int):
    value = struct.unpack_from("<i", payload, at)[0]
    return COLOR_MODES[value] if 0 <= value < len(COLOR_MODES) else value


def apply(payload: bytes, colour, *, components=None, blend=None, component=None,
          combination=None) -> bytes:
    """A copy of a texture record with Deep Texture Editor settings changed.
    component is a list (one entry per component, null keeps one) or a dict keyed by
    component number."""
    data = bytearray(payload)
    if len(data) < _LAST:
        raise BryceError("this texture record is too short to be a Deep Texture Editor texture")
    if components is not None:
        struct.pack_into("<i", data, _COUNT, _whole(components, "components", 1, 3))
    if blend is not None:
        values = [blend] if isinstance(blend, (str, int)) and not isinstance(blend, bool) \
            else blend
        if not isinstance(values, (list, tuple)) or not 1 <= len(values) <= 2:
            raise BryceError("blend is a blend mode, or [first, second]: how component 2 "
                             "joins component 1, then how component 3 joins those")
        for at, value in zip(_BLENDS, values):
            if value is not None:
                struct.pack_into("<i", data, at, _pick(value, BLENDS, "blend"))
    if component is not None:
        if isinstance(component, dict):
            items = []
            for key, value in component.items():
                if str(key) not in ("1", "2", "3"):
                    raise BryceError("component is keyed by 1, 2 or 3")
                items.append((int(key), value))
        elif isinstance(component, (list, tuple)) and len(component) <= 3:
            items = [(i + 1, v) for i, v in enumerate(component)]
        else:
            raise BryceError("component is a list of up to three objects, or "
                             '{"2": {...}} for one of them')
        for number, given in items:
            if given is None:
                continue
            label = f"component {number}"
            given = _fields(given, COMPONENT_KEYS, label)
            base = _BLOCKS[number - 1]
            where = {key: base + offset for key, offset in _PART.items()}
            if "outputs" in given:
                names = given["outputs"]
                if isinstance(names, str):
                    names = [names]
                known = dict(OUTPUTS)
                if not isinstance(names, (list, tuple)) or any(n not in known for n in names):
                    raise BryceError(f"{label} outputs is a list of: color, alpha, bump")
                struct.pack_into("<i", data, base, sum({known[n] for n in names}))
            if "noise" in given:
                _put_signal(data, where["noise"], given["noise"], False, f"{label} noise")
            _put_common(data, where, given, colour, label)
    if combination is not None:
        given = _fields(combination, COMBINATION_KEYS, "combination")
        _put_common(data, _COMBINATION, given, colour, "combination")
    return bytes(data)
