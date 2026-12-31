# Character Animation and Motion

Natural motion comes from timing, weight and connection between states. More clips do not fix bad transitions.

## Diagnose first

| Symptom | Usual cause | Fix |
|---|---|---|
| Feet slide | Clip speed does not match movement speed | Speed-matched blend space, stride warp, then foot lock |
| Robotic | Everything starts and stops together, linear curves | Overlap, eased curves, additive breathing and lean |
| Pops | Zero-time transitions, mismatched phase | Inertialization, sync markers |
| Floaty | No anticipation or settle, low gravity | Fix jump values, landing recovery, contact timing |
| Rotates like a turret | Whole capsule snaps to input | Turn rate limit, turn-in-place, hips and spine counter rotation |
| Hands miss props | Retargeting or proportions | Hand IK to grip sockets |

## Layer order

Base locomotion, then transitions, upper-body layer (masked at the spine), additives (lean, aim offset, breath, recoil), procedural warping, IK, secondary motion (cloth, hair), ragdoll blend. IK runs near the end since it corrects the final pose.

## Locomotion and gait

- Author or measure each clip's true speed: stance-foot displacement divided by time. Typical human: walk 1.2-1.6 m/s, jog 2.5-3.5, run 4-6, sprint 6-8.
- Blend by speed and direction with foot phase synchronized (left plant to left plant).
- Play rate may vary 0.85-1.15; past that use **stride warping**: scale foot offsets along the travel direction and lower the pelvis so legs do not overextend.
- Starts, stops and pivots are what reveal quality. Give at least a stop with a settle, and a 180-degree pivot.
- Procedural gait (creatures, robots): plant feet, step when the foot is further than a threshold from its home and its opposite is grounded, arc the swing, lead by velocity.

## Rotation

Quaternions for storage and interpolation; take the short path (negate if the dot product is negative), slerp for large arcs, nlerp for small. Limit turn rate: 360-720 deg/s for responsive characters, less when sprinting.

**Counter rotation:** when the hips turn into strafe direction, rotate spine bones back so the chest still faces the aim, spreading it over 3-4 bones. **Additive lean:** roll from lateral acceleration and pitch from forward acceleration, clamped to 5-12 deg and spring damped.

## IK

- **Two-bone analytic** for arms and legs, with a pole vector that keeps knees and elbows from flipping. CCD or FABRIK for tails and spines.
- **Foot placement:** cast from above each foot; lower the pelvis by the larger downward offset; move feet; rotate to the surface normal (max 30-40 deg); smooth offsets; fade out in the air.
- **Foot lock:** at contact, store the world position and hold it until lift-off; release if stretch exceeds the leg length or the error passes 10-20 cm, blending over 0.1-0.2 s.
- **Hand IK:** weapon follows the dominant hand; the other solves to a grip socket. Fade it off during reload.
- **Look at:** share across eyes, head, neck, chest; limit and delay.

## Transitions

**Inertialization:** switch to the new pose at once and decay the recorded difference (offset and velocity) to zero over 0.1-0.3 s with a quintic or critically damped spring. Cheaper than evaluating two graphs and retains momentum. Cross-fade remains right for long, similar-pose blends.

**Motion warping:** adjust root motion during a marked window so a vault or finisher ends at the target. Keep warps under about 30 percent of the original distance and 45 deg, and never during foot contact.

## Principles in practice

- **Anticipation:** crouch before a jump, short for player actions.
- **Kinetic chain:** force travels ground, hips, torso, shoulder, arm, tool; offset each by 1-3 frames. The basis of convincing punches and throws.
- **Overlapping action:** hands, hair and gear arrive later and settle. Use spring bones.
- **Hang time and landing recovery:** ease near the apex; on landing compress in proportion to fall speed (3-6 frames) and recover over 0.2-0.5 s, cancelable by movement on small drops.
- **Idle life:** breathing, weight shift, occasional fidget with random spacing.

## Physical layers

- **Active ragdoll:** physical bodies follow animation through joint motors; reduce strength near an impact and recover. Keep the pelvis assisted. Expensive and hard to tune: use for hero reactions.
- **Passive ragdoll at death:** copy the pose and bone velocities, apply the impulse to the struck bone, limit joints, sleep after settling, then fade or freeze.
- **Cloth:** few hundred vertices, pinned with painted weights, capsule collision, wind; spring bones for minor pieces; reset upon teleport. Keep a skinned fallback at distance.
- **Feathers and fur:** cards or shells with groom direction, layered by body region, wing feathers as bones fanned by spread. Only for creatures seen up close.

## Sourcing clips

Check the project and engine samples for clips before authoring any. Key simple motions in Blender (see `blender-pipeline.md`). Humanoid mocap cannot be written convincingly from scratch in code: say so, use retargeted licensed clips when the user has them, and improve the rest with procedural layers.

## Cost

Update distant characters at 15-30 Hz with interpolation, drop IK and fingers by LOD, disable off-screen pose evaluation while preserving events, keep 60-100 bones for mobile characters.
