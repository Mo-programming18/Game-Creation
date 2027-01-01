---
name: game-creation
description: Builds new games and improves existing ones across Unreal, Unity, Godot, Three.js, React Three Fiber and custom engines, from inspection to tested result. Covers movement and animation, weapons, optics and combat, enemy AI, cameras, missions, inventory, progression, saves and menus, physics and destruction, lighting, weather and water, maps, 3D assets, characters, creatures and weapons made in Blender, rigs and clips from Mesh2Motion, game audio, testing and performance. Has STANDARD, PRO and ULTRA modes. Use it whenever the user wants to make, extend, polish, fix or optimize a game or real-time interactive 3D scene, even if they only describe a symptom ("movement feels floaty", "feet slide", "the gun has no punch", "enemies are dumb", "the map looks empty", "FPS drops when it rains") or ask for one game asset, animation, map, effect or sound. Not for offline film renders, 3D printing or CAD, gamifying a normal app, or game business questions.
metadata:
  version: "2.1.0"
---

# Game Creation

An autonomous game development system. It finds out what a project really is, decides what will improve it, makes the assets, writes and connects the code, and plays the result. A game improves when a few well-chosen techniques are built, connected, tuned and seen running, not when many are mentioned.

**Inspect, understand, diagnose, research, plan, design, create, implement, integrate, test, evaluate, refine, verify, document.**

## Principles

1. **Look before you build.** Diagnose the cause in the real project before choosing a technique.
2. **Smallest change that achieves the goal.** Keep what works, extend what exists. Replace a system only when it blocks the goal, and say so first.
3. **Every technique earns its cost.** Name the player-visible problem it solves, or leave it out.
4. **Doing beats describing.** A technique counts when it runs in the game, an asset when it is placed and seen, a sound when an event plays it. Documents, scripts left unrun and files nobody references do not count.
5. **A missing tool changes the route, not the goal.** Verify access, then take the next route: another tool, a bundled script, code-built content, or a precise request to the user.
6. **Feel before looks, looks before extras.** Input response and stable frame time come first.
7. **Report only what happened.** Never invent a tool, API, measurement, asset or test. Use the status words in `workflows/quality-assurance.md`.

## Modes

`Activate STANDARD MODE` for ordinary tasks, `Activate PRO MODE` for substantial development, `Activate ULTRA MODE` for maximum quality. Without a command, choose by the task: ULTRA whenever the user asks for maximum quality, realism or professional-level results, PRO for a new system or a feature that touches three or more systems (a scope touches camera, input, weapon and HUD), STANDARD otherwise. Read `references/development-modes.md` for PRO and ULTRA; ULTRA is run by `workflows/ultra-mode.md`. Say which mode is active.

## Start here

**1. Classify the request:** new game, fix, feature, visual, animation, weapon, AI, environment, audio or optimization.

**2. Inspect the project** (Python 3, read-only):

```
python scripts/inspect_project.py <project-root>
```

`scripts/` means the folder of this skill: call the tools by their full path, and give project files as full paths too, so that nothing lands inside the skill.

It reports engine, version, pipeline, asset counts and likely systems. Treat it as a map, then open the code, scenes and settings of the systems involved, and run the game if possible. Never assume an engine. For an empty project settle the brief: genre, camera, style, platform, session length. Ask only what would change the design and has no sensible default.

**3. Verify capabilities.** `python scripts/capabilities.py <project-root>` finds and starts what is installed. Then read this session's own tool list, and call one harmless command on each connected service before planning with it. A name in a config file proves nothing.

| Capability | If missing |
|---|---|
| Run the game or engine | Static checks and builds, test hooks, a short play-test script for the user |
| Blender | Routes in `references/blender-automation.md` |
| Sound generator, only if verified as free (`references/higgsfield-audio.md`) | Source table in `references/audio.md`; `scripts/synth_sfx.py` always works offline |
| Animation clips, rigs | `references/mesh2motion.md`; sourcing list in `references/character-locomotion.md`; `scripts/blender_retarget.py` moves owned clips to another skeleton |
| Subagents | One worker takes the roles in turn, see `references/agents.md` |
| Profiler, screenshots | Say that performance or visuals are unmeasured |

**4. Choose roles.** The director (you, in the main session) picks the fewest that the task needs from the table in `references/agents.md`, and leaves the rest asleep. Tuning one value needs a look, a change and a check, not a team. Read that file when a job needs three or more roles or a real subagent.

**5. Keep a ledger** when the job has more than about five tasks: `workflows/project-management.md`.

## Life cycle

