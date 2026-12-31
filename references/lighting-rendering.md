# Lighting and Rendering

## Order of work

Tune in this order, since each step changes the look of the next:

1. Neutral materials and correct color space.
2. Exposure and tone mapping.
3. Key light: direction, color, intensity, shadow.
4. Sky and image-based fill.
5. Practical lights, emissives.
6. Fog and atmosphere.
7. Bloom, grading, other post.

Fixing darkness with bloom or grading hides a problem in steps 2-4.

## Composition

Light guides the player: brightest or warmest area marks the route, enemies separate from the background in value. Use one dominant source, contrast of warm against cool, and keep shadows readable. Test in greyscale at thumbnail size.

## Image-based lighting

An HDRI, prefiltered into diffuse irradiance and specular mips, grounds PBR materials; metals look black without it. Match the sun's direction and color to the key light, and remove or clamp the sun in the HDRI if the engine also has a directional light, or there will be double highlights. Use local reflection probes with box projection in interiors; otherwise rooms reflect the sky.

## Shadows

- **Directional cascades:** 3-4 on desktop, 1-2 on mobile. Restrict the distance (50-150 m) before raising the resolution. Snap cascades to texels to stop shimmer.
- **Bias:** too low gives acne, too high detaches the shadow. Use normal bias plus slight depth bias. Small near/far range gives precision.
- Fit web shadow cameras to the play area and follow the player in texel-sized steps.
- Add contact shadows or ambient occlusion where feet and props meet the floor; a missing contact shadow makes things float.
- Point lights cost six faces. Limit shadowed local lights to a few; fade out by distance; cache static ones.

## Dynamic lights

Physical falloff with a finite radius. Use forward+ or deferred when many are visible. Muzzle flash: 1-3 frames, unshadowed or a single shadow, warm, slight random intensity. Lightning: 2-4 flashes over 0.2-0.5 s using directional light and sky, thunder delayed by distance / 343 m/s, and a reduced-flash setting.

## Atmosphere

- **Rayleigh scattering** (proportional to 1/wavelength^4) makes the sky blue and sunsets red; **Mie** makes the glow around the sun. Use the engine's atmosphere model or an analytic sky before writing one.
- **Golden hour:** sun 4-10 deg elevation, about 3000-4000 K against a cool blue fill, long soft shadows, light haze. Expose for the highlights.
- **Fog** adds depth and hides draw distance. Tint toward the sky at the horizon; height fog for valleys.
- **God rays:** screen-space radial blur is cheap but fails when the sun is off screen. Froxel volumetrics handle many lights; mesh cones suit a fixed window or lamp.

## Ray marching

Used for volumes, clouds and SDF shapes. Limit cost with half or quarter resolution, blue-noise jitter with temporal accumulation, early exit at low transmittance, and depth-aware upsampling. SDF sphere tracing: advance by the distance, cap steps (64-96), relax epsilon with distance.

## Ray tracing

Consider only if target hardware supports it, a denoiser exists, and a specific effect is worth it (reflections, soft contact shadows, GI). Pick one effect, offer a raster fallback and a setting, and keep acceleration-structure updates low.

## Post-processing

Typical order: AO, then opaque and transparents, temporal AA, depth of field, motion blur, bloom, exposure and tone map, grading, sharpening, grain, UI. Engines differ, so check theirs.

- **Tone mapping:** ACES-style is contrasty and shifts saturated brights; AgX or a neutral curve holds hue better. Apply once only: a common bug is tone mapping in both material output and post chain.
- **Bloom:** energy-conserving, threshold near or above 1.0 in HDR, low intensity (0.03-0.15 where normalized). Only bright things glow.
- **Grading:** small lifts, consistent across areas; do not crush gameplay values.
- Ambient occlusion subtle and short-range. Chromatic aberration, grain, vignette barely visible or absent.
- Screen-space reflections lose data off screen; blend into probes.
- UI is drawn after post, or it blurs and changes color.
