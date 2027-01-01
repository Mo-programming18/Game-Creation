# Workflow: Improve an Existing Game

For a single fault use `workflows/bug-fix.md`.

In ULTRA MODE `workflows/ultra-mode.md` leads; take steps 2 (map), 5 (decide per system) and 6 (one at a time) from here.

Load: the engine file, plus the references for the systems you will touch.

1. **Protect the baseline.** Check version control status, or make a dated copy when there is none; do not mix your work with uncommitted user changes. Run the game and record what works, frame time and current errors.
2. **Map it.** Run the inspector, then read architecture, scenes, player, rig and clips, animation, camera, physics, combat, AI, input, light and materials, effects, audio and dependencies. For larger jobs fill in `templates/project-analysis.md`, giving each system one verdict.
   Characters: run `scripts/character_check.py` and `scripts/blender_clip_report.py` on their files, and list which moves are missing, poor, never played or broken. Replace only those.
3. **Turn the request into observations.** "Make it more realistic" becomes a list such as: feet slide at jog speed, no contact shadows, one footstep sound. Reproduce each one.
4. **Rank by player impact over cost.** Bugs and input feel, then readability, animation, light, sound, extra effects. Vague requests: choose the top 3 to 5 and state what you left out.
5. **Decide per system:** keep, tune (values), extend (add to it), or replace. Replace only if it cannot support the goal; keep its public interface so callers survive.
6. **Change one system at a time** and run the game after each. Keep user-tuned values, names and folder structure. Do not reformat unrelated files.
7. **Regression check:** everything in the step 1 list still works, no new errors, frame time not worse than agreed.
8. Report before and after.

Traps: fixing the symptom in a second system (camera smoothing to hide movement jitter), parallel duplicates of an existing manager, upgrading engine or packages along the way.
