"""The Deep Texture Editor settings and the keys for texture placement and light edge
softness, against synthetic records laid out as Bryce saves them."""

import struct

import pytest

from bryce3d_mcp import deeptex, sceneops
from bryce3d_mcp.br3 import Br3, _colour, quaternion_from_euler
from bryce3d_mcp.errors import BryceError
from test_curves import lamp_scene
from test_features import install, library, named, reread, run, scene  # noqa: F401


def word(payload, at):
    return struct.unpack_from("<i", payload, at)[0]


def test_settings_land_where_bryce_keeps_them():
    # The words Bryce wrote when these controls were changed one at a time.
    data = deeptex.apply(bytes(1588), _colour, components=2, blend=["Multiply"], component=[
        {"outputs": ["color", "alpha"], "color_mode": "Banded", "hls": True,
         "noise": {"type": "Turbulence", "mode": "Multiply", "octaves": 0, "dimension": "3D",
                   "direction": [1, 91], "frequency": [46, 45, 47]},
         "phase": {"type": "Sine", "dimension": "2D", "octaves": 1, "amplitude": 450,
                   "direction": [46, 1], "frequency": [505, 504, 504]},
         "filter": {"type": "Gaussian", "a": 2, "b": 0, "c": 6},
         "colors": ["#ffffff", "#020202", "#ffff00"]}])
    assert word(data, 504) == 2 and word(data, 512) == 3
    assert word(data, 584) == 3                               # alpha 1 + color 2
    assert word(data, 592) == 0x462A                          # Turbulence 3D, Multiply 0
    assert [word(data, o) for o in (596, 600, 604, 608, 612)] == [1, 91, 46, 45, 47]
    assert word(data, 616) == 0x105                           # Sine 2D, 1 octave
    assert [word(data, o) for o in (620, 624, 628, 632)] == [450, 46, 1, 505]
    assert word(data, 644) == 6 and word(data, 648) == 6
    assert struct.unpack_from("<2f", data, 652) == (2.0, 0.0)
    assert word(data, 660) == 9 and word(data, 664) == 0x40
    assert data[668:680] == bytes((255, 255, 255, 0, 2, 2, 2, 0, 0, 255, 255, 0))


def test_described_back_as_given():
    data = deeptex.apply(bytes(1588), _colour, components=3, blend=["Add", "Difference"],
                         component={"3": {"noise": {"type": "Leopard", "mode": "Displaced Max",
                                                    "octaves": 9, "dimension": 1},
                                          "outputs": "bump"}},
                         combination={"color_mode": "EarthMap", "colors": [None, "#ff0000",
                                                                         None]})
    found = deeptex.describe(data)
    assert found["components"] == 3 and found["blend"] == ["Add", "Difference"]
    third = found["component"][2]
    assert third["outputs"] == ["bump"]
    assert third["noise"]["type"] == "Leopard" and third["noise"]["mode"] == "Displaced Max"
    assert third["noise"]["octaves"] == 9 and third["noise"]["dimension"] == "1D"
    assert found["combination"]["color_mode"] == "EarthMap"
    assert found["combination"]["colors"][1] == "#ff0000"


@pytest.mark.parametrize("change, message", [
    ({"components": 4}, "components"),
    ({"blend": ["Blur"]}, "blend must be one of"),
    ({"component": [{"noise": {"type": "Plasma"}}]}, "noise type"),
    ({"component": [{"noise": {"octaves": 10}}]}, "octaves"),
    ({"component": [{"noise": {"speed": 1}}]}, "does not take speed"),
    ({"component": [{"filter": {"type": "Blur"}}]}, "filter type"),
    ({"component": [{"outputs": ["glow"]}]}, "outputs"),
    ({"component": {"4": {}}}, "keyed by 1, 2 or 3"),
    ({"combination": {"noise": {}}}, "combination does not take noise"),
])
def test_bad_settings_are_refused(change, message):
    with pytest.raises(BryceError, match=message):
        deeptex.apply(bytes(1588), _colour, **change)


def test_the_operation_edits_an_objects_texture(scene, library, install):
    scene = run(scene, library, install,
                {"op": "material_preset", "name": "Cube 1", "preset": "Checker"},
                {"op": "deep_texture", "name": "Cube 1", "components": 1,
                 "component": [{"noise": {"type": "Waves", "frequency": 80},
                                "color_mode": "Spline Interpol"}]})
    deep = named(scene)["Cube 1"]["material"]["texture_details"]["checks"]["deep"]
    assert deep["components"] == 1
    assert deep["component"][0]["noise"]["type"] == "Waves"
    assert deep["component"][0]["noise"]["frequency"] == [80, 80, 80]
    with pytest.raises(BryceError, match="at least one"):
        sceneops.apply(scene, [{"op": "deep_texture", "name": "Cube 1"}], library, install)


def test_texture_placement_can_be_keyed(scene, library, install):
    scene = run(scene, library, install,
                {"op": "material_preset", "name": "Cube 1", "preset": "Checker"})
    scene.set_keyframes("Cube 1", target="texture", keys=[
        {"frame": 0, "scale": 0.25, "rotation": [0, 0, 0]},
        {"frame": 10, "scale": [1, 2, 3], "rotation": [0, 90, 0]}])
    scene = Br3.from_bytes(scene.data)
    material = scene._own_material("Cube 1")
    texture = scene._textures(material)["color"]
    payload = scene._payload(texture)
    assert scene._linked(texture, "Btx_eTrnScale") and scene._linked(texture, "Btx_eTrnRot")
    assert word(payload, 360) != 0 and word(payload, 368) != 0
    names = list(scene._classes)
    assert names.index("Btx_eTrnScale") < names.index("C3dBaseMaterial")
    report = scene.animated_settings()["textures"]["Cube 1"]
    assert report["scale"]["keys"][1]["value"] == [1, 2, 3]
    scene.set_time({"frame": 10})
    payload = scene._payload(texture)
    assert struct.unpack_from("<3d", payload, 276) == pytest.approx((1, 2, 3))
    assert struct.unpack_from("<4d", payload, 324) == pytest.approx(
        quaternion_from_euler((0, 90, 0)))
    scene.set_time({"frame": 5})
    assert struct.unpack_from("<3d", scene._payload(texture), 276) == pytest.approx(
        (0.625, 1.125, 1.625))


def test_texture_keys_need_a_procedural_texture(scene, library, install):
    with pytest.raises(BryceError, match="no procedural texture"):
        scene.set_keyframes("Cube 1", target="texture",
                            keys=[{"frame": 0, "scale": 1}, {"frame": 5, "scale": 2}])


def test_edge_softness_can_be_keyed():
    scene = Br3.from_bytes(lamp_scene())
    scene.set_keyframes("Spotlight 1", target="light", keys=[
        {"frame": 0, "edge_softness": 0}, {"frame": 10, "edge_softness": 80}])
    scene = Br3.from_bytes(scene.data)
    ref = scene.find("Spotlight 1")[1]
    assert word(scene._payload(ref), 844) != 0
    assert scene._linked(ref, "ConL_eFallOff")
    scene.set_time({"frame": 5})
    assert struct.unpack_from("<d", scene._payload(ref), 836)[0] == pytest.approx(2.0)
    assert scene.light(*scene.find("Spotlight 1"))["edge_softness"] == pytest.approx(40)
    with pytest.raises(BryceError, match="animated"):
        scene.set_light("Spotlight 1", {"edge_softness": 10})
