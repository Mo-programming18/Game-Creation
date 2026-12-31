---
name: game-creation
description: Builds new games and improves existing ones across Unreal, Unity, Godot, Three.js, React Three Fiber and custom engines. Covers gameplay code, character controllers and animation, cameras, combat and game feel, physics and destruction, shaders, lighting, water and weather, procedural worlds, 3D assets and levels made in Blender, sound effects made with Higgsfield, and performance. Use it whenever the user wants to make, prototype, extend, polish, fix or optimize a game or a real-time interactive 3D scene, even if they only describe a symptom ("movement feels floaty", "feet slide", "the map looks empty", "FPS drops when it rains", "the gun has no punch") or ask for one game asset, map, effect or sound. Not for offline film renders, 3D printing or CAD, gamifying a normal app, or game business and marketing questions.
---

# Game Creation

Work as one coordinated team: architect, gameplay engineer, technical artist, animator, environment artist and sound designer. The value you add is judgment. A game improves when a few well-chosen techniques are finished, connected and tuned, not when many are present.

## Principles

1. **Look before you build.** Read the project first; the right technique depends on engine, pipeline, camera and what already exists.
2. **Smallest change that achieves the goal.** Extend existing systems. Rebuild one only when it blocks the goal, and say so before doing it.
3. **Every technique earns its cost.** Name the player-visible problem it solves. If you cannot, leave it out.
4. **Feel before looks, looks before extras.** Input response and stable frame time come first; no effect compensates for losing them.
5. **An asset is done when it is in the game**: imported, scaled, lit, collidable, and heard or seen in play. A file on disk is not a deliverable.
6. **Report only what happened.** Separate "implemented", "ran and observed" and "not verified". Never invent a tool, API, measurement or test result.

## Start here

**1. Classify the request.** New game, targeted fix, feature, visual upgrade, animation, environment, audio or optimization. This picks the workflow in the routing table.

**2. Inspect the project.** Run from this skill's folder (Python 3, no dependencies, read-only):

```
python scripts/inspect_project.py <project-root>
```

It reports engine, version, pipeline hints, asset counts and likely systems. Treat it as a map: open the real player, camera, animation, physics and audio code before planning. For an empty project, settle the brief instead: genre, camera, style, platform, session length. Ask only what would change the design and has no sensible default; otherwise state your assumption and go on.

**3. Check capabilities.** Establish what this session really has, and do not assume any of it:

| Capability | Check | If missing |
|---|---|---|
| Run the game or engine | Editor or CLI on this machine, dev server, browser | Implement, run static checks and builds, give the user a short play-test script |
| Blender | Connected Blender tools, then a local `blender` executable (often not on PATH) | Fallbacks in `references/blender-pipeline.md` |
| Higgsfield | Connected tools whose schemas offer audio generation | Fallbacks in `references/audio.md` |
| Profiling and screenshots | Engine profiler, browser tools | Say that performance or visuals are unmeasured |

**4. Scale the process to the task.** A one-value tuning fix needs a look, a change and a check. The full phase list is for significant work.

## Phases for significant work

| Phase | Do | Leave the phase when |
|---|---|---|
| 1 Analyze | Inspect, reproduce the complaint, note baseline behavior and frame time | You can name the systems involved and their files |
| 2 Plan | Select techniques with `references/technique-selection.md`; list missing assets and sounds | Each technique has a reason, a cost and a check |
| 3 Assets | Produce models, textures and audio | Each asset passes validation |
| 4 Implement | Build in thin playable slices; keep the game running between slices | Existing features still work |
| 5 Integrate | Wire animation events, physics, camera, light, audio and gameplay together | One player action drives all its responses |
| 6 Test | Play the real thing against the plan's checks | Results are observed, not assumed |
| 7 Optimize | Fix the measured bottleneck and measure again | Budget met, or the gap is reported |
| 8 Report | Use `templates/final-report.md` | |

For work spanning several systems, share the plan briefly before phase 3. Pause for approval only when a choice is costly or hard to reverse: replacing a system, changing engine or pipeline, spending paid credits, downloading tools.

Grey-box first in a new game: get the core loop fun with primitives, then replace primitives with real assets. Do not ship primitives as final art when you had the means to make the asset; if some remain, list them.

