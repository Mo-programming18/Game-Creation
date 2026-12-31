# Workflow: Camera

Load: `references/camera.md`, the engine file.

1. **List situations:** explore, sprint, aim, melee, tight interior, vista, vehicle, dialog, cutscene. For each: what must be visible, what the player controls.
2. **Fix the basics first:** update order, interpolation, collision. Effects on top of jitter only add noise.
3. **Tune the default preset** in the grey-box until it disappears from attention for five minutes of play.
4. **Add contexts as data presets** with priority and blend times, triggered by state or volumes.
5. **Add effects** (shake, FOV kick, look-ahead) as clamped offsets with a strength setting.
6. **Cinematics,** if wanted: shot list with purpose, lens, length and subject; block with simple cuts; then moves, focus and light. Provide a skip and a clean return to control.

Check: back against a wall, in a corner, under a low ceiling, fast 180 turns, foliage and thin poles, slopes, falls, teleport and respawn (snap without a blend), 30 and 144 fps, ultrawide and portrait if supported. No context may flicker when the player stands on a zone border.
