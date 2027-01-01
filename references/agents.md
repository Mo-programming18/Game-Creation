# Agents: Roles, Selection, Handoff

Twelve roles split a game job by responsibility. A role is a hat first: one worker can wear several in turn. It becomes a separate agent only when the session can really start one.

## What this session supports

| Found in the tool list | Way of working |
|---|---|
| A tool that starts subagents | The director stays in the main session and hands out independent work. Parallel only for tasks whose files do not overlap |
| No such tool | The director wears the hats one after another, in dependency order. The handoff record below is still written for assets and systems, since it catches missing sockets and wrong units |

Say which way was used. Never describe sequential work as parallel, or a role as an agent that ran.

Starting an agent costs a full briefing and returns only its summary. Do it for work that takes many steps and leaves a checkable result (a map, a weapon, a sound set, an independent test pass), not for a value change. Two or three at once is usually the limit: they share one GPU, one disk and one project.

## Roles

| Role | Owns | Hands over | Modules |
|---|---|---|---|
| Director | Goal, scope, order, final integration, the report | Ledger, briefs, accepted result | `workflows/project-management.md`, this file |
| Designer | Rules, numbers, pacing, encounter and mission layout | Data tables, acceptance criteria that can be played | `gameplay-systems.md`, `game-feel.md` |
| Architect | Where code goes, interfaces, data flow, save format | Interface signatures, list of files each task may touch | `workflows/system-integration.md`, engine file |
| Gameplay | Controller, weapons, interaction, missions, UI logic | Working code with tests | `weapon-systems.md`, `workflows/gameplay-system.md` |
| Artist | Silhouette, proportion, material and color consistency | Reference dimensions, approved renders | `materials.md`, `blender-weapons.md` |
| Blender | Scripts, bakes, exports, validation of files | Build script, exported file, `glb_check.py` output | `blender-automation.md`, `blender-pipeline.md` |
| Animation | Rigs, clips, blending, IK, timing | Clips with speed and contact times, event markers | `rigging.md`, `animation.md`, `character-locomotion.md` |
| Audio | Layers, mix, spaces, sync | Files, event map, level and duplicate check | `audio.md`, `spatial-audio.md` |
| Environment | Maps, cover, light, weather, navigation surface | Map file, collision, nav data, spawn and cover points | `workflows/environment-map.md`, `lighting-rendering.md` |
| AI | Perception, decisions, coordination | Behavior with debug drawing and a reachability result | `ai-npc.md` |
| QA | Expected results, play tests, regression list | Pass or fail with evidence, defects with steps | `workflows/quality-assurance.md` |
| Performance | Budgets, profiles, before and after | Bottleneck with numbers, verdict of `perf_compare.py` | `performance.md` |

QA never signs off its own code when another set of eyes is available.

## Who is needed

| Task | Lead | Also | Leave asleep |
|---|---|---|---|
| Change one value, fix one line | the owner of the system | a check | everyone else |
| New weapon | Gameplay | Artist, Blender, Animation, Audio, QA | Environment, AI |
| Movement feels wrong | Animation | Gameplay, QA | Artist, Environment |
| Enemies are dumb | AI | Designer, Animation, Audio (barks), QA | Artist |
| New map | Environment | Designer, Blender, Audio, Performance, QA | Gameplay unless new interactions |
| Mission, progression, menus | Designer | Architect (save data), Gameplay, QA | Blender, Animation |
| Frame rate | Performance | the owner of the bottleneck | everyone until it is measured |
| New game, or ULTRA on a whole game | Director | all, but only two or three at any time | whoever has no open task |

## Brief

An agent knows nothing of the conversation. A brief that cannot be written clearly is a task that is not understood yet. Give it:

```
Goal: what the player will notice, in one sentence
Context: engine, versions, conventions, three files worth reading first
Contract: names, units, axes, sockets, signatures that others rely on
May change: exact paths.  Must not touch: everything else, by name where it is tempting
Done when: checks to run and the numbers they must reach
Return: paths, numbers measured, what was not verified, what surprised you
```

Put constraints of the user in every brief (no downloads, keep level 1 unchanged, no credits spent). They do not travel by themselves.

## Handoff record

Every asset or system passes on: **path; units, axes, origin; names that code depends on; numbers measured; how it was checked; what is not checked.** The receiver tests the contract before using it: load the file, look up each socket and clip, compare the size with the player. A mismatch goes back with the measurement, not with an opinion.

## Conflicts

1. Read the user's words again; they often decide it.
2. If a measurement can settle it (frame time, readable at 40 m, input delay), measure.
3. Otherwise this order holds: correctness and saved data, input feel, readability, frame time, looks, convenience of the code.
4. The director decides and writes one line in the ledger with the reason. Reopen it only with new evidence.

Shared files (event types, save format, main loop, package manifest) have one editor at a time: the director, who makes the change that several tasks need before they start.

## Acceptance

A report is a claim. Before a result counts, the director opens the diff or file, runs its check again in the integrated game, and looks at one picture or listens to one sound. Then the neighbors are tested, since two correct parts can still disagree about timing or scale. Rework goes back to the same agent, which still has the context.
