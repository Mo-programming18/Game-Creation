# Three.js and React Three Fiber

Check `package.json` for the exact `three` release, since APIs move between revisions, plus the helpers (`@react-three/fiber`, `drei`, `rapier`, `cannon-es`, `postprocessing`). Use what is installed before adding dependencies. Fiber 8 goes with React 18, Fiber 9 with React 19.

## Conventions

Meters, Y up, right-handed; cameras look down -Z, glTF models face +Z. Normal maps +Y.

## Setup that prevents most visual problems

```js
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping; // or AgXToneMapping
renderer.shadowMap.enabled = true;
colorTexture.colorSpace = THREE.SRGBColorSpace;     // color maps only
scene.environment = pmremTexture;                   // IBL
```

With an `EffectComposer`, tone mapping and output conversion occur once in the final pass (`OutputPass`, or the ToneMapping effect of `postprocessing`). Clamp the frame delta (max 0.1 s) so returning to the tab does not launch the player.

## Feature mapping

| Need | Use |
|---|---|
| Physics | Rapier (`@dimforge/rapier3d-compat`, `@react-three/rapier`) with a fixed-step accumulator |
| Controller | Rapier `KinematicCharacterController`, or capsule vs. octree or BVH |
| Fast raycasts | `three-mesh-bvh` |
| Animation | `AnimationMixer`, `crossFadeTo`, additive clips; write inertialization and IK on bones after `mixer.update` |
| Characters: gaits, actions, events, crowds | `templates/character-animator.mjs`, plain Three.js. In React projects drei's `useAnimations` is enough for simple playback; never add React for it |
| Compressed GLB | `setMeshoptDecoder`, `DRACOLoader`, `KTX2Loader`, as the file demands |
| Clone skinned models | `SkeletonUtils.clone`, not `.clone()` |
| Instancing | `InstancedMesh`, `BatchedMesh`; call `computeBoundingSphere()` after moving instances |
| Particles | Shader-animated `Points` or instanced quads; ping-pong textures in WebGL2, compute with WebGPU |
| Shaders | `onBeforeCompile` or `ShaderMaterial` in WebGL; TSL node materials for `WebGPURenderer`. They are not interchangeable |
| Reflections, sky, water | Examples `Reflector`, `Sky`, `Water` |
| Fog, volumetrics | `FogExp2`; screen-space rays or cones in place of true volumetrics |
| LOD | `THREE.LOD`, drei `Detailed` |
| Navigation | `recast-navigation` or `three-pathfinding`; grid A* for flat maps; for a few box walls, A* over their inflated corners is enough |
| Audio | `AudioListener`, `PositionalAudio`; the context must be resumed from a user gesture |

WebGPU: feature-detect and keep a WebGL2 path unless the user accepts limited reach. Compute is unavailable in the fallback.

## React Three Fiber

- Per-frame changes go through refs in `useFrame`, never React state. Read stores with `getState()` inside the loop.
- Create geometries, materials and vectors once (`useMemo`, module scope).
- `useGLTF` caches a shared scene: clone it to place twice. Preload and wrap in `Suspense`.
- Control order with a single system component, or `useFrame` priorities; a positive priority takes over rendering.
- Unmounting disposes declared objects; objects made by hand you dispose of.

## Assets

GLB with Draco or Meshopt geometry and KTX2 textures; set up the matching decoders. `npx gltf-transform optimize in.glb out.glb` is convenient, but verify that it kept node names, LODs and collision nodes, since it may join or prune them. Hide `COL_` nodes and build colliders from them.

## Pitfalls and profiling

- Dispose geometries, materials and textures on level change; watch `renderer.info.memory`.
- Resize must update the camera, renderer and composer.
- Compile ahead with `renderer.compileAsync`.
- `Material.clone()` drops `onBeforeCompile` and `customProgramCacheKey`. Patch clones again (shards, dissolving bodies), or they look different and compile in the middle of play.
- `renderer.info.programs` growing during play names the late material; compare its `cacheKey` with the others to see what differs. The `long-animation-frame` observer separates script time from waiting.
- Tools: `renderer.info.render`, stats-gl, Spector.js, browser performance panel. A headless browser may use the weaker card or software rendering: read the card that `browser_test.mjs` prints before trusting a frame time.
- Verify in a real browser, headless if need be. The script serves a build, holds keys, takes screenshots, lists page errors and counts the sounds started:

```
node scripts/browser_test.mjs --dir dist --keys KeyW:1500,Space:500 --out build/shots
```

  Pass `--scenario checks.mjs` for real assertions. Expose a small debug hook (`window.__game`) in development to set state, step time and read positions. Drive update functions at fixed steps of 1/30, 1/60 and 1/144 to measure foot drift, travel and AI arrival without depending on render speed.
