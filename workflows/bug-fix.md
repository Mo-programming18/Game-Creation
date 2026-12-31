# Workflow: Diagnose and Repair

Load: the engine file and the reference of the system that shows the symptom. If the fault appears only while another system is active (the camera, but only in the scope), that system's reference too. Faults of movement and animation, such as sliding feet, go to `workflows/character-animation.md`, which has its own table of causes. For models, textures and clips that arrive broken: `references/blender-pipeline.md` and `scripts/glb_check.py`.

1. **Reproduce** with exact steps, and make it cheap to repeat: a test, a fixed seed, a debug spawn, a recorded input. If it will not reproduce, add logging at the suspected boundary and say so; do not guess a fix.
2. **Narrow it down.** Last version that worked, one system off at a time, one frame at a time. Print the values that should be true at each boundary (input, state, animation, render) and find the first that is wrong.
3. **Name the cause** in one sentence that explains every symptom, including why it did not always happen. If a symptom is left over, the search continues.
4. **Look for relatives:** the same pattern elsewhere in the code.
5. **Fix at the source,** as small as possible. A clamp, a delay or a retry in a later system hides the fault.
6. **Prove it:** the test from step 1 fails without the fix and passes with it. Then the neighbors.
7. Keep the test, remove the logging, and report cause and proof. If the job keeps a ledger, enter it there.

| Symptom in games | Look first at |
|---|---|
| Only at high or low frame rate | Values per frame instead of per second, integration order, one-frame input windows |
| Only the second time | State not reset, listener added twice, pooled object returned dirty |
| Slow only from the second load on | The first level is still in memory: compare counts of objects, listeners, textures and sounds after each load. See "Slower with every load" in `references/performance.md` |
| Model has no textures, or is grey | Procedural nodes do not export: run `glb_check.py model.glb --need-textures`, then bake. If the file has them: path, color space, or a loader without the needed decoder |
| Model has the wrong size, turned, or without its parts | `glb_check.py model.glb --size X,Y,Z --need-nodes NAMES`; unapplied scale, axis, names changed by the exporter |
| Only in the build | Load order, stripped or case-sensitive paths, missing assets, debug-only code with effects |
| Jitter | Camera and body updated at different rates, two writers for one transform, missing interpolation |
| Falls through floors | Step too long for the speed, thin collision, teleport without a sweep, scaled collider |
| Hit misses what the reticle covers | Ray from the wrong point, stale matrix, recoil applied before the shot, a hidden collider |
| Sound cut off or doubled | Voice limit, event fired by two listeners, source destroyed with its object |
| Grows slower with time | Objects never freed, growing lists, sleeping bodies woken every frame |

After two failed fixes the diagnosis is wrong: go back to step 2 with a new hypothesis.
