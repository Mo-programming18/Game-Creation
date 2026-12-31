# Environmental Systems

Drive everything from one environment state (time, weather intensity, wetness, wind vector, cloud cover, fog density). Rain that starts while the sky, ground, sound and foliage ignore it looks fake. Systems read the state; only the weather controller writes it.

## Water

**Gerstner waves** move points horizontally as well as vertically, giving sharp crests. For each wave with direction D, amplitude A, wavelength L, steepness Q in 0-1, N waves:

```
k = 2*PI / L;  c = sqrt(9.81 / k);  f = k * (dot(D, xz) - c * t)
q = Q / (k * A * N)
x += q * A * D.x * cos(f);  z += q * A * D.y * cos(f);  y += A * sin(f)
```

Sum of steepness above 1 loops the crests. Use 3-6 waves with varied direction (within 30-60 deg of the wind) and length, and leave small detail to two scrolling normal maps at different scales. Derive normals analytically.

**Shading:** Fresnel (F0 0.02), depth-based absorption (red goes first), refraction with depth check, sun glint, and subsurface tint at thin crests.

**Foam:** shoreline from scene-depth difference, crests from wave compression (Jacobian or height threshold), wakes from trails. Break up with noise and dissolve; hard white bands look cheap.

**Reflections:** probe or sky first; planar for one flat water plane, rendered at half resolution with culled layers, clipped at the surface and distorted by normals; screen-space with a probe fallback as the middle choice.

## Rain

Layers: streaks near the camera (GPU particles or scrolling cards in a volume that follows the camera; stretch by relative velocity), distant sheets, splashes on up-facing surfaces, ripples in puddles, wet materials (`materials.md`), drips off edges, fog increase, sound bed.

- Occlusion: a top-down depth map stops rain indoors. Without it, use volumes to turn rain off.
- Heavy rain means less visibility and more sound and splashes, not merely more streaks.
- Wetness rises in 20-60 s and dries slower. Keep enemies readable.

## Clouds

Skybox or layered 2D noise serves most games. For volumetrics, ray march a slab: low-frequency shape noise, high-frequency erosion, coverage map, height gradient; Beer-Lambert extinction with a forward-scattering phase function; 32-64 steps at quarter resolution with temporal reprojection. Project a scrolling cloud shadow on the terrain: cheap and very effective.

## Vegetation

- Build from Blender cards or low-poly meshes: trunk geometry, leaf clusters as alpha-tested cards trimmed to the leaf shape, normals bent outward for soft shading. 3-5 variants per species.
- Wind in the vertex shader: whole-plant sway by height, branch phase by instance, leaf flutter by vertex color. Bend grass away from the player with a small position buffer.
- Place by rules (`procedural-generation.md`), instance in cells (`gpu-particles.md`), keep trunks collidable and grass not. Shadows only on the nearest range; impostors far away.
- Clear sightlines and paths: vegetation that hides enemies from the player must hide the player from them too.

## Storms

Sequence: distant rumble, wind gusts, light drops, heavy rain, lightning. Each strike is one event giving bolt, light flash and thunder after distance / 343 s, with a close or far thunder sound. Space strikes randomly 5-25 s, closer ones rarer.

## Fog, wind and light

- Fog, tone, golden hour, lightning flashes and shafts: `lighting-rendering.md`.
- Wind: one vector plus gust noise moving through world space, shared by foliage, cloth, particles, water and audio.
- Time of day: animate sun angle, color, exposure, fog and ambience along authored curves with keys at dawn, noon, dusk and night. Refresh probes sparsely, not per frame. A day in 20-40 minutes reads well; freeze it where a mission needs one light. Connect the clock to what it changes in play: enemy sight range, lamps, patrols, ambience. Baked light cannot follow the sun: bake two or three times of day and blend, or keep sun and sky live and bake only bounce.

## Transitions

Interpolate the state over 10-60 s, stagger effects (wind, then darkening, then rain, then wetness), and expose a debug control to force every state for testing. Profile the worst combination: storm at night with combat.
