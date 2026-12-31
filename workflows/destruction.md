# Workflow: Destruction

Load: `references/physics-destruction.md`, `references/gpu-particles.md` (Destruction particles), `references/audio.md`, the engine file.

1. **Say what destruction does for play:** cover loss, new path, reward, spectacle. This sets which objects break and at which level.
2. **Classify objects** as cosmetic, swap, pre-fractured or structural. Expect most to be the first two.
3. **Prepare pieces** with Blender: closed mesh, inner material, 8-20 pieces for props and 20-60 for walls, convex colliders. Run `scripts/blender_fracture.py`, and use its neighbor data for structural support.
4. **Break logic:** threshold, damage stages, swap in the same frame, velocity inheritance, impulse at the hit point.
5. **Sell the event:** crack sound, layered by material, dust body, chips, debris impacts by material and size, decal on the floor, restrained shake.
6. **Clean up:** debris cap, sleep, fade. Update navigation, cover and light.
7. **Reset and save:** broken state restored on restart and load.

Check: intact and fractured meshes align without a visible jump; hits from all sides; explosion next to twenty breakables; pieces never trap or kill unfairly; nothing explodes from overlapping colliders on the first frame.
