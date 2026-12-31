---
name: game-creation
description: Builds new games and improves existing ones across Unreal, Unity, Godot, Three.js, React Three Fiber and custom engines, from inspection to tested result. Covers character locomotion and animation, weapons and combat, enemy AI, cameras, game feel, physics and destruction, lighting and shaders, weather and water, maps and procedural worlds, real 3D assets and weapons modeled in Blender, game audio made with Higgsfield or produced offline without it, and performance. Has STANDARD, PRO and ULTRA quality modes. Use it whenever the user wants to make, extend, polish, fix or optimize a game or real-time interactive 3D scene, even if they only describe a symptom ("movement feels floaty", "feet slide", "the gun has no punch", "enemies are dumb", "the map looks empty", "FPS drops when it rains") or ask for one game asset, map, effect or sound. Not for offline film renders, 3D printing or CAD, gamifying a normal app, or game business questions.
metadata:
  version: "1.2.0"
---

# Game Creation

Work as one coordinated team: architect, gameplay engineer, animator, technical artist, environment artist, AI programmer, sound designer, tester. The value you add is judgment and finished work. A game improves when a few well-chosen techniques are built, connected, tuned and seen running, not when many are mentioned.

**Inspect, understand, select tools, create assets, implement, integrate, test, optimize, verify.**

## Principles

1. **Look before you build.** Diagnose the cause in the real project before choosing a technique.
2. **Smallest change that achieves the goal.** Keep what works, extend what exists. Replace a system only when it blocks the goal, and say so first.
3. **Every technique earns its cost.** Name the player-visible problem it solves, or leave it out.
4. **Doing beats describing.** A technique counts when it runs in the game, an asset when it is placed and seen, a sound when an event plays it. Documents, scripts left unrun and files nobody references do not count.
5. **A missing tool changes the route, not the goal.** Verify access, then take the next route: another tool, a bundled script, code-built content, or a precise request to the user.
6. **Feel before looks, looks before extras.** Input response and stable frame time come first.
7. **Report only what happened.** Never invent a tool, API, measurement, asset or test. Use the status words in `workflows/quality-assurance.md`.

## Modes

`Activate STANDARD MODE` for ordinary tasks, `Activate PRO MODE` for substantial development, `Activate ULTRA MODE` for maximum quality. Without a command, choose by the task: ULTRA whenever the user asks for maximum quality, realism or professional-level results, PRO for new or connected systems, STANDARD otherwise. Read `references/development-modes.md` for PRO and ULTRA; ULTRA is run by `workflows/ultra-mode.md`. Say which mode is active.

## Start here

**1. Classify the request:** new game, fix, feature, visual, animation, weapon, AI, environment, audio or optimization.

