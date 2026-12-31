# Unreal Engine

Confirm the version in the `.uproject` (`EngineAssociation`) and enabled plugins before relying on a feature. Names below are UE5; several are plugins or experimental in some versions.

## Conventions

Centimeters, Z up, X forward, left-handed. Normal maps use -Y green. Gravity -980.

## Working without the editor

- C++, `.ini`, `.uproject`, and Python are text and can be edited. `.uasset` and `.umap` are binary: do not try to patch them. Blueprint, material, animation-graph and level changes need the editor, an editor-connected tool, or editor Python (Python Editor Script Plugin).
- Compile: `Engine/Build/BatchFiles/Build.bat <Project>Editor Win64 Development -Project="<path>.uproject"`.
- Headless scripting: `UnrealEditor-Cmd.exe "<path>.uproject" -run=pythonscript -script="<file>.py"`.
- When the graph work cannot be automated, put logic in C++ with exposed `UPROPERTY` values and list the exact remaining editor steps.

## Feature mapping

| Need | Use |
|---|---|
| Input | Enhanced Input: actions and mapping contexts |
| Movement | `UCharacterMovementComponent`; tune acceleration, braking and gravity scale before subclassing |
| Coyote time | Override `CanJumpInternal_Implementation`; variable jump with `JumpMaxHoldTime` |
| Camera | Spring arm + camera; `PlayerCameraManager` for modifiers and shakes |
| Animation | AnimBP with thread-safe update, blend spaces, montages, sync groups, Inertialization node, Control Rig for IK, Motion Warping plugin; Motion Matching only with a suitable clip database |
| Particles | Niagara, with scalability settings and pooling |
| Physics, fracture | Chaos; Geometry Collections and Fracture Mode |
| Water, clouds, sky | Water plugin (check status), Volumetric Cloud, Sky Atmosphere, Exponential Height Fog |
| GI and reflections | Lumen; baked light or probes for low-end |
| Dense geometry | Nanite for static opaque; confirm support for foliage, masked and skinned in this version |
| Worlds | World Partition, HLOD, PCG framework |
| AI | Behavior Trees or StateTree, AI Perception, EQS for positions, navmesh |
| Audio | MetaSounds, attenuation, concurrency, submixes |
| Hit stop | `CustomTimeDilation` on the two actors |

## Import

FBX is the established route for skeletal meshes and `UCX_` collision. GLB through Interchange works for static meshes; confirm that scale, collision naming and materials came through. Check that a 1 m cube measures 100 units.

## Pitfalls and profiling

- Tick only when needed; use timers and events. Mark `UObject` pointers with `UPROPERTY` or garbage collection removes them.
- Virtual shadow maps are invalidated by world-position-offset foliage; limit its distance.
- Tools: `stat unit`, `stat gpu`, `stat scenerendering`, `ProfileGPU`, Unreal Insights. Build PSO caches to avoid shader hitches.
