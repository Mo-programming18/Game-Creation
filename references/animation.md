# Character Animation and Motion

Natural motion comes from timing, weight and connection between states. More clips do not fix bad transitions.

## Diagnose first

| Symptom | Usual cause | Fix |
|---|---|---|
| Feet slide | Several possible causes | Start with the table in `character-locomotion.md` |
| Robotic | Everything starts and stops together, linear curves | Overlap, eased curves, additive breathing and lean |
| Pops | Zero-time transitions, mismatched phase | Inertialization, sync markers |
| Floaty | No anticipation or settle, low gravity | Fix jump values, landing recovery, contact timing |
| Rotates like a turret | Whole capsule snaps to input | Turn rate limit, turn-in-place, hips and spine counter rotation |
| Hands miss props | Retargeting or proportions | Hand IK to grip sockets |

## The set a character needs

Idle, walk, run, sprint; jump, fall, land; attack, hit, death; then dodge, block and abilities where the game has them. Give the states ranks: death over hit over dodge over attack over movement. A higher rank interrupts at once, an equal one only in the recovery part. Movement is one continuous blend by real speed, not separate states. Flying, swimming or being wounded is a second movement set with its own entry and exit clips. `templates/character-animator.mjs` does this for Three.js.

**Blending two gaits:** keep both on one shared phase, and derive the playback rate from the blended stride, `speed / sum(weight x clip speed x clip length)`. The mean of both rates is wrong: in a test, feet slid 2.5 m/s halfway between walk and sprint, and 0.2 m/s with the right formula.

**Root motion** suits attacks, vaults and take-offs. Move the character by the clip's travel and keep the mesh in place, or it snaps back at the end.

Animals, monsters, giants: `creature-animation.md`.

## Layer order

Base locomotion, then transitions, upper-body layer (masked at the spine), additives (lean, aim offset, breath, recoil), procedural warping, IK, secondary motion (cloth, hair), ragdoll blend. IK runs near the end since it corrects the final pose.

## Locomotion and gait

States, speeds, measuring and sourcing clips: `character-locomotion.md`.

- Play rate may vary 0.85-1.15; past that use **stride warping**, up to about 1.4x: scale foot offsets along the travel direction and lower the pelvis so legs do not overextend.
- Procedural gait (creatures, robots): plant feet, step when the foot is further than a threshold from its home and its opposite is grounded, arc the swing, lead by velocity.

## Rotation

Quaternions for storage and interpolation; take the short path (negate if the dot product is negative), slerp for large arcs, nlerp for small. Limit turn rate: 360-720 deg/s for responsive characters, less when sprinting.

**Counter rotation:** when the hips turn into strafe direction, rotate spine bones back so the chest still faces the aim, spreading it over 3-4 bones. **Additive lean:** roll from lateral acceleration and pitch from forward acceleration, clamped to 5-12 deg and spring damped.

## Inverse kinematics (IK)

- **Two-bone analytic** for arms and legs, with a pole vector that keeps knees and elbows from flipping. CCD or FABRIK for tails and spines.
- **Foot placement:** cast from above each foot; lower the pelvis by the larger downward offset; move feet; rotate to the surface normal (max 30-40 deg); smooth offsets; fade out in the air.
- **Foot lock:** at contact, store the world position and hold it until lift-off; release if stretch exceeds the leg length or the error passes 10-20 cm, blending over 0.1-0.2 s.
- **Hand IK:** solve the bones that are drawn, not a helper skeleton with other arm lengths, and measure the palm-to-grip distance (under 2 cm). Weapon follows the dominant hand; the other solves to a grip socket. Fade it off during reload.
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

## Slides, dodges, vaults

They move the body faster than the legs could, so the pose must explain it. **Slide:** only from a sprint, 0.6-0.9 s, speed falls from sprint to crouch, hips low, one leg forward, capsule lowered at once and raised only with room above. **Dodge:** a step of 2-3 m in the direction of input, most of the way in the first 0.2 s, ending in a planted foot. **Vault:** measure height and depth of the obstacle first, then warp hands to its edge. All of them sweep the capsule, so that they never end in a wall, keep the camera steady, and can be left early by firing or jumping. Give them a cost or a short recovery, or they replace walking.

## Faces and cutscenes

- **Speech:** 8-12 mouth shapes driven by phonemes or loudness, jaw first, blended over 60-100 ms and 1-2 frames ahead of the sound. Blinks every 2-6 s, eyes lead the head by 0.1-0.2 s, brows on stressed words. Beyond 5 m only jaw and head movement read.
- **Scenes:** block bodies and cameras first, then hands and faces. Start from the pose in which play stopped, inertialize into the first clip and back out of the last. Every scene can be skipped and leaves the same state as when watched.
- Moving clips to another skeleton: `rigging.md`. Choice between state machine, blend trees and motion matching: `character-locomotion.md`.

## Cost

Update distant characters at 15-30 Hz with interpolation, drop IK and fingers by LOD, disable off-screen pose evaluation while preserving events, keep 60-100 bones for mobile characters.
