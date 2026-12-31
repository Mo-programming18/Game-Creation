# Workflow: Sound Design

Load: `references/audio.md`, the engine file. Then as needed: `references/higgsfield-audio.md`, `references/audio-production.md`, `references/spatial-audio.md`, `references/weapon-systems.md` (weapon audio).

1. **Inventory** audio code, buses, files and events. Run `scripts/audio_qa.py` on the existing files and listen or look. Mark each: keep, improve, replace, missing. Extend the current audio manager instead of adding another.
2. **Event list** by priority, using the coverage list in the reference, in `templates/audio-manifest.md`.
3. **Sound identity** in two or three lines, agreed with the visual style; one identity card per weapon or vehicle.
4. **Wire events first,** with quick synthesized sounds. Timing problems appear before anything is spent, and the game is never silent.
5. **Pick a source for each sound** from the table in the reference. Verify access to a tool before planning around it. A tool that is missing, refused or poor sends that sound to the next row, not to the backlog.
6. **Produce one per family,** place it in the game, judge it in play, adjust, then produce the rest with variations.
7. **Process** with `scripts/sfx_master.py` and **check** all files with `scripts/audio_qa.py`. Replace those that fail.
8. **Implement** variation, attenuation, occlusion, zones and tails, voice limits, ducking.
9. **Mix and test in play** with the list in the reference; replace weak sounds and retest.
10. Update the manifest status.

You may not be able to hear the result. Verify what can be measured (spectrogram, peak, event timing in logs, voice counts), then ask the user to judge character and balance, naming the specific sounds you are unsure about. Never call a sound realistic that nobody has heard.
