"""Object Attributes: the General and Animation tabs of Bryce's Object Attributes box.

Each switch was found by setting it alone in Bryce 3D on a fresh cube (or on four
animated cubes for the motion modes), saving, and comparing the files:

word 268 of an object record      word 272
  0x00000001  selected              0x1  hidden
  0x00000002  locked (with 272)     0x2  locked
  0x00000008  show as box
  0x00000040  trajectory shown when selected (Bryce's default)
  0x00000080  trajectory always shown (neither bit: hidden)
  0x00000100  show trajectory as ribbon
  0x00000200  show tangents
  0x00000400  align to the trajectory
  0x00001000  show origin handle (also set by tracking, see links.py)
  0x40000000  hide handles (Bryce shows them by default)

The family (Bryce's Family box, the coloured square beside a selection) is the
word at 476, 0 to 24, the square picked in the box's 5 x 5 grid: Bryce calls 0
"Default Family" and the others "Family 2" to "Family 25". The word at 480 is the
colour the object's wireframe is drawn in, 0x00RRGGBB, which starts as the square's
colour and can be changed in the box. Family names are not saved in the scene.

Make One-Shot, Circular, Pendulum and Repeat are not kept on the object: Bryce writes
0, 1, 2 or 3 into the word at 20 of each animated setting record (the track header).
"""

from __future__ import annotations

import struct

from .errors import BryceError

_WORD, _MORE = 268, 272
_SELECTED, _LOCKED, _BOX = 0x1, 0x2, 0x8
_WHEN_SELECTED, _ALWAYS, _RIBBON, _TANGENTS, _ALIGN = 0x40, 0x80, 0x100, 0x200, 0x400
_ORIGIN, _NO_HANDLES = 0x1000, 0x40000000
_HIDDEN, _LOCKED_TOO = 0x1, 0x2
TRAJECTORY = {"hidden": 0, "selected": _WHEN_SELECTED, "always": _ALWAYS}
MOTION = {"one_shot": 0, "circular": 1, "pendulum": 2, "repeat": 3}
_MOTION_WORD = 20
_FAMILY, _FAMILY_COLOR = 476, 480
# The colours of the 25 squares of Bryce's Family box, row by row.
FAMILY_COLORS = (0x555555, 0x1FFDF4, 0xD91FFF, 0xFCEF07, 0xFCFCFC,
                 0xDCA2D0, 0xA7AADE, 0x9CDACF, 0xCAD084, 0xD5BB90,
                 0xA63DA1, 0x4647B5, 0x3EA795, 0x5FB94A, 0xA7733E,
                 0xFE1779, 0x000BF4, 0x004F86, 0x4CFF27, 0xFC8807,
                 0x7E0039, 0x000866, 0x006653, 0x361500, 0x361500)
SWITCHES = ("hidden", "locked", "show_as_box", "show_origin", "handles", "tangents",
            "ribbon", "align_to_path")
ATTRIBUTES = (*SWITCHES, "trajectory", "motion", "family", "family_color")
# The object classes that carry these words: what Bryce shows Object Attributes for.
_NOT_OBJECTS = ("C3dBaseCamera",)


def _hex(value: int) -> str:
    return f"#{value & 0xFFFFFF:06x}"


def _color(value) -> int:
    text = value.strip().lstrip("#") if isinstance(value, str) else ""
    if len(text) != 6 or any(c not in "0123456789abcdefABCDEF" for c in text):
        raise BryceError('family_color is a colour like "#33cc66"')
    return int(text, 16)


def _usual_family(class_name: str) -> int:
    """The family Bryce gives a new object: lights go in Family 4 (yellow) and
    imported meshes in Family 21, the rest in the Default Family."""
    if class_name.endswith("Light"):
        return 4
    return 21 if class_name == "C3dTriMeshType2" else 1


def _name_of(table: dict, value: int) -> str:
    return next(name for name, v in table.items() if v == value)


