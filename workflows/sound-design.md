# Workflow: Sound Design

Load: `references/audio.md`, the engine file.

1. **Inventory** existing audio code, buses, files, formats and events. Extend the current audio manager instead of adding another.
2. **Event list** in priority order in `templates/audio-manifest.md`, with source, material, space, length, variations and loop.
3. **Sound identity** in two or three lines, agreed with the visual style.
4. **Wire events first** with temporary sounds. Timing problems show up before anything is spent.
5. **Generate one per family,** place it in the game, judge it under gameplay conditions, correct the prompt wording, then generate the rest.
6. **Process:** trim, fade, level, mono or stereo, loop points, names.
7. **Implement** variation, attenuation, voice limits, occlusion, zones, ducking.
8. **Mix** in a typical, a quiet and the busiest scene.
9. Update the manifest with status: generated, integrated, heard in game, pending.

You may not be able to hear the result. Then verify what you can (file length, peak level, event timing in logs, voice counts) and ask the user to judge character and balance, naming the specific sounds you are unsure about.