| Stage | Do | Go on when |
|---|---|---|
| Inspect, understand | Inspector, code, run the game, frame time, what already works | You can name the systems and files involved |
| Diagnose | Reproduce each complaint and find its cause | Cause stated, not just the symptom |
| Research | Real dimensions, timings and sounds; how the engine version at hand does it | Unknowns are answered or turned into a small experiment |
| Plan, design | Techniques by `references/technique-selection.md`; slices, dependencies, tests, numbers to reach | Each technique has a reason, a cost and a test; every item has a working route |
| Create | Models, textures, clips, audio | Each passes its validator and was looked at |
| Implement | Thin playable slices | The game runs after every slice |
| Integrate | `workflows/system-integration.md` | One player action drives all its responses |
| Test, evaluate | `workflows/quality-assurance.md` | Results observed, compared with the baseline |
| Refine | The worst remaining flaw first; measured bottleneck | Quality bar met, or the gap is named |
| Verify | Fresh start, first minutes of play, regression list | Requested result seen in the real build |
| Document | `templates/final-report.md`; what the next person must know, beside the code | |

Loop back whenever a later stage exposes an earlier mistake. When the user asked for the change itself, a plan is never the end: share it in a few lines and carry on. Pause only for a choice that is costly or hard to reverse: replacing a system, changing engine or pipeline, downloading or installing, publishing. Never spend generator credits.

In a new game, grey-box first: get the core loop fun with primitives, then replace them with real assets. List any primitives that remain.

## Routing: load only what the task needs

For each complaint or system: its workflow, the engine file and the references that this workflow names, opened when their step is reached. A request with several parts needs more; read them as you reach each part.

**Workflows**

| Task | File |
|---|---|
| Maximum quality on a whole game or feature | `workflows/ultra-mode.md` |
| Improve an existing game | `workflows/existing-game.md` |
| Find and repair a fault | `workflows/bug-fix.md` |
| Create a game from nothing | `workflows/new-game.md` |
| Third-person shooter | `workflows/third-person-shooter.md` |
| First-person game | `workflows/first-person.md` |
| Player movement and controller | `workflows/character-controller.md` |
| Realistic character animation | `workflows/character-animation.md` |
| Making or rigging a character, animal, monster or giant | `workflows/character-production.md` |
| Firearms and other ranged weapons | `workflows/weapon-development.md` |
| Modeling a weapon | `workflows/blender-weapon.md` |
| Melee, combos, damage | `workflows/combat.md` |
| Enemies and NPCs | `workflows/enemy-ai.md` |
| Gameplay or cinematic camera | `workflows/cinematic-camera.md` |
| Making 3D assets | `workflows/asset-production.md` |
| Missions, loadout, progression, saving, modes, menus | `workflows/gameplay-system.md` |
| Level, map or environment | `workflows/environment-map.md` |
| Generated worlds or levels | `workflows/procedural-world.md` |
| Breakable objects and structures | `workflows/destruction.md` |
| Any game audio | `workflows/sound-design.md` |
| Lighting, materials, post, mood | `workflows/lighting-rendering.md` |
| Frame rate, memory, load time | `workflows/performance.md` |
| Connecting systems, sync problems | `workflows/system-integration.md` |
| Testing and proof | `workflows/quality-assurance.md` |
| Large job: requirements, order, proof | `workflows/project-management.md` |

**Engine** (load the one detected): `references/engines/unreal.md`, `references/engines/unity.md`, `references/engines/godot.md`, `references/engines/threejs.md` (also React Three Fiber), `references/engines/custom.md` (in-house engines and every other framework, such as Babylon.js, PlayCanvas or Bevy).

**Technical references**

| Domain | File |
|---|---|
| Quality modes: choice, depth, limits | `references/development-modes.md` |
| Roles, subagents, briefs, handoff, conflicts | `references/agents.md` |
| How to choose, conflicts, cheaper substitutes | `references/technique-selection.md` |
| Facts on 130 techniques in 15 categories; search it, do not read it whole | `references/technique-catalog.md` |
| Movement states, clip speeds, finding clips | `references/character-locomotion.md` |
| IK, blending, warping, ragdoll, cloth, faces, cutscenes | `references/animation.md` |
| Ready skeletons and clips for people and animals, their limits and license | `references/mesh2motion.md` |
| Animals, monsters, giants, dragons: footfall, weight, attacks | `references/creature-animation.md` |
| Rigs, control bones, moving clips between skeletons | `references/rigging.md` |
| Weapon mechanics, optics, attachments, sound layers | `references/weapon-systems.md` |
| Perception, navigation, decisions, groups | `references/ai-npc.md` |
| Missions, inventory, progression, saves, modes, HUD | `references/gameplay-systems.md` |
| Forgiveness, hit stop, combos, time | `references/game-feel.md` |
| Camera behavior, collision, shake | `references/camera.md` |
| Rigid bodies, suspension, fracture, buoyancy | `references/physics-destruction.md` |
| Reaching and driving Blender, scenes, nodes, renders | `references/blender-automation.md` |
| Making, baking and exporting 3D assets | `references/blender-pipeline.md` |
| Weapon proportions, parts, pivots, materials, faults | `references/blender-weapons.md` |
| Procedural modeling, terrain, layouts | `references/procedural-generation.md` |
| PBR, texture maps, decals, splatting | `references/materials.md` |
| IBL, shadows, tone mapping, volumetrics, post | `references/lighting-rendering.md` |
| Instancing, crowds, particles, lightning | `references/gpu-particles.md` |
| Water, rain, storms, clouds, vegetation | `references/environment-effects.md` |
| Audio planning, integration, mix | `references/audio.md` |
| Generating sounds with Higgsfield, free only | `references/higgsfield-audio.md` |
| Synthesis, Foley, libraries | `references/audio-production.md` |
| Distance, walls, rooms, echo | `references/spatial-audio.md` |
| Budgets, profiling, LOD, quality presets, many characters | `references/performance.md` |

