# Performance

## Method

Measure, find the limit, change one thing, measure again. Test on target hardware in a release build at the worst reproducible spot. Without that, report results as estimates.

| Target | Frame | Practical budget |
|---|---|---|
| 30 fps | 33.3 ms | about 28 ms |
| 60 fps | 16.7 ms | about 14 ms |
| 90 fps VR | 11.1 ms | about 9 ms |
| 120 fps | 8.3 ms | about 7 ms |

Track the 1 percent low and worst frame, not just the average: players feel spikes.

## Which side is the limit?

Lower the resolution to half. Much faster means GPU pixel cost. No change means CPU, vertex or draw-call cost. Vsync can hide both, so disable it while testing.

| Limit | Look at |
|---|---|
| CPU game thread | Per-frame scripts, allocations and GC, pathfinding, physics, animation |
| CPU render | Draw calls, state changes, culling, skinned meshes |
| GPU vertex | Triangle count, shadow passes, missing LODs |
| GPU pixel | Resolution, overdraw, shader cost, shadows, post |
| Memory | Textures first, then meshes, render targets, uncompressed audio |
| Hitches | Shader compilation, asset loads, GC, spawning, physics wake-ups |

## Rough budgets per view

Order-of-magnitude starting points; the measured frame time decides. Virtualized geometry changes the triangle rows.

| | Mobile / low web | Mid desktop / web | High PC / console |
|---|---|---|---|
| Triangles | 100-500 k | 1-3 M | 5-10 M |
| Draw calls | 100-200 | 500-1500 | 2000-5000 |
| Hero character | 5-15 k | 20-50 k | 60-150 k |
| Common prop | 200-1500 | 500-5 k | 2-15 k |
| Shadowed lights | 1 | 2-4 | 4-8 |
| Texture memory | 100-250 MB | 0.5-1.5 GB | 3-6 GB |

## Tools in the order they usually pay off

1. Remove work: cull, lower update rate, cache, bake, stop doing invisible things.
2. Reduce count: merge static, instance repeats, share materials, atlas.
3. **LOD:** 3-4 levels, each about 40-50 percent of the last, switching by screen height (e.g. 50, 25, 10 percent, then cull) with dither and hysteresis. Preserve silhouette; include shadows, animation, physics and AI in LOD, not only meshes.
4. Culling: view-frustum culling is automatic in the usual engines if bounds are right and objects are not merged across the level. Gain occlusion through level layout: corners and doors are free culling.
5. Lower shadow distance and casters before map resolution.
6. Half-resolution volumetrics, AO and smoke. Dynamic resolution with a floor.
7. Pool projectiles, effects, decals and sounds. Avoid per-frame allocation.
8. Stagger AI and perception over frames; use spatial grids rather than all-pairs checks.
9. Physics: fewer active bodies, simpler shapes, sleeping, tight layer matrix.
10. **Streaming** for worlds that do not fit: cells of 50-150 m, load ahead by speed and direction, keep a margin so that a border does not load and unload, spread uploads over frames (2 ms at most), keep a low version always present, and move doors, lifts or corners to where a wait can hide.
11. Loading: stream asynchronously, compress textures and geometry, precompile shaders, show the playable part first.

## Stutter on first use

A steady average with single frames of 50-300 ms usually means something is prepared the first time it appears. Look at what the slow frame waited for:

| Sign | Cause | Fix |
|---|---|---|
| Script time short, frame long | Graphics driver or interface layer preparing its first draw | Draw it once, tiny or nearly transparent, while loading |
| Time inside the renderer, shader count goes up | A material or light count not met before | Warm every material in the exact state it is used in: same lights, shadows, sides and patches |
| Time in your own code once | Lazy setup: echo filters, pools, navigation | Build it at load |

Test with a scripted firefight that changes weapons, breaks things and kills, not with a walk. Note which event came just before each slow frame. Test with an empty cache too, as on a player's first start.

## Slower with every load

