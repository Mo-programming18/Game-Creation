# Workflow: Procedural World

Load: `references/procedural-generation.md`, `references/gpu-particles.md` (Instancing), `references/performance.md`, the engine file.

1. **Decide what varies and why** it matters for play. Fix what must not: critical path, landmarks, difficulty curve.
2. **Generate data before visuals.** Produce a 2D debug image or text map from a seed. Inspect 20 seeds side by side; it is quicker than walking them.
3. **Constraints and validation:** reachability, spacing, slope, size, resource counts. Automated test over 100-1000 seeds with failure rate and worst time.
4. **Geometry:** chunks, seams, normals, collision, LOD.
5. **Dress:** biome materials, scatter, authored set pieces in reserved places.
6. **Stream:** load ring by distance, budget per frame, hysteresis on unload, player edits saved as differences by seed.
7. **Direct:** pacing pass for enemies, rest and reward.

Check: same seed gives the same world twice and in different load orders; no cracks between LODs; fast travel does not outrun loading; memory level after 10 minutes; no seed blocks the objective.
