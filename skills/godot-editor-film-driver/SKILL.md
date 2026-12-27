---
name: godot-editor-film-driver
description: Record the Godot 4 editor being operated, with no hand on the mouse. A small editor addon replays a JSON job of pointer moves, drags, clicks, toolbar presses, keys and wheel turns on the real editor window, draws its own pointer, and saves every editor frame as a picture, so a tool demo or tutorial shot is repeatable frame for frame and can be re-timed by editing numbers. Built for filming an editor plugin's tools (tested with Cyclops Level Builder 1.5.4 on Godot 4.8); world positions are turned into screen positions, so a job says "drag from this corner to that corner" in scene coordinates. Use when you need editor footage for a film, a tutorial, a bug report or a regression picture, when a screen recorder would need a person at the desk, or when an editor shot must be redone at another speed. Also for 「錄 Godot 編輯器操作」「腳本操作游標」「編輯器教學畫面」.
---

# Godot editor film driver

A screen recording of an editor needs a person, and no two takes match. This addon plays a list of steps on the editor itself and saves each frame the editor draws, so the same job gives the same shot every time, at any pace you write into it.

Needs Godot 4 (tested on 4.8 stable, macOS, Metal), Python 3 and ffmpeg. `GODOT=<path>` names the binary if `godot` is not on the PATH.

What it is not: it does not drive the operating system's pointer, and it only presses what a job names. Say on screen or in the description that the pointer was scripted.

## Set up

1. Copy `addon/film_driver` into the project's `addons/` folder and enable it (Project Settings → Plugins, or add `res://addons/film_driver/plugin.cfg` to `[editor_plugins] enabled` in `project.godot`). It does nothing unless `FILM_JOB` is set, so it can stay enabled.
2. Open the scene once in the editor and close it, so the editor has stored the scene's view (`.godot/editor/<scene>-editstate-*.cfg`).
3. Write a job (below) and run it:

```bash
scripts/run.sh <project dir> <job.json> <scene path without res://> [x y z x_rot y_rot distance]
scripts/to_clip.sh <project dir>/out/replay/<job name> shot.mp4 [crop]
```

The six optional numbers set the editor's 3D view before it starts (`set_view.py`: focus point, pitch and yaw in radians as the editor stores them, distance), so every run looks from the same place. `run.sh` prints the driver's log lines and the frame count; the full log is `out/replay/<job name>.log`.

The editor window is captured at its own pixel size (a 2560 px wide window on a Retina screen in our runs). `to_clip.sh` scales it to 1920 wide, or cuts the window you name out of it (`1920:1080:400:150`).

## A job

A JSON list of steps, played in order. Every step that shows something saves frames, 30 to a second of film.

| Step | What it does |
|---|---|
| `{"op": "wait", "frames": 12}` | holds, saving frames (also keeps hover alive) |
| `{"op": "move", "to": [x, y], "frames": 30}` | moves the pointer to a window position, eased |
| `{"op": "move_world", "to": [x, y, z], "frames": 30}` | moves the pointer to where a scene position appears in the 3D view |
| `{"op": "down"}` / `{"op": "up"}` | left button; a move between them is a drag |
| `{"op": "click_button", "tip": "Block"}` | walks to the visible button whose tooltip starts with the text and presses it |
| `{"op": "key", "key": "Enter", "shift": false}` | a key, sent to the plugin's 3D input handler |
| `{"op": "wheel", "up": true, "steps": 2, "ctrl": false}` | wheel turns at the pointer |
| `{"op": "select", "node": "Floor"}` | selects a node of the edited scene |
| `{"op": "save"}` | saves the scene (leave it out and nothing on disk changes) |
| `{"op": "buttons"}`, `{"op": "view"}`, `{"op": "state"}`, `{"op": "blocks"}` | print what is there: toolbar buttons with tooltips, the view's rectangle and camera, the active tool, the block nodes. Use them to find positions and names while writing a job. |

Steps for Cyclops Level Builder (they call the plugin's own objects): `tool` (switch by tool id), `set` (a plugin property, e.g. `snapping_enabled`, `tool_material_path`), `tool_setting`, `brush_material`, `delete_block`. Driving another plugin: change the lookup in `driver.gd` (`cyclops_level_builder.gd`) to that plugin's main script and add the steps it needs.

Pace is the `frames` number of each move and wait. A viewer needs time to see an operation: in our film the first takes were re-recorded with about twice the frames per move, which was a change of numbers and a rerun.

## What we learned making it work

- **Hover needs the window to believe the pointer is inside.** Godot drops motion events when the OS pointer is elsewhere; the driver sends `NOTIFICATION_VP_MOUSE_ENTER` before every motion.
- **A tooltip can swallow a synthetic click on a toolbar button.** `click_button` walks the pointer there, shows the press, and fires the button's own `pressed` signal, so the plugin's handler runs as on a real click.
- **Keys reach a 3D tool only with keyboard focus,** which synthetic clicks do not give. `key` calls the plugin's `_forward_3d_gui_input` with the event.
- **The real pointer is not in the captured frames,** so `cursor.gd` draws one, with a yellow disc while the button is down.
- **Positions in scene coordinates survive a changed layout.** `move_world` unprojects through the editor camera each time, so docks can be resized without rewriting the job.
- **Check the result, not the motion.** End a job with `state` or `blocks` and read the log: a drag that missed by a grid cell still looks like a drag.

## Examples

`examples/cyclops-block-bridge.json`: selects a floor block, turns snapping on, picks the Block tool from the toolbar, drags a base rectangle on the floor and pulls it up into a block (the bridge shot of the film). `examples/cyclops-clip-doorway.json`: two cuts with the Clip tool and a delete, which leave a doorway. Node names, materials and positions in them belong to our scene; replace them with yours.

Film: "Godot 4.8 Level Design: Build 3D Levels Without Leaving the Editor" on the Marvin Builds channel (https://www.youtube.com/@MarvinBuildsAI).
