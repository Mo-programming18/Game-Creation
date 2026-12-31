# Workflow: Performance Optimization

Load: `references/performance.md`, the engine file, and the reference that owns the expensive effect (rain, water, clouds: `references/environment-effects.md`; particles: `references/gpu-particles.md`; light: `references/lighting-rendering.md`).

1. **Define** target hardware, resolution, frame rate and the problem case. Average, spikes, memory and loading are different problems.
2. **Reproduce** with a repeatable route or scripted camera in a release build. Record frame times of three runs as described in the reference. Note average, 1 percent low, worst frame, draw calls, triangles, memory.
3. **Locate** CPU or GPU, then the pass or function, with the profiler. If no profiler can be run here, add timing in code or have the user capture data; label any guess as a guess.
4. **Fix the largest item** with the least visible loss. Structural fixes (culling, instancing, LOD, pooling, caching) come before turning down quality.
5. **Measure again** the same way and compare with `python scripts/perf_compare.py before.json after.json`, which tells a gain from noise. Keep the change only if it helped; revert if not.
6. **Repeat** until the target is met or remaining gains are small.
7. **Guard:** budget notes in the project, stat overlay, stress scene.

Report as a table: change, before, after, visual effect. Do not claim gains that were not measured.
