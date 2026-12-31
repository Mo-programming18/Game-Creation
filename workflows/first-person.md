# Workflow: First-Person Game

Load: `references/camera.md`, `references/game-feel.md`, `references/audio.md`, the engine file. Movement from `workflows/character-controller.md`.

1. **Look.** Raw mouse input, no smoothing or acceleration, sensitivity independent of frame rate and FOV when zoomed. Clamp pitch to 89 deg. Update the view every rendered frame.
2. **Movement** at human scale: eye height 1.6-1.7 m, walk about 3-4 m/s, sprint 6-7 (faster than life, as is usual without a visible body). Smooth steps and crouching on the camera only.
3. **Viewmodel.** Separate FOV (50-60) and depth handling so it does not enter walls or distort. Give it springs: sway from look, bob from stride, inertia on stops, landing dip. Sprint, inspect, reload and lowered-near-wall poses.
4. **Interaction.** Ray or thin sphere-cast 2-2.5 m, one clear highlight and prompt, generous target size; hands or tool respond.
5. **Presence without a visible body:** surface footsteps matched to stride, cloth and gear foley, breathing after exertion, shadow or legs if affordable.
6. **Close-up quality.** The player stands next to walls and props: higher texel density, bevels, decals, contact shadows. Spend asset effort at eye level.
7. If there are weapons, follow `workflows/weapon-development.md`, and `workflows/enemy-ai.md` for opponents; recoil goes to view and viewmodel separately, and traces start at the camera.

Check: no nausea triggers (bob, blur, low FOV, forced camera), options exist for each; viewmodel at ultrawide; narrow doors and stairs; interaction with overlapping objects.
