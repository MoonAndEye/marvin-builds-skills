# Marvin Builds skills

Agent skills from the [Marvin Builds](https://www.youtube.com/@MarvinBuildsAI) channel: the tools behind the films, packaged so a coding agent (Claude Code, Codex and others that read `SKILL.md`) can use them.

| Skill | What it does |
|---|---|
| [render-flicker-check](skills/render-flicker-check/SKILL.md) | Measures, locates and shows flicker in rendered video from a game engine or renderer: blinking pixels per frame, the worst window, and a magnified before/after clip. |
| [godot-flicker-fix](skills/godot-flicker-fix/SKILL.md) | Finds and fixes flicker in Godot Movie Maker renders: a scene scanner, the settings to change, recording with frame blending, and a demo scene. Uses render-flicker-check to prove it. |
| [godot-editor-film-driver](skills/godot-editor-film-driver/SKILL.md) | Records the Godot 4 editor being operated with no hand on the mouse: an addon replays a JSON job of pointer moves, drags, toolbar presses and keys on the real editor and saves every frame. Tested with Cyclops Level Builder. |

## Install

Copy the skill folders you want into your agent's skills folder, for example:

```bash
cp -R skills/render-flicker-check skills/godot-flicker-fix ~/.claude/skills/
```

Each skill lists what it needs in its `SKILL.md`.

## Licence

MIT. See [LICENSE](LICENSE).

Free to use, change and share. If these skills help you make something, a mention would be lovely: "Marvin Builds", a link to this repo, or just a word that you used it. It's a request, not a requirement.
