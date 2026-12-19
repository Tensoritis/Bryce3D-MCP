# Tools

| Group | Tools | Input needed |
| --- | --- | --- |
| Scene files | `br3_status`, `br3_operations`, `br3_presets`, `br3_new`, `br3_edit`, `br3_info`, `br3_preview`, `br3_animate`, `br3_terrain_picture`, `br3_export_obj`, `br3_render_result` | None |
| Run Bryce | `br3_render`, `br3_render_animation`, `br3_open_in_bryce`, `bryce_command`, `open_lab` (Sky Lab needs input), `bryce_file_command`, `list_menus`, `bryce_dialogs`, `press_dialog_button`, `submit_file_dialog` | None (window messages) |
| Files | `load_file`, `save_scene`, `answer_save_box` (needs input) | None |
| Look | `bryce_status`, `screenshot`, `save_render_image`, `render_status`, `render` (`mode="button"` needs input) | None |
| Bridge | `bryce_connect_bridge`, `bryce_disconnect_bridge` | None |
| Terrain libraries | `terrain_list`, `terrain_preview`, `terrain_operations`, `terrain_edit`, `terrain_export` | None |
| Geometry files | `generate_mesh` (OBJ or DXF), `generate_heightmap` | None |
| Reference | `set_ui_origin`, `list_catalog`, `list_commands` | None |
| Build by interface | `build_scene`, `create_object`, `set_attributes`, `apply_material`, `browse_object_library`, `insert_library_object`, `run_command` | Bridge or real input |
| Reach anything else | `hover`, `click`, `drag`, `press_keys`, `type_text` | Bridge or real input |

## Rendering

Bryce does the real rendering. `br3_render` opens a scene in the running Bryce, chooses
Clear and Render from its menu, waits until the picture stops changing and returns it at
on-screen size. All of it is window messages and a picture of Bryce's own window. Bryce
must not be minimized. It refuses to replace unsaved work (known only with the bridge)
unless `discard_changes` is set, and never reports a blank picture as finished. A Windows question box is reported with its buttons; a box that
Bryce draws itself, such as the Render Report, shows only in the picture.

`br3_render_result` reads the `.bmp` that Bryce writes beside a scene (same name), straight
from disk. In testing the bitmap sometimes appeared only after saving in Bryce. For other
formats, `bryce_file_command` runs Export Image or Render to Disk and fills in the file
name; any options box Bryce then shows still needs handling.
