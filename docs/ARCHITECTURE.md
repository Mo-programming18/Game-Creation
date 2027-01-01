# Architecture of the Skill

## Layers

| Layer | Folder | Holds | Changes when |
|---|---|---|---|
| Entry | `SKILL.md` | Principles, life cycle, routing tables, tool list | A module is added |
| Workflows | `workflows/` | The order of steps for one kind of task, and its checks | The way of working improves |
| References | `references/` | Facts, numbers, recipes for one domain; `references/engines/` for one engine | Knowledge or an engine changes |
| Tools | `scripts/` | Work that must come out the same every time | A step is done by hand twice |
| Templates | `templates/` | Records that pass between people, sessions or roles | A field is missed in practice |
| Release documents | `docs/` | This file, migration, validation | Each major version |

Only the entry is always loaded. It leads to one workflow; the references that the workflow names are opened when their step is reached, not before. That keeps the cost of a small request small, whatever the size of the library.

## Flow of a job

1. `scripts/inspect_project.py` says what the project is; `scripts/capabilities.py` says what this machine can do.
2. The mode sets the depth, the role table in `references/agents.md` sets who works.
3. `scripts/ledger.py` holds requirement, task, test and evidence for larger jobs.
4. Tools make and check: the Blender scripts and `scripts/glb_check.py` for assets, `scripts/sfx_master.py` and `scripts/audio_qa.py` for sound, `scripts/browser_test.mjs` for play, `scripts/perf_compare.py` for speed.
5. Status words in `workflows/quality-assurance.md` decide what the report may claim.

## Decisions

- **Roles are described, not faked.** Whether a role becomes a real subagent depends on the session. The handoff record is the same both ways.
- **Gates run on the exported file and the running game,** not on the source, because that is where assets fail.
- **A tool refuses rather than warns** when a claim lacks proof: exit code 1 stops the next step.
- **Standard library first.** Only the audio and character tools need numpy or scipy (`scripts/glb_lib.py` is the shared GLB reader of the latter); Blender tools use what Blender ships.
- **Documents are tested.** `scripts/self_test.py` cuts the Python recipes out of the Blender references and runs them.

## Extending

- *Domain:* a new reference with a clear owner topic, a row in the routing table, its techniques in the catalog. Check first that no existing file owns the topic.
- *Engine:* `references/engines/NAME.md`, a line in the entry, detection in `scripts/inspect_project.py`.
- *Tool:* read-only by default, `--help`, exit code 1 on failure, a case with a known answer in `scripts/self_test.py`.
- *Role:* only when its output is checked differently from every existing one.
