# Camera Systems

The camera is part of the controls. Decide what the player must see, then frame it.

## Structure

Compute in this order each frame, after character movement and animation:

1. Focus point: a smoothed pivot at chest or head height, not the raw root, so steps and crouches do not jolt.
2. Desired rotation from player input, never smoothed heavily; lag on aiming reads as input latency.
3. Desired position: pivot + shoulder offset + boom length.
4. Collision.
5. Additive effects: recoil, shake, lean, FOV kick. Summed, clamped, never written back into the base state.

Most jitter comes from updating the camera and target on different clocks. With fixed-step physics, interpolate the target's rendered transform and follow that.

## Third-person chase

| Parameter | Exploration | Aim |
|---|---|---|
| Distance | 3-4.5 m | 1.2-2 m |
| Shoulder offset | 0.3-0.5 m | 0.5-0.7 m |
| Vertical FOV | 50-60 deg | 35-45 deg |
| Position half-life | 0.08-0.15 s | 0.03-0.05 s |

- Separate horizontal and vertical smoothing. Follow vertical slowly while airborne, then catch up on landing.
- **Look-ahead:** shift toward velocity by 0.5-1.5 m; damp direction changes.
- **Auto-align** behind movement only after the stick has been idle 1-2 s.
- **Aim parallax:** ray from the camera to find the target point, then ray from the muzzle to that point. Show a blocked marker if the second ray hits something else.

## Collision

Sphere-cast from the pivot to the desired position with radius slightly larger than the near-plane corner distance (0.2-0.3 m). Pull in immediately; ease out over 0.3-0.5 s. Ignore the player and small props. If the boom falls below about 0.6 m, fade the character. Also start the pivot-to-shoulder offset with a cast, or the shoulder position itself can end up inside a wall. The way into a scope needs a cast of its own: see "Optics and attachments" in `references/weapon-systems.md`.

## Shake

Trauma model: events add trauma (0-1), it decays linearly, and offset = `maxOffset * trauma^2 * smoothNoise(time)`. Squaring makes small hits subtle. Use coherent noise, not per-frame random. Rotation reads better than translation in third person; keep it under 1-2 deg in play, 3-5 deg for explosions, and attenuate by distance. Keep the aim ray free of shake.

## Cinematic behavior

- **Context zones** blend named presets (distance, FOV, offsets, damping) with priorities. Blend over 0.4-1.0 s with ease in and out; interpolate around the pivot so the path does not cut through the character.
- **Framing:** a dead zone where the subject moves freely, a soft zone that corrects slowly. Rule of thirds for traversal; centered for symmetry or threat. For two subjects, frame the bounding sphere and limit zoom.
- **Shots:** longer lens for drama and compression, wide for scale and speed. Motivate moves; hold the shot longer than feels necessary.
- **Handover:** start and end cutscenes near the gameplay framing, keep the 180-degree line, and return control before or at the moment the blend ends. Make it skippable.
- Depth of field and letterboxing belong to cutscenes and aiming, seldom to normal play.

## First person

Expose an FOV setting (horizontal 80-105 deg, default about 90 on desktop), separate viewmodel FOV, head bob off or subtle, landing dip 2-5 cm. Smooth step-ups by offsetting the camera and decaying the offset.

## Side, top-down, vehicle

Platformer: platform snapping (update height upon landing) plus look-ahead. Top-down: bias toward the cursor or group center. Vehicle: spring yaw lag, FOV +5-15 deg with speed, look into the turn, horizon stabilization.
