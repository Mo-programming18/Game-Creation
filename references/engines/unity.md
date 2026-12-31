# Unity

Read `ProjectSettings/ProjectVersion.txt` and `Packages/manifest.json` first. The render pipeline (Built-in, URP, HDRP) decides which shaders, volumes and post effects are valid; never mix them, and do not switch pipelines without agreement.

## Conventions

Meters, Y up, Z forward, left-handed. Normal maps +Y. Lit shaders read smoothness, not roughness.

## Working without the editor

- C# and most YAML (`.unity`, `.prefab`, `.asset`, `.mat`) are text, but hand-editing scenes and prefabs is fragile because of fileID and GUID links. Prefer an Editor script that builds or modifies assets, run by batch mode. Always keep `.meta` files with their assets.
- Batch: `Unity -batchmode -quit -projectPath <p> -executeMethod Class.Method -logFile -`. Tests: `-runTests -testPlatform PlayMode` (omit `-quit`). The project must not be open in another editor.

## Feature mapping

| Need | Use |
|---|---|
| Input | Input System package if installed, else the legacy manager already in use |
| Movement | `CharacterController`, or `Rigidbody` moved in `FixedUpdate` with interpolation |
| Rigidbody velocity | `linearVelocity` in Unity 6, `velocity` earlier |
| Camera | Cinemachine 3 (`CinemachineCamera`) or 2 (`CinemachineVirtualCamera`): match the installed major version |
| Animation | Animator, Playables, Animation Rigging (two-bone IK, multi-aim), `Animator.MatchTarget` for simple warping. No built-in inertialization: write one or use cross-fades |
| Particles | Shuriken for gameplay-linked, VFX Graph for GPU (needs compute) |
| Instancing | SRP Batcher first; `Graphics.RenderMeshInstanced` or indirect; GPU Resident Drawer in Unity 6 URP/HDRP |
| Light | Probe volumes or light probes, reflection probes, baked GI |
| Volumetrics, water | Built into HDRP; custom or third-party in URP |
| Navigation | AI Navigation package: `NavMeshSurface`, `NavMeshAgent` |
| Destruction | Swap to pre-fractured prefab; no built-in fracture |
| Audio | AudioMixer groups, snapshots, 3D rolloff, pooled sources |
| Loading | Addressables when content is large |

## Import

FBX imports natively; objects named `_LOD0`, `_LOD1` form an LOD Group. GLB needs a package such as glTFast. Assign collision through an importer script or a `MeshCollider` (convex if dynamic) using `COL_` meshes, whose renderers are disabled. Check for a leftover 90-degree rotation or 100x scale on the root.

## Pitfalls and profiling

- Input in `Update`, forces in `FixedUpdate`, camera in `LateUpdate`.
- Cache components, avoid per-frame allocations and LINQ in hot paths, use non-alloc physics queries.
- `renderer.material` clones the material. A MaterialPropertyBlock breaks SRP batching; use material variants or shared materials there.
- Tools: Profiler (on device), Frame Debugger, Memory Profiler, Rendering Debugger.
