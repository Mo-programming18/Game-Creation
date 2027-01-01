# Workflow: Character and Creature Production

From an idea, or a poor model, to a character that moves in the game. For smoother motion of an existing character use `workflows/character-animation.md`.

Load: `references/rigging.md`, `references/mesh2motion.md`, the engine file. For animals, monsters and giants `references/creature-animation.md`; for making the body `references/blender-pipeline.md`.

1. **Decide the route** before opening a tool. Write one line per answer:

| Question | Leads to |
|---|---|
| What must it do in the game: which moves, seen from how far, how many at once? | Clip list, bone and triangle budget |
| What does the project have: body, skeleton, clips, animation code? | Keep what is good; the existing skeleton wins |
| Is the body usable: closed, scaled, loops at joints? | If not, Blender |
| Does a library rig have the same limbs? | Mesh2Motion. If not, own rig |
| Which moves does no library have? | `scripts/glb_motion.py` or Blender by hand |
| How many on screen? | Real skeletons, update budget or baked crowd |

Take the shortest route that answers all of them. A project with a working rig and one missing attack needs one clip, not a new pipeline.

2. **Body** in Blender: silhouette first, then detail, UVs, materials. Feet at 0, facing front, limbs apart.
3. **Skeleton:** fit, look at front, side and top pictures, correct joints, check bending at 90 degrees.
4. **Clips:** preview library clips on this body, take those that suit, stretch for size, write the missing ones. Measure speeds with `scripts/blender_clip_report.py`.
5. **Check the file:** `scripts/character_check.py` and `scripts/glb_check.py`. Errors stop here; each warning gets a look.
6. **Integrate** into the existing animation code. Only where a Three.js project has none, start from `templates/character-animator.mjs`. Hang steps, blows and sounds on clip times, not on timers.
7. **Validate in the running game,** see "Characters" in `workflows/quality-assurance.md`.
8. **Optimize** by measurement with the most characters the game will show: `references/performance.md`.

In an existing game change one character first, keep its name, size, collision and events, and run the old tests before the next one.