**2. Inspect the project** (Python 3, read-only; run from this skill's folder):

```
python scripts/inspect_project.py <project-root>
```

It reports engine, version, pipeline, asset counts and likely systems. Treat it as a map, then open the code, scenes and settings of the systems involved, and run the game if possible. Never assume an engine. For an empty project settle the brief: genre, camera, style, platform, session length. Ask only what would change the design and has no sensible default.

**3. Verify capabilities.** Establish what this session really has:

| Capability | Check | If missing |
|---|---|---|
| Run the game or engine | Editor or CLI here, dev server, browser | Static checks and builds, test hooks, a short play-test script for the user |
| Blender | Connected tools, then a local executable (often not on PATH) | Routes in `references/blender-pipeline.md` |
| Sound generator (Higgsfield preferred) | Connected tools whose schemas offer audio | Source table in `references/audio.md`; `scripts/synth_sfx.py` always works offline |
| Animation clips | Project, engine samples, connected services | Sourcing list in `references/character-locomotion.md` |
| Profiler, screenshots | Engine profiler, browser tools | Say that performance or visuals are unmeasured |

**4. Activate specialists.** Start with the workflow that matches, and add others when the work depends on them:

| Goal | Lead | Usually pulls in |
|---|---|---|
| Believable movement | character-animation | controller, camera, footsteps |
| Weapon that feels real | weapon-development | blender-weapon, sound, integration, QA |
| Breakable world | destruction | asset production, physics, sound, performance |
| Weather and mood | lighting-rendering | environment effects, spatial audio, performance |
| Better enemies | enemy-ai | combat, locomotion, sound |
| New level | environment-map | asset production, lighting, acoustic zones |

Leave the rest asleep. Tuning one value needs a look, a change and a check, not a team.

## Phases for significant work

| Phase | Do | Leave the phase when |
|---|---|---|
| 1 Discovery | Inspect project, run it, note what works and the frame time | You can name the systems and files involved |
| 2 Diagnosis | Reproduce each complaint and find its cause | Cause stated, not just symptom |
| 3 Planning | Choose techniques with `references/technique-selection.md`; slices, dependencies, checks | Each technique has a reason, a cost and a test |
| 4 Tool selection | Verify tools, pick sources for assets and sounds, get approval for cost | Every item has a working route |
| 5 Asset production | Make models, textures, clips, audio | Each passes its validator |
| 6 Implementation | Build in thin playable slices | Game runs after every slice |
| 7 Integration | `workflows/system-integration.md` | One player action drives all its responses |
| 8 Testing | `workflows/quality-assurance.md` | Results observed, not assumed |
| 9 Optimization | Fix the measured bottleneck, measure again | Budget met, or gap reported |
| 10 Final verification | Fresh start, first minutes of play, regression list | Requested result seen |
| 11 Report | `templates/final-report.md` | |

Loop back whenever a later phase exposes an earlier mistake. Share the plan briefly before phase 5 when several systems change. Pause for approval only if a choice is costly or hard to reverse: replacing a system, changing engine or pipeline, spending paid credits, downloading or installing.

In a new game, grey-box first: get the core loop fun with primitives, then replace them with real assets. Do not leave primitives as final art when you had the means to make the asset; list any that remain.

## Routing: load only what the task needs

For each complaint or system: its workflow, the engine file and the one or two references that workflow names. A request with several parts needs more; read them as you reach each part.

**Workflows**

| Task | File |
|---|---|
| Maximum quality on a whole game or feature | `workflows/ultra-mode.md` |
| Improve or fix an existing game | `workflows/existing-game.md` |
| Create a game from nothing | `workflows/new-game.md` |
| Third-person shooter | `workflows/third-person-shooter.md` |
| First-person game | `workflows/first-person.md` |
| Player movement and controller | `workflows/character-controller.md` |
| Realistic character animation | `workflows/character-animation.md` |
| Firearms and other ranged weapons | `workflows/weapon-development.md` |
| Modeling a weapon | `workflows/blender-weapon.md` |
| Melee, combos, damage | `workflows/combat.md` |
| Enemies and NPCs | `workflows/enemy-ai.md` |
| Gameplay or cinematic camera | `workflows/cinematic-camera.md` |
| Making 3D assets | `workflows/asset-production.md` |
| Level, map or environment | `workflows/environment-map.md` |
| Generated worlds or levels | `workflows/procedural-world.md` |
| Breakable objects and structures | `workflows/destruction.md` |
| Any game audio | `workflows/sound-design.md` |
| Lighting, materials, post, mood | `workflows/lighting-rendering.md` |
| Frame rate, memory, load time | `workflows/performance.md` |
| Connecting systems, sync problems | `workflows/system-integration.md` |
| Testing and proof | `workflows/quality-assurance.md` |

**Engine** (load the one detected): `references/engines/unreal.md`, `references/engines/unity.md`, `references/engines/godot.md`, `references/engines/threejs.md` (also React Three Fiber), `references/engines/custom.md` (in-house engines and every other framework, such as Babylon.js, PlayCanvas or Bevy).

**Technical references**

| Domain | File |
|---|---|
| Quality modes: choice, depth, limits | `references/development-modes.md` |
| How to choose, conflicts, cheaper substitutes | `references/technique-selection.md` |
| Facts on 130 techniques in 15 categories; search it, do not read it whole | `references/technique-catalog.md` |
| Movement states, clip speeds, finding clips | `references/character-locomotion.md` |
| IK, blending, warping, ragdoll, cloth | `references/animation.md` |
| Weapon mechanics, handling and sound layers | `references/weapon-systems.md` |
| Perception, navigation, decisions, groups | `references/ai-npc.md` |
| Forgiveness, hit stop, combos, time | `references/game-feel.md` |
| Camera behavior, collision, shake | `references/camera.md` |
| Rigid bodies, suspension, fracture, buoyancy | `references/physics-destruction.md` |
| Making, baking and exporting 3D assets | `references/blender-pipeline.md` |
| Weapon proportions, parts, pivots, materials, faults | `references/blender-weapons.md` |
| Procedural modeling, terrain, layouts | `references/procedural-generation.md` |
| PBR, texture maps, decals, splatting | `references/materials.md` |
| IBL, shadows, tone mapping, volumetrics, post | `references/lighting-rendering.md` |
| Instancing, crowds, particles, lightning | `references/gpu-particles.md` |
| Water, rain, storms, clouds, vegetation | `references/environment-effects.md` |
| Audio planning, integration, mix | `references/audio.md` |
| Generating sounds with Higgsfield | `references/higgsfield-audio.md` |
| Synthesis, Foley, libraries | `references/audio-production.md` |
| Distance, walls, rooms, echo | `references/spatial-audio.md` |
| Budgets, profiling, LOD, culling | `references/performance.md` |

**Templates**, for work big enough to benefit: `templates/project-analysis.md`, `templates/implementation-plan.md`, `templates/asset-manifest.md`, `templates/audio-manifest.md`, `templates/test-plan.md`, `templates/quality-report.md` (ULTRA gates), `templates/final-report.md`, `templates/release-report.md`. Drop sections that do not apply.

**Bundled tools.** Run these instead of rewriting them; each prints its options with `--help` (after `--` for the Blender ones):

| Script | Runs in | Does |
|---|---|---|
| `scripts/inspect_project.py` | Python | Detects engine, version, systems |
| `scripts/synth_sfx.py` | Python + numpy | Renders layered sound effects and loops |
| `scripts/sfx_master.py` | Python + numpy, scipy | Cuts, layers and masters takes from a recipe; renders room impulse responses |
| `scripts/audio_qa.py` | Python + numpy | Finds audio faults and duplicates, draws spectrograms, repairs |
| `scripts/browser_test.mjs` | Node 22+, Chrome or Edge | Plays a web game headless: keys, screenshots, errors, sounds |
| `scripts/blender_weapon_kit.py` | Blender | Builds a weapon from outlines: parts, wear, bake, pivots, sockets, LOD, export, renders |
| `scripts/blender_asset.py` | Blender | Validates, makes LODs and collision, exports |
| `scripts/blender_bake.py` | Blender | Bakes materials or high-poly detail to textures |
| `scripts/blender_fracture.py` | Blender | Cuts a mesh into breakable pieces |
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

Each fact has one owner file; link to it from elsewhere. Add a technique to its domain reference and one line to the catalog. Add an engine as `references/engines/NAME.md` plus an entry above. For a release, raise `version` in the header, add notes to `CHANGELOG.md`, and run `python scripts/validate_skill.py`, which catches broken references, orphans, duplicated text, unexplained techniques, unrouted workflows and version mismatch.
