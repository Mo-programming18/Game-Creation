# Workflow: Character Controller

Load: `references/character-locomotion.md`, `references/game-feel.md`, `references/physics-destruction.md` (Characters section), the engine file.

1. **Set targets as distances and times:** top speed, time to reach it, stop distance, jump height, time to apex, gap length. Derive constants from them.
2. **Separate** input intent, movement state (grounded, air, slide, climb, stunned), motor (velocity and collision), and presentation (animation, sound, effects). The presentation reads state and never drives it, except with explicit root motion.
3. **Ground:** camera-relative direction, acceleration and braking curves, slope projection, step up, snap down, platform velocity.
4. **Air:** jump with coyote time, buffer and variable height; limited air control; gravity shaped by phase; clamp fall speed.
5. **Extras only if the level uses them:** crouch with headroom check, dash, slide, vault, ladder, swim. Each has enter, exit and cancel rules.
6. **Expose events:** step, jump, apex, land(speed), turn, start, stop. Animation, camera, audio and particles subscribe.
7. **Debug view:** velocity, state, ground normal, timers, capsule.

Test course: 15, 30, 45 and 60 deg slopes, steps 0.1-0.5 m, narrow gap, low ceiling, inner corner, moving and rotating platform, ledge for coyote time, long drop. Repeat at 30 and 144 fps: jump height and distance must match.

If the complaint is "floaty" or "stiff", change gravity, acceleration and braking values here before touching animations.
