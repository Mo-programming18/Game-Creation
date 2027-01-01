# GPU Instancing and Particle Systems

## Instancing

Use when a mesh and material repeat, about 50 or more times. Below that, batching or plain draws are fine.

- Per instance: transform, plus packed color, phase and variant. Animate wind in the vertex shader from world position.
- Split into spatial cells (20-50 m) so culling works; one giant instance group is always drawn.
- GPU culling writes visible indices and an indirect draw count; add only for tens of thousands.
- LOD per cell or per instance, ending in an impostor or fade.
- Interactive objects: swap an instance for a real object when the player approaches or hits it.

## Crowds

Baked vertex or bone animation textures, sampled by time and per-instance phase. Vary phase, speed (0.9-1.1), scale and palette, or the crowd moves in unison. Use real skeletons for the nearest 10-30, baked animation for the middle, impostors far away. For Three.js both parts are ready in `templates/character-animator.mjs` (`AnimationBudget`, `BakedCrowd`). Simulate steering in a coarse grid at 5-10 Hz and interpolate.

## Particle design

Build an effect from roles, not from count: **core** (flash, 1-3 frames), **body** (smoke, dust), **debris** (sparks, chips with gravity) and **residue** (decal, lingering haze). Each has its own lifetime; that separation makes an explosion feel physical.

- Direct along the surface normal and inherit some source velocity.
- Randomize rotation, size, lifetime (+-20-40 percent), and start frame.
- Animate over life: sharp start, drag, fading alpha. Never pop out.
- Flipbooks with motion vectors look fluid at low counts. Light smoke using normals or a six-way map.
- Soft-particle fade against depth removes hard intersections.

## CPU or GPU

| | CPU | GPU |
|---|---|---|
| Count | up to a few hundred per effect | thousands to a million |
| Suits | gameplay-reactive, sound triggers, exact collisions | rain, embers, dust fields, magic |
| Collision | physics queries | depth buffer or distance field, approximate |
| Read-back | immediate | avoid; stalls the pipeline |

GPU simulation keeps state in buffers (compute) or ping-pong textures (WebGL2). Gameplay never depends on it.

## Cost

Overdraw, not simulation, normally limits particles. Prefer few textured sprites over many faint ones, tighten sprite shapes, shrink or fade those near the camera, render large smoke at half resolution. Pool emitters, set caps and priority, cull off-screen, and simplify by distance. Prewarm shaders, so the first explosion does not hitch.

## Lightning

Midpoint displacement: start with a segment, repeatedly offset midpoints perpendicular by a random amount that halves each level (5-7 levels), spawn branches with 10-30 percent probability at 20-40 deg and lower brightness. Draw as camera-facing ribbons with a hot core and wide glow, regenerate 2-4 times across 0.2-0.4 s, and sync flash and sound per `lighting-rendering.md`.

## Destruction particles

Emit on fracture from the new inner surfaces, colored by the material, with a dust body that expands and settles. Small chips are particles, not rigid bodies. See `physics-destruction.md`.
