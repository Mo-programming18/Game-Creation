# Materials and Texturing

## PBR rules

| Map | Color space | Guidance |
|---|---|---|
| Base color | sRGB | No baked light or shadow. Dielectrics about 30-240 in sRGB 0-255; charcoal near 40, snow near 240 |
| Metallic | Linear | 0 or 1; in-between only for dirt, rust and transitions |
| Roughness | Linear | Carries most of the realism; vary it. Uniform roughness is the usual cause of a plastic look |
| Normal | Linear | Tangent space. glTF, Unity, Godot, Three.js expect +Y (OpenGL); Unreal expects -Y (DirectX). Flip green when crossing |
| Occlusion | Linear | Affects indirect light only |
| Emissive | sRGB x intensity | Needs bloom or real light nearby to be believed |

Pack occlusion, roughness and metallic into R, G, B (the glTF layout is G = roughness, B = metallic, R = occlusion). Unity's lit shaders use a different packing with smoothness in alpha, so convert.

A wrong color space is the most common texture bug: washed-out or too-dark data maps, wrong gloss.

## Making a surface believable

Layer in this order: base material, large-scale variation, edge wear, cavity dirt, a story detail (leak, scratch, label).

- **Edge wear:** from curvature or bevel masks, broken with noise, strongest where hands and impacts reach. Uniform white edges look procedural.
- **Bevels:** real edges catch light. Use weighted normals and small bevels on low poly; often a better gain than a texture.
- **Macro variation:** low-frequency tint and roughness noise in world space hides tiling.
- **Wetness:** lower roughness, darken base color of porous materials (x 0.5-0.8), flatten normals where water pools.

## UVs and texel density

Choose one density per project: about 512 px/m for third person, 1024 for first person, 256 or lower for backgrounds. Keep it consistent; mixed density reads as a mistake sooner than low density does. Leave 4-8 px padding at 1K, place seams on hard edges, and give baked-light objects a second non-overlapping UV set.

- Trim sheets and tileables for architecture, unique bakes for hero props, atlases for small props.
- Triplanar projection for cliffs and generated meshes: 3x samples, so not everywhere.

## Depth inside a surface

Try a normal map first. **Parallax occlusion** marches a height map in tangent space: 8-32 steps, more at grazing angles, depth 1-4 cm, faded out beyond 10-15 m; edges of the mesh stay flat. **Displacement** moves real vertices and changes the outline, so it needs dense geometry (`procedural-generation.md`).

## Splatting

Blend 4 (up to 8) terrain layers with a weight map. Height-based blending makes sand fill the cracks between stones:

```
h = height_i + weight_i
b = max(h_i - (max(h) - blendDepth), 0)
color = sum(color_i * b_i) / sum(b_i)
```

Drive automatic weights from slope and altitude, then paint paths by hand.

## Decals

Use for bullet holes, leaks, cracks, markings. Deferred/projected decals conform to surfaces; mesh decals suit forward renderers. Orient by surface normal, rotate randomly, pool with a cap (64-256), fade the oldest, stop them wrapping across sharp angles, and offset or bias depth to avoid flicker. Choose the decal, particle and sound by the physical surface type that was hit.

## Cost control

- Share materials; use instance parameters rather than unique materials.
- Transparency is expensive through overdraw. Alpha test for foliage, and trim cards to the silhouette.
- Compress: BC7/BC5 on desktop, ASTC on mobile, KTX2/Basis on web. Always mipmap 3D textures; anisotropic 4-8x on ground.
- 2K for hero assets, 1K for typical props, 512 or less for small ones. Raise only if the texel density demands it.
- Watch shader permutations: feature toggles multiply compile time and cause hitches; precompile or warm up.
