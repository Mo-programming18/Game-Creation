# Workflow: ULTRA MODE

Load: `references/development-modes.md`; `workflows/existing-game.md` or `workflows/new-game.md`, whichever fits; then the workflow and references of each gap you decide to close. The result is a better game that can be shown to be better, not a longer change list.

1. **Protect.** Version control or a dated copy of source, assets and settings. Verify the copy before the first edit.
2. **Capture the baseline.** Fixed camera viewpoints, a scripted route, frame time at the worst spot, errors, foot slide, a recording or spectrogram of each weapon. The same script runs again at the end, so save it with the project.
3. **Score** every gate in `templates/quality-report.md` from 0 to 3, each with evidence. No evidence means the score is unknown, not good.
4. **Rank** gaps by how often the player sees, hears or feels them. The hero character, the weapon in hand, the gunshot and the ground come before anything on the horizon. Write down what stays untouched, and why. Enter requirements, tasks and tests in the ledger (`workflows/project-management.md`).
5. **Close one gap at a time:**
   - *Inspect and diagnose:* reproduce it and find the cause.
   - *Research and plan:* reference dimensions, timings, sounds; technique by `references/technique-selection.md`; the number that will prove success.
   - *Create, implement, integrate:* asset, code and every system that must answer the same event.
   - *Test and evaluate:* play it, look at captures at full size, compare with the reference and the baseline.
   - *Refine and verify:* fix the worst remaining flaw, then measure again.
6. **Integrate** with `workflows/system-integration.md`. New parts often break old timing: rerun neighbors after each gap.
7. **Hostile pass.** Go through the captures as a critic and list the ten worst things, whatever their cause. Fix those that a player would notice.
8. **Independent look.** Where subagents exist, give one the build and the user's request, but not your list of changes, and ask what is wrong. Otherwise come back to the captures after other work.
9. **Measure again** with the script of step 2 on target hardware, and fill in the second column of the report.

## Stop rule

Stop when no gate marked critical is below 2 and a hostile pass finds nothing a player would notice; or when what remains needs hardware, tools, licenses or decisions you lack. Then name it. Two refinements in a row without a visible or measured gain also end work on that gap.

## Traps

- Polishing what is easy to polish while the main complaint stays.
- Judging an asset by its validator. Scripts do not see ugly.
- Accepting a render from Blender as proof of the look in the game: lights, tone mapping and texture sizes differ.
- Raising quality with post effects that hide the asset.
- Leaving measurement to the end, when nothing can be attributed.
