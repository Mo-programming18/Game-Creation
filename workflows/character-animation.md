# Workflow: Realistic Character Animation

Load: `references/animation.md`, the engine file. If clips must be made or repaired, `references/blender-pipeline.md`.

1. **Watch it first.** Capture idle, start, walk, run, turn, stop, jump, land from the side at quarter speed. Name each fault using the symptom table.
2. **Audit data:** skeleton, clip list, true clip speeds, root motion, loops, contact events, retargeting scale. Many problems are here.
3. **Match speed to movement**, then fix loops and foot phase. Reassess, since this alone often removes most sliding.
4. **Transitions:** starts, stops and pivots; inertialize or blend with synchronized phase.
5. **Body coordination:** turn rate, counter rotation, additive lean, look-at.
6. **Ground contact:** foot IK with pelvis offset, then foot lock.
7. **Secondary:** breathing, overlap, spring bones, cloth on hero pieces.
8. **Physical reactions:** directional hits, landing scaled by speed, ragdoll at death.
9. **Hook up events** for footsteps, effects and gameplay windows.

Add layers one at a time with a toggle for each; when something looks wrong, you can find out which layer did it. Stop when the next layer is invisible from the gameplay camera.

Check: foot drift under about 2 cm during stance, no knee pop on stairs, no pop when interrupting any state, crowd cost at the expected character count.

Without usable clips, state that limitation early and offer: procedural layers over simple keyed cycles, a stylized or mechanical character, or clips the user supplies.
