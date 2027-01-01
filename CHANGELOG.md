# Release Notes


## game-creation v2.1.0 — Characters, Creatures and Mesh2Motion

Built on 2.0.0; its commands, files and scripts keep working. One rule is stricter: Higgsfield is used only when a request is verified to be free.

### Characters and creatures
- Guide to Mesh2Motion: when to use it and when not, its nine rigs and their gaps, both routes (app or script), Blender preparation, faults, license with the bodies that are not CC0.
- Workflow from body to moving character, which begins by choosing the shortest route.
- Creature movement: how size sets time, footfall table, gorilla, lion, dragon, bird, giant, parts of an attack.

### New tools
- `blender_fit_rig.py` fits a library skeleton into your own mesh and keeps the library's clips usable.
- `glb_clips.py` puts clips on a body, corrects hip height, and refuses clips that would twist it.
- `glb_motion.py` writes gaits, attacks, hits and roars that no library has.
- `character_check.py` plays every clip and finds torn skin, wrong axes, bad weights, sinking feet, open loops.
- `character-animator.mjs`, code for Three.js games without React: gaits by real speed, ranked actions, events on clip times, separate ground and air movement, update budget, baked crowds.
- `synth_sfx.py` has creature voices and a `--size` for bodies and steps.

### Better
- Four quality presets, Low to Ultra High, with starting values, and a section on many animated characters.
- Character checks in the quality workflow, from file to running game.
- `blender_clip_report.py` also measures at the ball of the foot, so sprints get a speed.
- A new self-test group for the character tools.


## game-creation v2.0.0 — Autonomous Game Development System

Tag: `v2.0.0`. Built on 1.2.0; all its commands, files and scripts keep working. What moved and why: `docs/MIGRATION.md`. Structure: `docs/ARCHITECTURE.md`. Results and known limits: `docs/VALIDATION.md`.

### Finds out before it acts
- `capabilities.py` finds and starts what is installed, also when it is not on PATH.
- The inspector leaves out backups, releases and bundled programs, and warns when several projects remain.

### Works in roles
- Twelve roles with duties, outputs and modules; a table that says who is needed and who stays asleep; briefs, handoff record, one editor per shared file, rules for conflicts and acceptance.
- States openly whether subagents ran or one worker took the roles in turn.

### Blender as a production line
- Own module for connected tools, headless runs, scenes, lights, cameras, Geometry Nodes and renders.
- `blender_run.py` runs scripts and reports real failures; `blender_inspect.py` shows what is in any 3D file; `glb_check.py` reads the export as the engine will.
- Rigging module, and `blender_retarget.py`, which moves clips between skeletons and measures the pose error during playback.

### New knowledge
- Scopes and attachments in third person, suppression, noise investigation, flanking in pairs, slides, dodges, faces, cutscenes, streaming, day cycle, connected systems.
- Module for missions, loadout, progression, saves, modes, menus and statistics.
- Workflows for repairing faults, for gameplay systems and for larger jobs.

### Proof
- `ledger.py` links requirement, task, test and evidence, and refuses "verified" without them.
- `perf_compare.py` separates a gain from noise over several runs.
- `self_test.py` tests the tools on cases with known answers and runs the recipes printed in the documents.
- `browser_test.mjs` waits until the game is ready (`--ready`), names the graphics card, and records frame times that include the card's work (`--frames`).

### Fixed while validating on a trial game
- A walk made from the rigging recipe froze for one frame in every cycle; the recipe now starts at frame 0 and `glb_check.py` reports such clips.
- `blender_asset.py` refused the engine name `threejs` that the other files use.
- The inspector counted copied libraries as systems of the game; `blender_inspect.py` counted the importer's helper mesh.
- Scope advice: the camera can cut through a corner on its way to the eye although both ends are free.

## game-creation v1.2.0 — ULTRA MODE: Maximum Quality & Autonomous Game Development

Tag: `v1.2.0-ultra-mode`. An in-place upgrade; every file of v1.1 keeps its name and purpose.

