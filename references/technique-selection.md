# Technique Selection

Facts per technique (needs, cost, engines, test) are in `technique-catalog.md`. This file is about choosing.

Use in the planning phase to turn "make it better" into a short, justified list.

## Method

1. Write the goal as something a player perceives: "landing has weight", not "add landing recovery".
2. Find the cause. Floaty movement is usually gravity and acceleration values, not missing effects. A flat scene is usually lighting and value contrast, not polygon count.
3. List candidates and take the cheapest that reaches the goal on the target hardware.
4. Check prerequisites and conflicts below.
5. Keep the list short: normally 3 to 6 techniques for a feature, 8 to 12 for a new vertical slice. Record rejected ones with the reason, so they are not reconsidered later.

A technique qualifies when all are true: the player will notice it from the normal camera; the engine and platform support it; it fits the frame budget; you can test it; the art style wants it.

## Starting points by game type

Candidates to evaluate, not a checklist.

| Game | Usually worth it | Usually not worth it |
|---|---|---|
| Realistic third-person action or shooter | Chase camera with collision, foot and hand IK, inertialized blends, motion warping for traversal, PBR + IBL, cascaded shadows, hit stop, layered weapon audio | Full-scene ray tracing on mid hardware, active ragdoll on every body |
| First-person | Viewmodel motion, recoil and recovery, surface-specific footsteps, decals, spatial audio, contact shadows | Full-body gait systems nobody sees, heavy motion blur |
| Stylized platformer | Coyote time, input buffering, variable jump, squash and stretch, camera look-ahead, blob shadow under the player | Photoreal textures, volumetrics, foot-locking |
| Racing or vehicles | Raycast suspension, tire curves, speed-based FOV and audio pitch, catch-up AI, ghosts, instant restart | Cloth, complex indoor GI |
| Melee or character action | Anticipation and recovery timing, hit stop, combo buffering, motion warping, trails, directional reactions | Long unskippable flourishes, physics-driven attacks |
| Open world | Streaming, HLOD, terrain splatting, instanced foliage, time of day, impostors | Unique high-poly props everywhere |
| Strategy or top-down | Crowd instancing, readable silhouettes and outlines, simple shadows, UI audio | Close-up facial rigs, foot IK, depth of field in play |
| Horror or atmosphere | Few shadowed lights, volumetric fog, ambience layers, slow camera, silence | High bloom, constant shake, busy particles |
| Mobile or low-end web | Baked light, atlases, instancing, LODs, blob or single-map shadows | Screen-space reflections, volumetrics, many dynamic lights |

## Cheaper substitute first

| Expensive | Try first | Upgrade when |
|---|---|---|
| Ray-traced reflections | Reflection probes, then screen-space | Mirror-like surfaces are central and hardware allows |
| Planar reflection | Probe plus roughness and normal distortion | A flat, calm, large water or floor plane is a focal point |
| Volumetric fog | Height fog plus soft cards | Light shafts must react to moving lights or occluders |
| Ray-marched clouds | Skybox or scrolling 2D layers | The player flies, or weather changes the sky visibly |
| Displacement or tessellation | Normal map or parallax | The silhouette is seen up close |
| Real-time fracture | Pre-fractured mesh swapped on impact | Break location must follow the hit exactly |
| Cloth simulation | Spring bones or vertex-shader sway | A cape or flag is a hero element |
| Active ragdoll | Hit-reaction clips plus a passive ragdoll at death | Characters must stumble and brace physically |
| Per-object dynamic lights | Emissive plus baked or fake light | The light moves or toggles in play |
| Water simulation | Gerstner waves and scrolling normals | Objects must create persistent wakes |

## Conflicts and prerequisites

- **Root motion and responsive code-driven movement** compete for the position. Choose one owner per state; warping reconciles them.
- **Foot IK needs** correct foot-contact data and a pelvis adjustment; without them knees pop.
- **Hit stop, slow motion and pause** all touch time. Route them through one time-scale owner.
- **Camera shake, recoil and lag** stack. Sum them as offsets and clamp the total.
- **Tone mapping, exposure, bloom and grading** depend on order; tune in that order.
- **Temporal anti-aliasing and particles or thin foliage** ghost without motion vectors.
- **Instancing and per-object physics or unique materials** fight; decide which objects are interactive.
- **Deterministic replays, ghosts and netcode** need a fixed timestep and seeded randomness from the start.
- **Baked lighting and destructible geometry** leave wrong shadows behind; keep breakables dynamic.

## Style check

Ask what the reference game would look like with the effect switched off. If nobody would miss it, omit it. Stylized work gains more from shape, color and timing than from physical correctness, but it still needs consistent rules.
