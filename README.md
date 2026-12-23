# Marvin Builds skills

Agent skills from the [Marvin Builds](https://www.youtube.com/@MarvinBuildsAI) channel: the tools behind the films, packaged so a coding agent (Claude Code, Codex and others that read `SKILL.md`) can use them.

| Skill | What it does |
|---|---|
| [render-flicker-check](skills/render-flicker-check/SKILL.md) | Measures, locates and shows flicker in rendered video from a game engine or renderer: blinking pixels per frame, the worst window, and a magnified before/after clip. |

## Install

Copy a skill's folder into your agent's skills folder, for example:

```bash
cp -R skills/render-flicker-check ~/.claude/skills/
```

Each skill lists what it needs in its `SKILL.md`.

## Licence

MIT. See [LICENSE](LICENSE).
