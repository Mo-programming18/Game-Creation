# Workflow: Realistic Character Animation

Load: `references/character-locomotion.md`, `references/animation.md`, the engine file; `references/creature-animation.md` for anything that is not human; `references/rigging.md` when clips come from another skeleton. If clips must be made or repaired, `references/blender-pipeline.md`.

1. **Inspect** controller, rig, clip list, state graph. Capture idle, start, walk, run, turn, stop, jump, land from the side at quarter speed.
2. **Find the cause** with the table in `references/character-locomotion.md`: physics, acceleration, clip quality, blending, root motion, IK or synchronization. Name it before changing anything.
3. **Measure the clips** with `scripts/blender_clip_report.py`, match them to movement speed, fix loops and foot phase. If clips are missing or poor, go through that reference's sourcing list now. Then look again; this step alone often removes most sliding.
4. **Transitions:** starts, stops and pivots; inertialize or blend with synchronized phase.
5. **Body coordination:** turn rate, counter rotation, additive lean, look-at.
6. **Ground contact:** foot IK with pelvis offset, then foot lock.
7. **Secondary:** breathing, overlap, spring bones, cloth on hero pieces.
8. **Physical reactions:** directional hits, landing scaled by speed, ragdoll at death.
9. **Hook up events** for footsteps, effects and gameplay windows.

Add layers one at a time with a toggle for each; when something looks wrong, you can find out which layer did it. Stop when the next layer is invisible from the gameplay camera.

Check: foot drift under about 2 cm during stance, no knee pop on stairs, no pop when interrupting any state, crowd cost at the expected character count.

Documenting or enabling a technique is not the goal: the character on screen must move better than in the first capture. Compare both, and report what still looks wrong.
