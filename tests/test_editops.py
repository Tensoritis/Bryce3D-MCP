"""The Edit palette operations (align, randomize, replicate, land, snap, convert) and
the Create palette's stretched and squashed variants."""

import struct

import pytest

import scene_files
from bryce3d_mcp import sceneops
from bryce3d_mcp.br3 import Br3
from bryce3d_mcp.errors import BryceError


def scene():
    return Br3.from_bytes(scene_files.basic_scene())


def library():
    return Br3.from_bytes(scene_files.template_scene())


def objects(document):
    return {o["name"]: o for o in document.objects()}


def test_align_lines_up_bottoms_and_centres():
    s = scene()
    sceneops.apply(s, [
        {"op": "set", "name": "Cube 1", "position": [0, 30, 0]},
        {"op": "duplicate", "name": "Cube 1", "new_name": "Tall",
         "position": [40, 50, 0], "size": [20.48, 40.96, 20.48]},
        {"op": "align", "names": ["Cube 1", "Tall"], "axis": "y", "end": "bottom"},
    ])
    found = objects(s)
    bottoms = [found[n]["position"][1] - found[n]["size"][1] / 2 for n in ("Cube 1", "Tall")]
    assert bottoms == pytest.approx([30 - 10.24] * 2, abs=1e-3)
    sceneops.apply(s, [{"op": "align", "names": ["Cube 1", "Tall"], "axis": "x",
                        "to": 5}])
    assert [objects(s)[n]["position"][0] for n in ("Cube 1", "Tall")] == \
        pytest.approx([5, 5], abs=1e-3)


def test_distribute_spaces_evenly():
    s = scene()
    sceneops.apply(s, [
        {"op": "duplicate", "name": "Cube 1", "new_name": "B", "position": [10, 10.24, 0]},
        {"op": "duplicate", "name": "Cube 1", "new_name": "C", "position": [100, 10.24, 0]},
        {"op": "set", "name": "Cube 1", "position": [0, 10.24, 0]},
        {"op": "align", "names": ["Cube 1", "B", "C"], "axis": "x", "distribute": True},
    ])
    assert [objects(s)[n]["position"][0] for n in ("Cube 1", "B", "C")] == \
        pytest.approx([0, 50, 100], abs=1e-3)


def test_replicate_steps_each_copy_on():
    s = scene()
    result = sceneops.apply(s, [
        {"op": "set", "name": "Cube 1", "position": [0, 10.24, 0]},
        {"op": "replicate", "name": "Cube 1", "count": 3, "offset": [25, 0, 0],
         "rotation": [0, 30, 0], "scale": 0.5, "name_prefix": "Step"}])[-1]
    assert result["copies"] == ["Step 1", "Step 2", "Step 3"]
    found = objects(s)
    assert found["Step 3"]["position"][0] == pytest.approx(75, abs=1e-3)
    assert found["Step 2"]["rotation"][1] == pytest.approx(60, abs=1e-3)
    assert found["Step 3"]["size"][0] == pytest.approx(20.48 / 8, abs=1e-2)
    with pytest.raises(BryceError):
        sceneops.apply(s, [{"op": "replicate", "name": "Cube 1", "count": 0}])


def test_randomize_is_repeatable_and_bounded():
    def run():
        s = scene()
        sceneops.apply(s, [{"op": "set", "name": "Cube 1", "position": [0, 10.24, 0]},
                           {"op": "randomize", "names": ["Cube 1"], "position": 10,
                            "rotation": [0, 90, 0], "size": 0.5, "seed": 7,
                            "mode": "2d"}])
        return objects(s)["Cube 1"]
    first, second = run(), run()
    assert first == second
    assert first["position"][1] == pytest.approx(10.24, abs=1e-3)      # 2d keeps height
    assert all(abs(v) <= 10 + 1e-6 for v in (first["position"][0], first["position"][2]))
    assert 0.5 * 20.48 - 1e-3 <= first["size"][0] <= 1.5 * 20.48 + 1e-3


def test_land_drops_onto_the_ground_and_onto_objects():
    s = scene()
    sceneops.apply(s, [
        {"op": "set", "name": "Cube 1", "position": [0, 80, 0]},
        {"op": "land", "name": "Cube 1"}])
    # It comes to rest on the ground plane, which this scene has at y 0.01.
    assert objects(s)["Cube 1"]["position"][1] == pytest.approx(10.25, abs=1e-3)
    sceneops.apply(s, [
        {"op": "duplicate", "name": "Cube 1", "new_name": "Top", "position": [5, 90, 0]},
        {"op": "land", "name": "Top"}])
    assert objects(s)["Top"]["position"][1] == pytest.approx(30.73, abs=1e-3)


def test_snap_to_grid():
    s = scene()
    sceneops.apply(s, [{"op": "set", "name": "Cube 1", "position": [13, 22, -7]},
                       {"op": "snap", "name": "Cube 1", "grid": 10}])
    assert objects(s)["Cube 1"]["position"] == pytest.approx([10, 20, -10], abs=1e-3)


def test_convert_keeps_place_size_and_material():
    s = scene()
    sceneops.apply(s, [{"op": "set", "name": "Cube 1", "position": [3, 12, 4],
                        "size": [10, 24, 10], "material": {"color": "#336699"}}])
    before = objects(s)["Cube 1"]
    sceneops.apply(s, [{"op": "convert", "name": "Cube 1", "kind": "sphere"}], library())
    after = objects(s)["Cube 1"]
    assert after["kind"] == "sphere"
    assert after["position"] == pytest.approx(before["position"], abs=1e-3)
    assert after["size"] == pytest.approx(before["size"], abs=1e-2)
    assert after["material"]["color"] == "#336699"
    assert [o["kind"] for o in s.objects()].count("cube") == 0


def test_stretched_variant_writes_bryces_base_matrix_and_stands_on_ground():
    s = scene()
    info = sceneops.apply(s, [{"op": "add", "kind": "stretched_cube", "name": "Post"}])[0]
    assert info["kind"] == "cube"
    assert info["size"] == pytest.approx([10.24, 40.96, 20.48], abs=1e-2)
    assert info["position"][1] == pytest.approx(20.48, abs=1e-3)
    _, ref = s.find("Post")
    assert struct.unpack_from("<9d", s._payload(ref), 284) == (1, 0, 0, 0, 4, 0, 0, 0, 2)
    # Sizing it later keeps the stretch in the base and changes the scale.
    resized = sceneops.apply(s, [{"op": "set", "name": "Post", "size": [5, 80, 10]}])[0]
    assert resized["size"] == pytest.approx([5, 80, 10], abs=1e-2)


def test_water_plane_needs_one_to_copy():
    with pytest.raises(BryceError, match="water plane"):
        sceneops.apply(scene(), [{"op": "add", "kind": "water_plane"}])
