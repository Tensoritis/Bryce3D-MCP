"""Object Attributes, torus thickness, light gels and the panorama render choice,
as worked out from scenes Bryce 3D saved with each one set alone."""

import struct

import pytest

import scene_files
from bryce3d_mcp import sceneops
from bryce3d_mcp.br3 import Br3
from bryce3d_mcp.errors import BryceError


def words(scene, name):
    return struct.unpack_from("<II", scene._payload(scene.find(name)[1]), 268)


def test_each_switch_writes_bryces_bit():
    s = Br3.from_bytes(scene_files.basic_scene())
    cases = [({"hidden": True}, (0, 0x1)), ({"locked": True}, (0x2, 0x2)),
             ({"show_as_box": True}, (0x8, 0)), ({"show_origin": True}, (0x1000, 0)),
             ({"trajectory": "always"}, (0x80, 0)), ({"handles": False}, (0x40000000, 0)),
             ({"tangents": True}, (0x200, 0)), ({"ribbon": True}, (0x100, 0)),
             ({"align_to_path": True}, (0x400, 0))]
    for settings, wanted in cases:
        s = Br3.from_bytes(scene_files.basic_scene())
        sceneops.apply(s, [{"op": "attributes", "name": "Cube 1", **settings}])
        assert words(s, "Cube 1") == wanted, settings
        shown = s.describe(*s.find("Cube 1"))["attributes"]
        assert all(shown[k] == v for k, v in settings.items())
    sceneops.apply(s, [{"op": "attributes", "name": "Cube 1", "align_to_path": False,
                        "trajectory": "selected"}])
    assert words(s, "Cube 1") == (0x40, 0)


def test_motion_mode_goes_on_every_animated_track():
    s = Br3.from_bytes(scene_files.basic_scene())
    with pytest.raises(BryceError, match="not animated"):
        sceneops.apply(s, [{"op": "attributes", "name": "Cube 1", "motion": "repeat"}])
    sceneops.apply(s, [
        {"op": "keyframes", "name": "Cube 1", "keys": [
            {"frame": 0, "position": [0, 10, 0]}, {"frame": 15, "position": [0, 30, 0]}]},
        {"op": "attributes", "name": "Cube 1", "motion": "pendulum"}])
    track = s._linked(s.find("Cube 1")[1], "Obj_ePosition")
    assert struct.unpack_from("<I", s._payload(track), 20)[0] == 2
    assert s.describe(*s.find("Cube 1"))["attributes"]["motion"] == "pendulum"


def test_bad_attributes_are_refused():
    s = Br3.from_bytes(scene_files.basic_scene())
    for bad in ({"hidden": "yes"}, {"trajectory": "sometimes"}, {"motion": "bounce"}):
        with pytest.raises(BryceError):
            sceneops.apply(s, [{"op": "attributes", "name": "Cube 1", **bad}])


def test_torus_radius():
    s = Br3.from_bytes(scene_files.torus_scene())
    assert s.torus_radius(s.find("Torus 1")[1]) == 256
    info = sceneops.apply(s, [{"op": "torus", "name": "Torus 1", "radius": 64}])[0]
    assert info["torus_radius"] == 64
    payload = s._payload(s.find("Torus 1")[1])
    assert struct.unpack_from("<2d", payload, 644) == (0.25, 3.75)
    with pytest.raises(BryceError):
        sceneops.apply(s, [{"op": "torus", "name": "Torus 1", "radius": 600}])


def test_light_gel_marks_the_light_material():
    s = Br3.from_bytes(scene_files.light_scene())
    material = s._own_material("Spot 1")
    s._write(material, 268, struct.pack("<I", 0x10004))         # Bryce's plain light
    assert "gel" not in s.describe(*s.find("Spot 1"))["light"]
    info = sceneops.apply(s, [{"op": "light_gel", "name": "Spot 1",
                               "material": {"color": "#ff0000"}}])[0]
    assert info["light"]["gel"] is True
    assert info["material"]["color"] == "#ff0000"
    flags = struct.unpack_from("<I", s._payload(s._own_material("Spot 1")), 268)[0]
    assert flags & 0x8 and not flags & 0x4
    with pytest.raises(BryceError, match="not a light"):
        sceneops.apply(Br3.from_bytes(scene_files.basic_scene()),
                       [{"op": "light_gel", "name": "Cube 1", "material": {}}])


def test_panorama_is_kept_on_the_view_cameras():
    s = Br3.from_bytes(scene_files.basic_scene())
    assert s.document()["render_type"] != "panorama"
    sceneops.apply(s, [{"op": "document", "render_type": "panorama"}])
    assert s.document()["render_type"] == "panorama"
    for view in ("perspective", "director"):
        word = struct.unpack_from("<I", s._payload(s._camera_key(view)), 272)[0]
        assert word & 0x10000 and not word & 0x4000
    sceneops.apply(s, [{"op": "document", "render_type": "mask"}])
    assert s.document()["render_type"] == "mask"
    word = struct.unpack_from("<I", s._payload(s._camera_key("perspective")), 272)[0]
    assert word & 0x4000 and not word & 0x10000
