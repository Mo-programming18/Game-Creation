# Godot

`project.godot` shows the version features and renderer. The renderer matters: volumetric fog, SDFGI, SSR and SSIL need Forward+; Mobile and Compatibility offer less. Godot 3 and 4 APIs differ widely; never mix them.

## Conventions

Meters, Y up, -Z forward (imported glTF models usually face +Z; use the `use_model_front` option of `look_at`), right-handed. Normal maps +Y.

## Working without the editor

`.tscn`, `.tres`, `.gd` and `.gdshader` are text and safe to edit with care. Keep `uid` and `ext_resource` ids consistent.

- Import assets: `godot --headless --path <p> --import`
- Syntax check: `godot --headless --path <p> --check-only --script res://file.gd`
- Smoke test: `godot --headless --path <p> --quit-after 120` (frames; no rendering, so it proves scripts only)

## Feature mapping

| Need | Use |
|---|---|
| Movement | `CharacterBody3D` + `move_and_slide()`, `floor_snap_length` |
| Camera | `SpringArm3D` + `Camera3D`; exclude the player from the arm |
| Animation | `AnimationTree`, state machine, blend spaces, root motion, one-shot |
| IK and look-at | `SkeletonModifier3D` family; which modifiers ship depends on the 4.x release, so check the class list. `SkeletonIK3D` is deprecated |
| Particles | `GPUParticles3D` with attractors and collision; `CPUParticles3D` for Compatibility |
| Instancing | `MultiMeshInstance3D`, split by area for culling |
| GI | LightmapGI, VoxelGI, SDFGI, ReflectionProbe |
| Physics | Godot Physics or Jolt (built in from 4.4); `RigidBody3D`, `PhysicalBone3D` ragdoll |
| Vehicles | Raycast suspension on `RigidBody3D`; `VehicleBody3D` for simple cases |
| Navigation | `NavigationRegion3D`, `NavigationAgent3D` with avoidance |
| Hit stop | Pause the actors' AnimationPlayers; `Engine.time_scale` affects everything |
| Audio | Buses, `AudioStreamPlayer3D`, `AudioStreamRandomizer` for variations |
| Smoother motion | Physics interpolation (3D from 4.4), or raise the tick rate |

## Import

GLB is the best route. Name suffixes create nodes: `-col` (concave), `-convcol`, `-colonly`, `-convcolonly`, `-navmesh`; `-loop` on animations. LODs are generated on import, so export only LOD0 unless hand-made ones are needed.

## Pitfalls and profiling

- Physics code goes in `_physics_process`; multiply by `delta`, but not for `velocity` passed to `move_and_slide`.
- Precompile shaders by showing effects once; newer 4.x versions reduce this with ubershaders.
- Move heavy loops to C#, GDExtension or servers after profiling.
- Tools: Debugger profilers and monitors, `Performance.get_monitor`, visual profiler.
