# Migration from 1.2.0 to 2.0.0

All commands, file names and scripts of 1.2.0 still work. Nothing has to be changed in a project.

## Assessment of 1.2.0

**Strong:** domain references with concrete numbers, one owner per fact, a weapon kit and audio tools that produce finished assets, honest status words, a validator.

**Weak, as found by using it on a real project:**

| Weakness | Evidence |
|---|---|
| The inspector took backups and bundled programs for the project | Eight "projects" and 9,823 files reported where one project with 1,277 files is live |
| Capabilities were a list of things to check by hand | Blender, not on PATH, had to be searched for in every session |
| A "team" was named without duties, briefs or handoffs | No rule for when to start a subagent, or for two that touch one file |
| Assets were checked before export only | A dropped socket or a texture that never left Blender appeared first in the game |
| No route for moving clips between skeletons | Named as a source of clips, without a method |
| No module for missions, saves, loadout, menus, or for repairing faults | Those requests fell back on general advice |
| Speed was compared by eye | Single runs at 60 Hz cannot show a change |
| Requirements, tests and proof were not linked | Nothing noticed a requirement that no task covered |

## What happened to each part

| | Part | Why |
|---|---|---|
| Retained | Every domain reference and workflow, engine files, catalog of 130 techniques, weapon kit, bake, fracture, asset, audio and browser tools, mode commands, status words | They work and are measured |
| Redesigned | `SKILL.md`: life cycle with exit conditions, role choice, capability check by script | Eleven phases and the slogan at the top said the same thing twice |
| Redesigned | `scripts/inspect_project.py` | Leaves out copies; `--all` brings the old behavior back |
| Redesigned | ULTRA | Ledger, separate roles, an independent look before the last measurement |
| Replaced | Chapter on finding Blender in `references/blender-pipeline.md` | Moved to `references/blender-automation.md`, with connected tools, script rules and tested recipes |
| Replaced | The table of leads per goal in `SKILL.md` | By the fuller one in `references/agents.md` |
| Removed | The manual list of places where Blender may be installed | The script searches them |
| Added | `references/agents.md`, `references/rigging.md`, `references/gameplay-systems.md` | Gaps above |
| Added | `workflows/gameplay-system.md`, `workflows/bug-fix.md`, `workflows/project-management.md` | Gaps above |
| Added | Eight tools: capabilities, ledger, glb_check, perf_compare, blender_run, blender_inspect, blender_retarget, self_test | Turn advice into checks |
| Added | Chapters on optics in third person, attachments, suppression, investigation, flanking, slides and dodges, faces and cutscenes, streaming, day cycle, connected systems | Missing knowledge |

## Differences to know

- `inspect_project.py` skips folders named backup, release, old, archive or out. If your live project is in one, point to it directly or use `--all`.
- Large jobs are expected to keep a ledger. Small ones are not.
