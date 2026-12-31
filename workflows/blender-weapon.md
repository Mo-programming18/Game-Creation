# Workflow: Weapon Model in Blender

Load: `references/blender-weapons.md`, `references/blender-pipeline.md` (access and export), the engine file. Mechanics, handling and sound are in `workflows/weapon-development.md`, which calls this one.

Any new firearm, and any weapon that needs a visible redesign, is modeled here. Look for ready models only if the user wants one or Blender cannot be reached; say which.

1. **Verify Blender:** run the executable with `--version`, or query the connected tools. A tool that is listed but does not answer is not available; use the headless route.
2. **Read the game side first:** weapon axis, grip origin, units, socket names, how hands attach, triangle and texture budget, what the old model gets wrong.
3. **Design card:** class, overall length, barrel height above the grip, three features that make its outline unmistakable, materials, parts that move.
4. **Block out** the outline to real dimensions. Compare the side view with the other weapons: tell them apart by silhouette alone before adding detail.
5. **Build the parts** with `scripts/blender_weapon_kit.py`, grouped by what moves together. Save the build script in the project.
6. **Surface:** a material per part, then bake.
7. **Prepare motion:** pivots for each moving group, sockets for muzzle, ejection, grips and sight.
8. **Validate:** the kit's report must be free of errors. Then open the renders and correct what looks wrong. Expect three to five rounds.
9. **Export** and keep `.blend`, script and textures with the project's sources.
10. **Integrate:** replace the stand-in, attach by grip, solve both hands, animate the parts from game events, move muzzle flash and shells to the sockets, retune recoil, connect its sounds.
11. **Test in play** from the gameplay camera: idle, aim, fire, reload, sprint, switch, holstered, dropped. Check hands on grips from both sides, no clipping, right scale beside the body, and the frame cost.

Exporting is step 9 of 11. The weapon is done when step 11 passes.
