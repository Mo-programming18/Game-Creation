# Workflow: Lighting and Rendering

Load: `references/lighting-rendering.md`, `references/materials.md`, the engine file. Weather, water or sky: `references/environment-effects.md`.

1. **Capture before images** from 3 to 5 fixed gameplay viewpoints. Reuse the same viewpoints throughout.
2. **Mood statement:** time, weather, emotional tone, key color and fill color, reference if given.
3. **Audit** pipeline, color space, HDR, tone mapping, exposure, shadow settings, material errors. Fix faults before adding anything.
4. **Light in order,** as the reference sets out. Turn post off while setting key and fill.
5. **Guide the eye:** route, objective, enemy separation. View in greyscale.
6. **Materials under this light:** roughness variation, texel density, wear on hero surfaces.
7. **Atmosphere, then post,** in small steps, each compared with before.
8. **Budget:** measure each effect's cost by toggling. Remove those that cost more than they show.
9. **Quality levels** if hardware varies.

Check: compare the fixed viewpoints; look at the darkest and brightest areas; move the camera to find shimmer, shadow swim and ghosting; UI legible; reasonable on a dim and a bright display.