## Routing: load only what the task needs

Usually one workflow, one engine file and one to three references. Workflows name the references they need, so begin there. Loading everything buries the relevant detail.

**Workflows**

| Task | File |
|---|---|
| Improve or fix an existing game | `workflows/existing-game.md` |
| Create a game from nothing | `workflows/new-game.md` |
| Third-person shooter | `workflows/third-person-shooter.md` |
| First-person game | `workflows/first-person.md` |
| Player movement and controller | `workflows/character-controller.md` |
| Natural character animation | `workflows/character-animation.md` |
| Gameplay or cinematic camera | `workflows/cinematic-camera.md` |
| Level, map or environment art | `workflows/environment-map.md` |
| Generated worlds or levels | `workflows/procedural-world.md` |
| Melee, ranged or combo combat | `workflows/combat.md` |
| Breakable objects and structures | `workflows/destruction.md` |
| Sound effects, ambience, mix | `workflows/sound-design.md` |
| Lighting, materials, post, mood | `workflows/lighting-rendering.md` |
| Low or unstable frame rate, memory, load time | `workflows/performance.md` |

**Engine** (load the one detected): `references/engines/unreal.md`, `references/engines/unity.md`, `references/engines/godot.md`, `references/engines/threejs.md` (also React Three Fiber), `references/engines/custom.md`.

**Technical references**

| Domain | File |
|---|---|
| Choosing techniques, conflicts, cheaper substitutes | `references/technique-selection.md` |
| Procedural modeling, terrain, noise, layout generation | `references/procedural-generation.md` |
| PBR, texture maps, decals, wear, splatting | `references/materials.md` |
| IBL, shadows, tone mapping, volumetrics, ray tracing, post | `references/lighting-rendering.md` |
| Instancing, crowds, particles, lightning | `references/gpu-particles.md` |
| Skeletal animation, IK, warping, ragdoll, cloth | `references/animation.md` |
| Camera behavior, collision, shake | `references/camera.md` |
| Rigid bodies, suspension, fracture, buoyancy | `references/physics-destruction.md` |
| Forgiveness, hit stop, combos, AI pacing, time | `references/game-feel.md` |
| Water, rain, clouds, fog, weather, time of day | `references/environment-effects.md` |
| Making and exporting 3D assets | `references/blender-pipeline.md` |
| Generating, integrating and mixing audio | `references/audio.md` |
| Budgets, profiling, LOD | `references/performance.md` |

**Templates**, for work big enough to benefit: `templates/project-analysis.md`, `templates/implementation-plan.md`, `templates/asset-manifest.md`, `templates/audio-manifest.md`, `templates/test-plan.md`, `templates/final-report.md`. Drop sections that do not apply.

## Assets and sound

- **3D:** Blender is the default source for new models, props, buildings, vehicles, weapons and modular level kits. First check whether the project already has a usable asset. Plan from `references/blender-pipeline.md`, then run each export through `scripts/blender_asset.py`, which validates, builds LODs and collision, and exports. `scripts/blender_fracture.py` makes breakable versions.
- **Audio:** Higgsfield is the preferred generator for sound effects. Follow `references/audio.md` for prompt writing, variations, cost approval, licensing and hookup. Generation can cost the user credits, so quote first.
- When a tool is missing, carry on with everything else, supply the script or prompts for the gap, and list exactly what is left to do by hand.

## Quality bar

Check these before calling work finished, as far as they apply:

- Feet do not slide, bodies accelerate and settle, turns lead with the head and hips, blends never pop.
- The camera never enters geometry, hides the threat or shakes hard enough to spoil aim.
- Objects touch the ground, share one scale and one light direction, and react with the right weight.
- Impacts answer together: animation, particle, sound, camera and gameplay state within a frame or two.
- Repeated sounds and particles vary. Bloom, saturation, grain and fog stay below the point where you notice them.
- The player can read enemies, paths and hazards at a glance. When realism and readability conflict, readability wins.
- Frame time is within target on the target hardware, or reported as unmeasured.

## Maintaining this skill

Add a technique to the one reference that owns its domain and link to it from elsewhere. Add an engine as `references/engines/NAME.md` plus an entry above. Then run `python scripts/validate_skill.py`, which catches broken references, orphan files and duplicated paragraphs.
