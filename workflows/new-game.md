# Workflow: New Game

Load: `references/technique-selection.md`. After step 2 has settled the engine, its file. If the game has shooting in third person, `workflows/third-person-shooter.md` too; every other genre is built from the system references at the step that needs them.

1. **Brief.** One sentence of fantasy, the core loop (do, get, decide), camera, style, platform, session length, win and fail. Assume what was not given and say so. Cut scope to what can be finished well: one level, one enemy type done properly beats five sketches.
2. **Engine.** Honor the user's choice. Otherwise: browser play or quick sharing, Three.js; small team 3D or 2D, Godot; mobile and broad tooling, Unity; high-end realism, Unreal. Consider what is installed here and what you can really run and test.
3. **Skeleton.** Runnable project with fixed-step loop, input map, state flow (menu, play, pause, end, restart), tunables in one place, debug overlay with frame time.
4. **Grey-box loop.** Primitives, real scale, final controls and camera. Play it. Do not go on until moving and the main action feel good; load `references/game-feel.md` and `references/camera.md`.
5. **Vertical slice plan** with `templates/implementation-plan.md`: techniques, assets, sounds, budgets.
6. **Produce and integrate** in slices: player, main interaction, environment, opponents (`workflows/enemy-ai.md`), light, audio. Connect them with `workflows/system-integration.md`. After each one the game runs and looks more finished.
7. **Content and difficulty.** Teach one thing at a time, vary, combine. Check that it can be finished and failed.
8. **Finish:** instant restart, settings (volume, sensitivity, shake), resize and focus loss, controller or touch if targeted, loading state, empty and error states.
9. Test with `workflows/quality-assurance.md`, optimize, report. Include how to run it.
