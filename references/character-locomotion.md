# Character Locomotion

How movement states, speeds and clips fit together. Motor values and forgiveness are in `game-feel.md` and `physics-destruction.md`; pose techniques (IK, inertialization, lean) are in `animation.md`.

## Find the true cause

Record the character from the side and log three speeds: commanded, actual capsule, and clip. Then:

| Seen | Test | Cause and place to fix |
|---|---|---|
| Sliding | Actual speed / clip speed is not near 1 | Speed match or play rate |
| Sliding only in blends | Fine at pure clip speeds | Foot phase not synchronized, or wrong blend positions |
| Sliding only on starts and stops | Capsule accelerates before the body | Start and stop clips, softer acceleration, root motion |
| Floating or sinking | Compare lowest foot vertex to ground when standing | Capsule offset, root height, missing foot IK |
| Jitter | Disable animation: does the capsule still jitter? | If yes, update order or interpolation; if no, IK or additive layer |
| Snapping turns | Log yaw per frame | Turn limit, turn-in-place |
| Robotic | Speeds match but it still looks stiff | Clip quality; layers cannot repair a poor base clip |

Fix the first cause in the chain **physics, speed match, phase, transitions, pose layers**. IK on top of a wrong speed makes legs stretch while sliding.

## Measure the clips

`scripts/blender_clip_report.py` reads a rigged file and reports each clip's true travel speed, contact phases, loop gap and play rate for a given game speed. Put those speeds into the blend space, contact phases into footstep events. 

```
blender -b --factory-startup --python-exit-code 1 --python scripts/blender_clip_report.py -- \
  --input game/hero.glb --speed Walk=1.4 --speed Run=5
```

**When the speeds do not match,** by ratio of game speed to clip speed:

| Ratio | Do |
|---|---|
| 0.85-1.15 | Change play rate |
| up to about 1.6 | Lengthen the stride up to 1.4x and leave the rest to play rate |
| above 1.6 | Wrong gait: use a jog or run clip, or lower the game speed if the design allows |
| above 1.6 and no other clip | Stretch both (stride 1.4-1.6x, rate up to 1.35x). The feet hold but the motion looks hurried: say so, and list the proper clip as missing |

Without a warping system, scale the travel of the foot keys in the clip itself, about the hip, and never multiply bone values each frame on top of a paused mixer. Fix diagonal speed first (normalize the input), or ratios differ by direction.

Rerun the report after retargeting to a different leg length: speed scales with leg length.

## States and what each one needs

| State | Reference values (adult) | Must have |
|---|---|---|
| Idle | | Breathing, weight shift, 2-3 variants |
| Walk, jog, run, sprint | 1.4 / 3 / 5 / 7 m/s | Matching clips at known speed, synchronized phase |
| Strafe, backward | 70-80 percent of forward; back 50-60 | 8-direction or 4 plus hip rotation; flip the hips past about 100 deg |
| Start, stop | 0.2-0.5 s | Lean into it, settle after it; stop distance matches clip |
| Turn in place | Beyond 60-90 deg from aim | 90 and 180 deg steps |
| Pivot | Direction change over 135 deg at speed | Plant, lower, push off |
| Jump, fall, land | Apex 0.35-0.5 s | Anticipation 2-4 frames, fall loop after 0.3 s, landing by fall speed |
| Crouch | 40-50 percent speed | Lowered capsule, headroom check, own clips |
| Slide | Enter above jog speed, 0.6-1.2 s | Friction curve, slope influence, exit to crouch or run |
| Climb, vault, ladder | Reach 1-2.5 m | Ledge detection casts, motion warp to the edge, hand IK |
| Carry, injured, exhausted | | Additive or alternate set, only if the game uses it |

Build only states the design needs, each complete with enter, loop, exit and interrupt.

**Momentum:** the center of mass leads. Lean follows acceleration, not speed; sprint needs a longer stop; loads lower acceleration. **Slopes:** shorter stride uphill, lower pelvis and brake downhill, speed 80-90 percent.

## Pick a locomotion method

| Method | When |
|---|---|
| Code-driven capsule + blend space | Default. Responsive, networkable |
| Root motion | Attacks, vaults, heavy or cinematic characters; costs responsiveness |
| Hybrid | Code speed while moving, root motion on starts, stops and actions |
| Motion matching | Large coherent mocap set (minutes of data), engine support, time to tune. Not a cure for few clips |
| Procedural gait | Creatures, robots, spiders; not human realism. Footfalls: `creature-animation.md` |

## When clips are missing

Work down this list, checking license and rig compatibility at each step:

1. Clips already in the project, or on a compatible skeleton there.
2. Engine samples or packs the user owns, retargeted.
3. A connected animation or rigging service. The Higgsfield connector offered auto-rigging and a searchable library of hundreds of humanoid actions when last checked; it costs credits, so leave it out unless this request is verified to be free.
4. Free licensed libraries: name the source and license, and let the user approve the download. Mesh2Motion has nine rigs with CC0 clips: `mesh2motion.md`.
5. Write it: `scripts/glb_motion.py` makes gaits and simple attacks from a description (`creature-animation.md`). Or author in Blender: good for simple, mechanical, creature or stylized motion; blocked from contact, down, passing and up poses, then checked with the clip report.
6. Procedural layers over whatever exists, and say plainly that human realism is limited until real clips arrive.

After import confirm rest pose, scale, root orientation, loop, and that feet touch the floor.

## Tests

All 8 directions at every speed; every transition in both directions, interrupted halfway; 360 deg circle while strafing; stairs and slopes up and down; 30 and 144 fps. Measure drift of the planted foot in world space: under 2 cm per stance. Look at it from the gameplay camera and once from the side at quarter speed.
