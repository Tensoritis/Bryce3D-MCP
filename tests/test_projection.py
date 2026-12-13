"""The camera's 2D Projection (pan and scale), a torus's radius and a terrain's clipping,
set and keyed, against synthetic records laid out as Bryce saves them."""

import struct

import pytest

from bryce3d_mcp import sceneops
from bryce3d_mcp.br3 import Br3
from bryce3d_mcp.errors import BryceError
from scene_files import basic_scene, template_scene, torus_scene


def doubles(scene, ref, at, n):
    return struct.unpack_from(f"<{n}d", scene._payload(ref), at)


def test_pan_and_scale_land_in_both_views():
    scene = Br3.from_bytes(basic_scene())
    shown = scene.set_camera(pan=[0.3, -0.2], scale=50)
    assert shown["pan"] == [0.3, -0.2] and shown["scale"] == 50.0
    key = scene._camera_key("perspective") or scene._first("C3dBaseCamera")
    assert doubles(scene, key, 748, 4) == (0.3, -0.2, 2.0, 2.0)


def test_camera_op_takes_pan_and_scale():
    scene = Br3.from_bytes(basic_scene())
    sceneops.apply(scene, [{"op": "camera", "scale": 200}], None, None)
    assert Br3.from_bytes(scene.data).camera()["scale"] == 200.0
    with pytest.raises(BryceError, match="percentage"):
        scene.set_camera(scale=0)
    with pytest.raises(BryceError, match=r"\[x, y\]"):
        scene.set_camera(pan=1)


def test_pan_and_scale_keys_make_four_tracks():
    scene = Br3.from_bytes(basic_scene())
    scene.set_keyframes(target="camera", keys=[
        {"frame": 0, "pan": [0, 0], "scale": 100},
        {"frame": 30, "pan": [-0.3, 0.2], "scale": 50}])
    again = Br3.from_bytes(scene.data)
    camera = again.animated_settings()["camera"]
    assert set(camera) >= {"pan_x", "pan_y", "zoom_x", "zoom_y"}
    assert [k["value"] for k in camera["zoom_y"]["keys"]] == [100.0, 50.0]
    assert [k["value"] for k in camera["pan_x"]["keys"]] == [0.0, -0.3]


def test_torus_radius_keys():
    scene = Br3.from_bytes(torus_scene())
    scene.set_keyframes("Torus 1", target="shape", keys=[
        {"frame": 0, "radius": 40}, {"frame": 30, "radius": 480}])
    again = Br3.from_bytes(scene.data)
    shape = again.animated_settings()["shapes"]["Torus 1"]
    for track in ("tube", "ring"):
        assert [k["value"] for k in shape[track]["keys"]] == [40.0, 480.0]
    ref = again.find("Torus 1")[1]
    assert {o[0] for _, o in again._links(ref)} >= {"Tor_eMinorRad", "Tor_eMajorRad"}
    with pytest.raises(BryceError, match="512"):
        scene.set_keyframes("Torus 1", target="shape", keys=[{"frame": 0, "radius": 600}])


def test_torus_radius_follows_its_tracks():
    scene = Br3.from_bytes(torus_scene())
    scene.set_keyframes("Torus 1", target="shape", keys=[{"frame": 0, "radius": 40}])
    scene.set_torus_radius("Torus 1", 300)          # one key: no longer animated
    ref = scene.find("Torus 1")[1]
    tube = scene._payload(scene._linked(ref, "Tor_eMinorRad"))
    assert struct.unpack_from("<d", tube, 192)[0] == pytest.approx(300 / 256)
    assert scene.torus_radius(ref) == 300.0


def test_terrain_clip_set_and_keyed():
    scene = Br3.from_bytes(template_scene())
    sceneops.apply(scene, [{"op": "terrain", "name": "Terrain 1", "clip": [0.3, 0.7]}],
                   None, None)
    ref = scene.find("Terrain 1")[1]
    assert scene.terrain_clip(ref) == [0.3, 0.7]
    scene.set_keyframes("Terrain 1", target="shape", keys=[
        {"frame": 0, "clip": [0, 1]}, {"frame": 30, "clip": [0.3, 0.7]}])
    shape = Br3.from_bytes(scene.data).animated_settings()["shapes"]["Terrain 1"]
    assert [k["value"] for k in shape["clip_high"]["keys"]] == [1.0, 0.7]
    with pytest.raises(BryceError, match="low < high"):
        scene.set_terrain_clip("Terrain 1", [0.8, 0.2])
    with pytest.raises(BryceError, match="not a torus or terrain"):
        scene.set_keyframes("Sphere 1", target="shape", keys=[{"frame": 0, "radius": 4}])