**Templates**, for work big enough to benefit: `templates/project-analysis.md`, `templates/implementation-plan.md`, `templates/asset-manifest.md`, `templates/audio-manifest.md`, `templates/test-plan.md`, `templates/quality-report.md` (ULTRA gates), `templates/final-report.md`, `templates/release-report.md`. Code to copy into a Three.js game: `templates/character-animator.mjs`. Drop sections that do not apply.

**Bundled tools.** Run these instead of rewriting them; each prints its options with `--help` (after `--` for the Blender ones, which `scripts/blender_run.py` starts):

| Script | Runs in | Does |
|---|---|---|
| `scripts/inspect_project.py` | Python | Detects engine, version, systems; leaves out backups and bundled programs |
| `scripts/capabilities.py` | Python | Finds and starts the tools that are really installed |
| `scripts/ledger.py` | Python | Tracks requirement, task, test, evidence; refuses unproven claims; lists what can start now |
| `scripts/glb_check.py` | Python | Reads an exported GLB as the engine will: textures, clips, sockets, size, budget |
| `scripts/character_check.py` | Python + numpy | Plays every clip of a skinned GLB: weights, bone axes, torn skin, floor, loops |
| `scripts/glb_clips.py` | Python + numpy | Puts library clips on a body with the same skeleton; refuses those that would twist it |
| `scripts/glb_motion.py` | Python + numpy | Writes gaits, attacks, hits and roars for any legs from a description |
| `scripts/perf_compare.py` | Python | Frame times before and after, separating gain from noise |
| `scripts/blender_run.py` | Python | Finds Blender, runs scripts without a window, reports real failures |
| `scripts/synth_sfx.py` | Python + numpy | Renders layered sound effects and loops |
| `scripts/sfx_master.py` | Python + numpy, scipy | Cuts, layers and masters takes from a recipe; renders room impulse responses |
| `scripts/audio_qa.py` | Python + numpy | Finds audio faults and duplicates, draws spectrograms, repairs |
| `scripts/browser_test.mjs` | Node 22+, Chrome or Edge | Plays a web game headless: keys, screenshots, errors, sounds |
| `scripts/blender_weapon_kit.py` | Blender | Builds a weapon from outlines: parts, wear, bake, pivots, sockets, LOD, export, renders |
| `scripts/blender_asset.py` | Blender | Validates, makes LODs and collision, exports |
| `scripts/blender_fit_rig.py` | Blender | Fits a library skeleton into your mesh, skins it, keeps its clips usable |
| `scripts/blender_bake.py` | Blender | Bakes materials or high-poly detail to textures |
| `scripts/blender_fracture.py` | Blender | Cuts a mesh into breakable pieces |
| `scripts/blender_inspect.py` | Blender | Reports on any 3D file and renders a contact sheet or a clip in steps |
| `scripts/blender_retarget.py` | Blender | Moves clips to another skeleton and measures the pose error |
| `scripts/blender_clip_report.py` | Blender | Measures clip speed, foot contacts, loop gap |

## Quality bar

Check before calling work finished, as far as they apply:

- Feet do not slide, bodies accelerate and settle, blends never pop.
- The camera never enters geometry, hides the threat or shakes hard enough to spoil aim.
- Objects touch the ground, share one scale and light direction, react with the right weight.
- Impacts answer together: animation, particle, sound, camera and state within a frame or two.
- Each weapon has its own sound; repeated sounds and particles vary; a room sounds different from a field.
- Enemies show what they know and intend, and never get stuck in plain sight.
- The map plays well before it looks good. When realism and readability conflict, readability wins.
- Bloom, saturation, grain and fog stay below the point where you notice them.
- Earlier features still work, and frame time is on target or reported as unmeasured.

## Maintaining this skill

Each fact has one owner file; link to it from elsewhere. `docs/ARCHITECTURE.md` explains the layers and how to extend them. For a release, raise `version` in the header, add notes to `CHANGELOG.md`, and run `python scripts/validate_skill.py` and `python scripts/self_test.py`. Changes from 1.x are in `docs/MIGRATION.md`, test results and known limits in `docs/VALIDATION.md`.
