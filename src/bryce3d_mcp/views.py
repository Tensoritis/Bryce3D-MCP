"""Bryce's memory dots: saved camera views.

Bryce keeps one camera record for each memory dot, named dot0 to dot7. dot0 is the
top dot, which always returns to Bryce's default view; dot1 to dot7 are the seven
dots a person fills by clicking them. A filled dot is a copy of the Camera View's
record (found by saving a scene before and after clicking a dot): the same cached
offset, matrix, translation, angles and field of view, with the word at 268 set to
0x08022024 and bits 0x80000 and 0x100000 added to the word at 272. An empty dot has
0x08000060 and 0x00400000 there and a plain view.
"""

from __future__ import annotations

import struct

from .errors import BryceError

DOTS = range(1, 8)
_FLAGS, _MORE = 268, 272
_FULL_FLAGS, _EMPTY_FLAGS = 0x08022024, 0x08000060
_FULL_BITS, _EMPTY_MORE = 0x180000, 0x00400000
# The parts of a camera record that hold the view: from the matrix that shapes it to
# just before the links at 492, and from 520 to just before the pointers at 780.
_VIEW = ((284, 492), (520, 780))


def _dot_number(dot) -> int:
    if isinstance(dot, bool) or not isinstance(dot, int) or dot not in DOTS:
        raise BryceError("dot is 1 to 7 (the top dot is Bryce's default view)")
    return dot


class MemoryDots:
    """Memory dots of a scene. Mixed into Br3."""

    def _dot_key(self, dot: int):
        key = self._camera_key(f"dot{dot}")
        if key is None:
            raise BryceError("this scene has no memory dots (it was not saved by Bryce 3D)")
        return key

    def _dot_full(self, key) -> bool:
        return struct.unpack_from("<I", self._payload(key), _FLAGS)[0] == _FULL_FLAGS

    def memory_dots(self) -> dict:
        """Each of the seven memory dots: the view it holds, or None when empty."""
        out = {}
        for dot in DOTS:
            key = self._camera_key(f"dot{dot}")
            if key is not None:
                out[str(dot)] = self.camera(f"dot{dot}") if self._dot_full(key) else None
        return out

    def set_memory_dot(self, dot, action: str = "store", view: str = "perspective",
                       **camera) -> dict:
        """store: save a view in a dot, like clicking an empty dot. The view is the
        Camera View (or the Director's View with view "director"), changed by any of
        position, heading, pitch, bank, look_at and fov. clear: empty the dot.
        recall: make the dot's view the camera, like clicking a full dot."""
        dot = _dot_number(dot)
        key = self._dot_key(dot)
        if action == "recall":
            if camera:
                raise BryceError("recall takes only the dot")
            if not self._dot_full(key):
                raise BryceError(f"memory dot {dot} is empty")
            held = self.camera(f"dot{dot}")
            self.set_camera(position=held["position"], heading=held["heading"],
                            pitch=held["pitch"], bank=held["bank"], fov=held["fov"])
            return self.memory_dots()
        if action == "clear":
            if camera:
                raise BryceError("clear takes only the dot")
            self._clear_dot(key)
            return self.memory_dots()
        if action != "store":
            raise BryceError("action is store, clear or recall")
        if view not in ("perspective", "director"):
            raise BryceError('view is "perspective" (the Camera View) or "director"')
        source = self._camera_key(view)
        if source is None:
            raise BryceError(f"this scene has no {view} camera")
        payload = self._payload(source)
        for start, end in _VIEW:
            self._write(key, start, payload[start:end])
        more = struct.unpack_from("<I", payload, _MORE)[0] | _FULL_BITS
        self._write(key, _FLAGS, struct.pack("<II", _FULL_FLAGS, more))
        if camera:
            self._aim_dot(key, view, camera)
        return self.memory_dots()

    def _aim_dot(self, key, view: str, camera: dict) -> None:
        """Change a stored dot's view by setting the camera on a copy of the scene's
        cameras, then copying the result: set_camera does all the checking."""
        names = ("perspective", "director")
        keys = [self._camera_key(n) for n in names]
        saved = [self._payload(k) for k in keys if k is not None]
        settings = self._camera_settings_snapshot(keys)
        try:
            self.set_camera(**camera)
            source = self._camera_key(view)
            aimed = self._payload(source)
        finally:
            for k, data in zip([k for k in keys if k is not None], saved):
                self._write(k, 0, data)
            self._restore_camera_settings(settings)
        for start, end in _VIEW:
            self._write(key, start, aimed[start:end])

    def _camera_settings_snapshot(self, keys) -> list:
        out = []
        for key in keys:
            if key is None:
                continue
            for channel in ("Obj_ePosition", "Obj_eOrigin", "Cam_eCraOrient", "Cam_eFOV"):
                linked = self._linked(key, channel)
                if linked is not None:
                    out.append((linked, self._payload(linked)))
        return out

    def _restore_camera_settings(self, snapshot) -> None:
        for ref, data in snapshot:
            self._write(ref, 0, data)

    def _clear_dot(self, key) -> None:
        empty = next((k for k in (self._camera_key(f"dot{d}") for d in DOTS)
                      if k is not None and k != key and not self._dot_full(k)), None)
        if empty is not None:
            payload = self._payload(empty)
            for start, end in _VIEW:
                self._write(key, start, payload[start:end])
            self._write(key, _FLAGS, payload[_FLAGS:_FLAGS + 8])
            return
        # Every other dot is full: write the empty view Bryce saves.
        plain = struct.pack("<9d", 1, 0, 0, 0, 1, 0, 0, 0, 1)
        self._write(key, 356, bytes(24) + plain + bytes(24))
        self._write(key, 644, bytes(24))
        self._write(key, _FLAGS, struct.pack("<II", _EMPTY_FLAGS, _EMPTY_MORE))
