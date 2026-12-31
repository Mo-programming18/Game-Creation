# Release Notes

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
