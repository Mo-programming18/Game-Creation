# Procedural Modeling, Terrain and Generation

## When to generate

Generate when variety, scale or iteration speed matters. Hand-place when the player will remember the spot. Most good levels are hybrids: generated ground and scatter, authored landmarks and routes. Prefer generating offline (Blender or editor script) and shipping the result; generate at runtime only if the world must differ per play or stream endlessly.

## Rules that keep generators sane

- One seed, passed explicitly; separate random streams per system so adding a tree does not move every house.
- Stages: layout, then structure, then detail, then validation. Each is testable alone.
- **Validate playability** after generation: flood fill or navmesh query from spawn to every objective, slope and gap limits, minimum corridor width. Retry with a derived seed, with a cap and a known-good fallback.
- Budget work per frame (2-4 ms) or use worker threads; upload meshes on the main thread.

## Noise and terrain

| Function | Use |
|---|---|
| fBm (4-6 octaves, lacunarity 2, gain 0.5) | Rolling hills, variation masks |
| Ridged: `(1 - abs(n))^2`, weighted by previous octave | Mountain crests |
| Billow: `abs(n)` | Dunes, puffy shapes |
| Domain warp: `n(p + k * n2(p))` | Breaks grid-like regularity, erosion-like flow |
| Worley or cellular | Cracks, cells, stones |

Compose terrain by frequency: continent mask, mountains masked by it, small detail last. Plain fBm looks like lumpy noise; warping, ridges, terracing and erosion give it structure. Hydraulic erosion (droplet simulation) is worth it offline.

- Compute normals from the height function or central differences on the shared field, so chunk borders match.
- Flatten under roads and buildings with a smooth falloff mask before scattering.
- Chunk 32-128 m with LOD rings; hide cracks with skirts or stitched edges.
- Physics uses the same height data at the detail the player stands on.
- Use a floating origin beyond roughly 5-10 km, or jitter appears.

## Displacement and subdivision

True displacement changes the silhouette and needs dense geometry. Subdivide in Blender, displace, then bake the difference to a normal map for the low-poly version. At runtime use vertex displacement for water, wind and near terrain only. Recompute normals after displacement or lighting stays flat.

Subdivision surfaces: model a clean quad cage, hold edges with support loops or creases, subdivide 1-2 levels for the high poly and keep the cage as the basis for the low one.

## Layout algorithms

| Need | Method |
|---|---|
| Rooms and corridors | BSP, or room scatter + Delaunay + minimum spanning tree + a few loops |
| Caves | Cellular automata, then keep or connect the largest region |
| Tile consistency | Wave function collapse on a modest tile set with constraints; provide backtracking or restart |
| Roads, cities | Graph or tensor field, lots by recursive subdivision, facade grammar |
| Road surface | Spline with width profile, terrain flattened beneath, edge blend, decals; max grade 10-15 percent |
| Mission pacing | Generate a graph of beats first (key before lock), then embed it in space |

## Scatter

Poisson-disk or jittered grid, never pure random, which clumps. Filter by slope, altitude, moisture and distance to paths. Vary scale 0.8-1.2, yaw freely and tint slightly; align trees to gravity, rocks to the surface normal. Place clusters (large, medium, small together) rather than even sprinkling. Render with instancing, see `gpu-particles.md`.

## Modular geometry

Grid 1, 2 or 4 m with origins on a corner or edge, consistent wall thickness, and a kit of roughly 10-20 pieces: wall, corner in/out, door, window, floor, ceiling, trim, stairs, pillar, damaged variants. Cover repetition with props, decals and vertex color, not more unique walls.

Procedural mesh code must output indexed vertices, consistent winding, normals, UVs, tangents if normal mapped, and bounds. Missing bounds cause objects to vanish at screen edges.
