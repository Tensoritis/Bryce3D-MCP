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
SWITCHES = ("hidden", "locked", "show_as_box", "show_origin", "handles", "tangents",
            "ribbon", "align_to_path")
ATTRIBUTES = (*SWITCHES, "trajectory", "motion")
# The object classes that carry these words: what Bryce shows Object Attributes for.
_NOT_OBJECTS = ("C3dBaseCamera",)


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
                 "motion": "one_shot"}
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
        self._write(ref, _WORD, struct.pack("<II", word, more))
        return {"name": self._name(ref), "attributes": self.attributes(ref)}
