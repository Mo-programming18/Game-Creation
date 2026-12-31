# Workflow: Environment and Map Creation

Load: `references/blender-pipeline.md`, `references/materials.md`, `references/lighting-rendering.md`, `references/performance.md`, the engine file. For generated terrain or scatter, `references/procedural-generation.md`.

1. **Purpose.** What happens here, from where to where, in what mood, for how long. Collect metrics from the controller: capsule, jump, step, sprint, cover heights.
2. **Top-down plan.** Routes, choke points, landmarks, sightlines, objectives. Main path plus loops; avoid dead ends without reward.
3. **Grey-box** in engine at real scale. Doors 1.2 m or wider and ceilings 2.7 m or higher in third person, as the camera needs space. Walk it, fight in it, time it. Adjust until it plays well.
4. **Kit list** for `workflows/asset-production.md`. Derive modules, props and hero pieces from the block-out. Record them in `templates/asset-manifest.md`; reuse before adding.
5. **Prove the kit.** Build 2-3 modules, one prop and one material set, assemble one corner to final quality in the engine, check style, scale and cost. Then produce the rest.
6. **Compose.** Large shapes, then medium, then small. Focal point at each decision, layered foreground, middle and background, calm areas between detailed ones. Tell what happened here with clusters of related props.
7. **Ground it:** contact shadows, dirt and debris where surfaces meet, decals, slight rotation, no floating or intersecting objects.
8. **Light and atmosphere** per `workflows/lighting-rendering.md`; ambience and acoustic zones per `references/spatial-audio.md`.
9. **Function:** simple collision, blocked bounds that look natural, navmesh, spawn points, kill volumes.
10. **Optimize:** instances, LODs, culling cells, baked light.

Check: walk every edge while jumping; enemies visible against backgrounds; route readable without markers; screenshots from five player positions, not the editor view; frame time at the densest view.