A level that stutters or grows only from the second load on is not fully gone. Load it five times and write down after each: memory, geometries and textures (in Three.js `renderer.info.memory`), scene objects, physics bodies, event listeners, audio nodes. What rises each time is the leak. Usual owners: listeners and timers without removal, materials and render targets that nobody disposed, physics worlds, a cache keyed by object instead of by name, callbacks that hold the old scene. A level needs one place that frees everything it created, and a test that loads it ten times and compares the counts.

## Recording frame times

`scripts/perf_compare.py` reads JSON lists of milliseconds. Record real time between frames during a scripted route, on the graphics card that players use:

| Engine | How |
|---|---|
| Web | `scripts/browser_test.mjs --frames times.json`, which prints the card in use; or the loop below in the page |
| Unity | `Time.unscaledDeltaTime * 1000` per frame in a development build, or Profile Analyzer |
| Unreal | `stat startfile`, or CSV profiler: column `FrameTime` |
| Godot | `Time.get_ticks_usec()` differences in `_process` |

```js
const t = []; let last = 0;
const step = now => { if (last) t.push(now - last); last = now; t.length < 1800 ? requestAnimationFrame(step) : console.log(JSON.stringify(t)); };
requestAnimationFrame(step);
```

## Quality settings

Four presets when hardware varies. Keep a project's own presets and names if it has them, and fill their gaps. Starting values for a third-person game; measure and move them:

| | Low | Medium | High | Ultra High |
|---|---|---|---|---|
| Aim | 30-60 fps on integrated graphics | 60 on a modest card | 60 on a current mid card | Best image at 60 on a strong card |
| Render scale | 0.6-0.75 | 0.85 | 1 | 1 to 1.5, only while frame time allows |
| Models | LOD one step lower | LOD as made | As made, switched later | LOD0 kept twice as far |
| Textures, hero / rest | 1024 / 512 | 2048 / 1024 | 2048 / 1024 | 4096 / 2048, if memory holds them |
| Shadows | One 1024 map, near only; blobs for characters | 2048, near | 2 cascades of 2048 | 3-4 cascades, soft edges, contact shadows |
| Lights | Sun and ambient, baked rest | 2-4 dynamic, no shadow | 4-8, one with shadow | More, shadows for those near the player |
| Particles | 25 %, no soft edges | 50 % | 100 % | 100-150 %, lit smoke |
| Post | Tone mapping only | + cheap antialiasing, light bloom | + ambient occlusion | + what the scene profits from |
| Animation | Full rate to 10 m, then every 2nd to 6th frame; no cloth | To 18 m | To 30 m, IK near | To 50 m, IK and secondary motion near |
| Characters | Baked beyond 15 m | Beyond 25 m | Beyond 40 m | Beyond 60 m |
| Draw calls, about | 300 | 800 | 1500 | 2500 |

Never tie gameplay to a preset: enemies, cover, visibility, physics rate, input and hit times are equal in all four. Choose the first preset from a short measurement, not from the name of the card, and let the player change it. Ultra High still has a budget: an effect nobody can point out in two screenshots is left out.

## Many animated characters

Cost comes in three parts, so measure which one hurts: animation on the processor, draw calls (one per mesh, material and shadow pass), skinning on the card.

1. One mesh, one material and under about 60 bones per creature; drop fingers and toes that nobody sees.
2. Share the geometry; clone only the skeleton.
3. Update by distance and visibility. Unseen ones only keep time, so that attacks still hit when they should.
4. Beyond the near ones play baked poses in instances. They cannot blend, aim or use IK, so bring a creature back to a real skeleton before it acts.
5. Enlarge the bounds of skinned meshes, or leaping bodies vanish at the edge of the screen.

Measured with 150 lions of 9,746 triangles and 53 bones on an RTX 4050 laptop, Three.js, shadows on: real skeletons 14 ms per frame with 216 draw calls; update budget cut animation from 2.6 to 0.6 ms; baked instances 3.2 ms with 3 draw calls, and the picture was the same.

Compare runs with `scripts/perf_compare.py`: three runs each of the same scripted route, before and after. One run proves nothing, and a display at 60 Hz hides gains in the median.

Protect input latency: a stable 60 with simpler effects beats an uneven 80. After each optimization check that nothing visible or playable broke.