### Modes
- STANDARD, PRO and ULTRA, by command or chosen from the task. The mode sets the depth of analysis, assets, passes and testing, not the amount of code.
- ULTRA workflow: capture a baseline, score gates with evidence, close the gaps a player notices, hostile pass, measure again, with a stop rule.

### Weapons made in Blender
- Weapon kit: outlines, sections, lathes and lofts become beveled parts with their own finish and wear, baked to one texture set, with moving groups, pivots, sockets, LOD, checks, export and renders.
- Reference with real proportions, moving parts, budgets, attachment and a table of common faults; an eleven-step workflow that ends in play, not at the export.

### Audio
- `sfx_master.py` turns raw takes from any source into layered, equalized, leveled variations by recipe, and renders impulse responses for rooms, halls, tunnels, streets and fields.
- Clearer rule on consent for generator credits.
- The mastering script cuts footsteps out of running takes, aligns shots and impacts to the blow itself, and mixes to mono before it aligns.

### Learned on a real game
- Finding and removing stutter on first use, cloned materials that lose their patches, solving the arms that are drawn, echo filters at the device rate.

### Knowledge base
- 130 techniques in 15 categories. New: weapons, Blender production, AI, optimization, testing. The validator now fails if a guide does not explain a technique it is named for.
- Parallax and displacement mapping explained.

### Templates and checks
- Quality report with acceptance limits, and release report. Project analysis asks for a verdict and an action per system.
- The validator also checks modes and that every workflow is reachable from SKILL.md.

## game-creation v1.1.0 — Realism, Immersion & Autonomous Production Update

An in-place upgrade of the existing skill. All v1.0 file names remain valid, and nothing was removed.

### Working method
- Eleven phases, from discovery and diagnosis to final verification and report, with an exit condition for each.
- Specialists are activated by goal and pulled in by dependency instead of all at once.
- Fixed status words (verified; implemented, not verified; partial; blocked). Only verified work may be called complete.
- `browser_test.mjs` plays web games headless: keys, screenshots, page errors, sounds started, custom checks.
- New workflows for system integration (event table, one source of truth, frame order) and quality assurance (evidence levels, interruption, stress and lifecycle tests).

### Characters
- New locomotion reference: cause-finding table, state list with real speeds, choice of method including motion matching, crouch, slide and climb, and a list of ways to obtain missing clips.
- `blender_clip_report.py` measures true clip speed, foot contacts and loop gaps, so movement and animation can be matched by numbers.

### Weapons and combat
- New weapon reference and workflow: data records, state machine with interruptible reloads, frame-rate-independent fire, recoil, handling, shells, impacts, and an identity card for each weapon.

### Audio
- Production no longer depends on a single service. Each sound gets its own source: existing files, Higgsfield, another generator, library, Foley or synthesis.
- `synth_sfx.py` renders layered effects offline: six gun types, handling, shells, near misses, eight footstep surfaces, impacts, explosions, weather, engines, UI and seamless loops.
- `audio_qa.py` detects clipping, late starts, bad loops and one sound reused for several events; draws spectrograms; repairs files.
- New references for the Higgsfield workflow, offline production, and spatial audio with occlusion, room profiles, echo and distant versions.

### 3D assets
- New asset production workflow, from inventory to a check in play; guidance by asset type and for retopology.
- `blender_bake.py` turns procedural materials or high-poly detail into game textures.
- GLB clips keep their own frame rate and start at time zero on export; before, some loops froze briefly each cycle.

### AI, world and rendering
- New AI reference and workflow: perception and memory, navigation, stuck recovery, attack tokens, position scoring, fairness, cost.
- Vegetation, roads, storm sequence and acoustic zones added to environment work.

### Knowledge base
- Technique catalog: 97 techniques in 9 categories, each with purpose, when to use and avoid, needs, engine support, cost, test and guide.

### Known limits
- Synthesized sounds suit UI, weather, engines, debris and weapon layers better than voices, animals or close, realistic foley.
- Convincing human motion still needs real animation clips.
- Unreal, Unity and Godot guidance has not been exercised in those editors for this release; script and trial testing used Blender 5.3 and Three.js.

## game-creation v1.0.0

First release: 14 workflows, 13 technical references, 5 engine files, templates and scripts for project inspection, asset export and fracture.
