# Workflow: 3D Asset Production

Weapons have their own workflow: `workflows/blender-weapon.md`. So have characters and creatures: `workflows/character-production.md`.

Load: `references/blender-pipeline.md`; `references/materials.md` for surfaces; the engine file for import.

1. **Inventory.** Existing assets worth keeping, stand-ins to replace, missing ones. Fill in `templates/asset-manifest.md` in order of screen time.
2. **Confirm the tool.** Find Blender and run `--version`. Follow the access list in the reference, including the route without Blender.
3. **Style probe.** One asset, complete through to the game. Settle scale, texel density, material approach and export settings before making more.
4. **Build** by script, saving both script and `.blend` in the project. Render from the game camera and correct proportions before detailing.
5. **Surface:** UVs, materials; bake procedural or high-poly detail with `scripts/blender_bake.py`.
6. **Rig and animate** if it moves; check clips with `scripts/blender_clip_report.py`.
7. **Validate and export** with `scripts/blender_asset.py`; fix errors, judge each warning.
8. **Integrate:** replace the stand-in in the real scene, connect collision, sockets, LODs, sounds and effects.
9. **Verify in the game:** beside the player for scale, in game light, walked into, shot at, from far away.
10. Update the manifest status. Only "checked in play" is finished.

Batch related assets in one script with shared materials and helpers; it is faster and keeps the style consistent.
