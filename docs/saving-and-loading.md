# Saving and loading

| Tool | What it does |
| --- | --- |
| `load_file` | Open a scene, merge one into the current scene, or import a model into the running Bryce. For unsaved work choose `stop` (default), `save` (to `save_current_to`, then open) or `discard` |
| `save_scene` | Save, or Save As to a `.br3` path. With a path, success is reported only once a complete scene file has been written. Existing files need `overwrite` |
| `answer_save_box` | Press Don't Save, Cancel or Save on Bryce's own "Do you want to save your changes?" box (needs the bridge) |

That box is drawn by Bryce, so Windows tools cannot see it. The server recognizes it in a
picture of Bryce's window (checked against the two pictures of it from a real run). The
`br3_` file tools read and write scene files without Bryce running at all.
