# Custom and Other Engines

Applies to in-house engines, Babylon.js, PlayCanvas, Bevy, raylib, SDL, 2D frameworks, and anything without its own file.

## Learn it from the code

Answer these before planning, citing files:

1. Main loop: fixed or variable step, order of input, simulation, animation, render.
2. Units, axes, handedness, matrix order, winding.
3. Entity model and ownership: ECS, scene graph, plain objects.
4. Renderer: API, forward or deferred, HDR, color space, shader language and compile path.
5. Asset formats and the import or bake step.
6. Physics, animation and audio: library or own code; what is missing.
7. How to build, run, test and profile.

Consult the official documentation of the installed version rather than recalling API names.

## Fit the technique to the engine

The references describe engine-neutral behavior. Implement the smallest version that works here:

| Missing | Minimal approach |
|---|---|
| Fixed step | Accumulator with interpolation, max 5 substeps |
| Physics | Swept capsule or AABB and raycasts; add a library only when stacking or joints are required |
| Animation graph | State machine + crossfade + inertialization |
| Particles | Pooled struct-of-arrays CPU system drawn instanced |
| Shadows | One fitted directional map with PCF |
| Spatial audio | Gain by distance, pan by angle, low-pass when occluded |
| Editor | Data files with hot reload and a debug overlay |

Match the code's conventions. Put new systems behind a narrow interface so that they can be replaced. Do not grow an engine feature the game does not need, and if the project would clearly be better served by an existing engine, say so once and leave the choice to the user.

## 2D games

Feel, input, camera, audio and planning guidance applies unchanged. Swap 3D assets for sprites (Blender can render sprite sheets), use integer scaling and pixel snapping for pixel art, and treat lighting as normal-mapped sprites or multiply layers.