class ObjectAttributes:
    """Mixed into Br3."""

    def _attribute_words(self, ref) -> tuple[int, int]:
        payload = self._payload(ref)
        if ref[0] in _NOT_OBJECTS or len(payload) < 276:
            raise BryceError(f"{self._name(ref)!r} has no Object Attributes")
        return struct.unpack_from("<II", payload, _WORD)

    def _animated_tracks(self, ref) -> list:
        tracks = []
        for class_name in ("Obj_ePosition", "Obj_eOrient", "Obj_eScale", "Obj_eShear",
                           "Obj_eOrigin", "Obj_ePathT"):
            track = self._linked(ref, class_name)
            if track is not None and struct.unpack_from("<I", self._payload(track), 8)[0] > 1:
                tracks.append(track)
        return tracks

    def attributes(self, ref) -> dict:
        word, more = self._attribute_words(ref)
        out = {
            "hidden": bool(more & _HIDDEN),
            "locked": bool(word & _LOCKED or more & _LOCKED_TOO),
            "show_as_box": bool(word & _BOX),
            "show_origin": bool(word & _ORIGIN),
            "trajectory": ("always" if word & _ALWAYS else "selected"
                           if word & _WHEN_SELECTED else "hidden"),
            "handles": not word & _NO_HANDLES,
            "tangents": bool(word & _TANGENTS),
            "ribbon": bool(word & _RIBBON),
            "align_to_path": bool(word & _ALIGN),
        }
        payload = self._payload(ref)
        if len(payload) >= _FAMILY_COLOR + 4:
            family, color = struct.unpack_from("<II", payload, _FAMILY)
            out["family"] = family + 1
            out["family_color"] = _hex(color)
        tracks = self._animated_tracks(ref)
        if tracks:
            modes = {struct.unpack_from("<I", self._payload(t), _MOTION_WORD)[0]
                     for t in tracks}
            out["motion"] = (_name_of(MOTION, modes.pop()) if len(modes) == 1
                             and min(modes | {0}) in MOTION.values() else "mixed")
        return out

    def changed_attributes(self, ref) -> dict:
        """Only what differs from a new object's attributes, for br3_info."""
        try:
            found = self.attributes(ref)
        except BryceError:
            return {}
        usual = {"hidden": False, "locked": False, "show_as_box": False,
                 "show_origin": False, "trajectory": "selected", "handles": True,
                 "tangents": False, "ribbon": False, "align_to_path": False,
                 "motion": "one_shot", "family": _usual_family(ref[0])}
        if found.get("family") in range(1, 26):
            usual["family_color"] = _hex(FAMILY_COLORS[found["family"] - 1])
        if self.target_of(ref) is not None:          # tracking sets the origin bit
            usual["show_origin"] = found["show_origin"]
        return {k: v for k, v in found.items() if usual.get(k) != v}

    def set_attributes(self, name: str, settings: dict) -> dict:
        unknown = sorted(set(settings) - set(ATTRIBUTES))
        if unknown:
            raise BryceError(f"unknown attribute(s) {', '.join(unknown)}; use "
                             f"{', '.join(ATTRIBUTES)}")
        _, ref = self.find(name)
        word, more = self._attribute_words(ref)
        for key in SWITCHES:
            if key in settings and not isinstance(settings[key], bool):
                raise BryceError(f"{key} must be true or false")

        def bit(value: int, mask: int, on: bool) -> int:
            return value | mask if on else value & ~mask

        if "hidden" in settings:
            more = bit(more, _HIDDEN, settings["hidden"])
            if settings["hidden"]:
                word &= ~_SELECTED                   # Bryce drops a hidden selection
        if "locked" in settings:
            word = bit(word, _LOCKED, settings["locked"])
            more = bit(more, _LOCKED_TOO, settings["locked"])
        if "show_as_box" in settings:
            word = bit(word, _BOX, settings["show_as_box"])
        if "show_origin" in settings:
            if not settings["show_origin"] and self.target_of(ref) is not None:
                raise BryceError(f"{name!r} is tracking another object, which keeps its "
                                 "origin handle shown; untrack it first")
            word = bit(word, _ORIGIN, settings["show_origin"])
        if "handles" in settings:
            word = bit(word, _NO_HANDLES, not settings["handles"])
        for key, mask in (("tangents", _TANGENTS), ("ribbon", _RIBBON),
                          ("align_to_path", _ALIGN)):
            if key in settings:
                word = bit(word, mask, settings[key])
        if "trajectory" in settings:
            if settings["trajectory"] not in TRAJECTORY:
                raise BryceError(f"trajectory must be one of {', '.join(TRAJECTORY)}")
            word = (word & ~(_WHEN_SELECTED | _ALWAYS)) | TRAJECTORY[settings["trajectory"]]
        if "motion" in settings:
            mode = MOTION.get(settings["motion"])
            if mode is None:
                raise BryceError(f"motion must be one of {', '.join(MOTION)}")
            tracks = self._animated_tracks(ref)
            if not tracks:
                raise BryceError(f"{name!r} is not animated; give it keyframes first")
            for track in tracks:
                self._write(track, _MOTION_WORD, struct.pack("<I", mode))
        if "family" in settings or "family_color" in settings:
            self._set_family(ref, settings.get("family"), settings.get("family_color"))
        self._write(ref, _WORD, struct.pack("<II", word, more))
        return {"name": self._name(ref), "attributes": self.attributes(ref)}

    def _set_family(self, ref, family, color) -> None:
        if len(self._payload(ref)) < _FAMILY_COLOR + 4:
            raise BryceError(f"{self._name(ref)!r} has no family")
        if family is None:
            index = struct.unpack_from("<I", self._payload(ref), _FAMILY)[0]
        elif isinstance(family, bool) or not isinstance(family, int) or not 1 <= family <= 25:
            raise BryceError("family is 1 (Bryce's Default Family) to 25: the square of "
                             "the Family box, counted row by row")
        else:
            index = family - 1
        if color is not None:
            value = _color(color)
        elif family is not None:
            value = FAMILY_COLORS[index]
        else:
            value = struct.unpack_from("<I", self._payload(ref), _FAMILY_COLOR)[0]
        self._write(ref, _FAMILY, struct.pack("<II", index, value))

    def family_members(self) -> dict:
        """The objects of each family other than the Default Family, which is how
        Bryce's Selection palette picks a family."""
        out = {}
        for _, ref in self._objects():
            try:
                found = self.attributes(ref)
            except BryceError:
                continue
            if found.get("family", 1) != 1:
                out.setdefault(found["family"], []).append(self._name(ref))
        for family, names in out.items():
            if len(names) > 20:
                out[family] = names[:20] + [f"... {len(names) - 20} more"]
        return out
