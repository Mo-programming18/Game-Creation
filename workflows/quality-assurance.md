# Workflow: Quality Assurance

Testing means running the thing and observing it. Reading code is review; it finds faults but proves nothing works.

## Get the strongest evidence available

1. Play it: engine play mode, or the build in a browser, with scripted or real input; screenshots or video frames inspected.
2. Automated in-engine tests or headless simulation: positions, states, event times, counts. Web games: `scripts/browser_test.mjs`.
3. Isolated logic tests, asset validators (`scripts/blender_asset.py`, `scripts/audio_qa.py`).
4. Compile, type check, lint.
5. Review only.

Use the highest level this session permits, and name the level in the report. When the engine cannot run here, add a small test scene or debug hook, and give the user a play-test script of at most ten steps with expected results.

## Status words

| Word | Means |
|---|---|
| Verified | Ran it and saw the expected result; evidence exists |
| Implemented, not verified | Code or asset is in place, never seen running |
| Partial | Works with named gaps |
| Blocked | Needs access, tool, license or decision; says which |

Only "Verified" may be described as working or complete.

## Procedure

1. Write expected results before running, in `templates/test-plan.md`; for ULTRA work score the gates in `templates/quality-report.md` as well.
2. **Happy path**, then **interrupt** each action halfway, then **edges** (wall, ledge, zero ammunition, no target, many targets), then **stress** (worst scene), then **time** (30 and 144 fps, pause, slow motion, ten minutes), then **lifecycle** (death, restart ten times, reload).
3. **Regression:** the list of what worked before you started.
4. **See and hear:** fixed viewpoints before and after; animation at quarter speed; audio checks from `references/audio.md`. For qualities you cannot perceive in this session, ask the user about specific items.
5. For a failure: reproduce, find the cause, fix, rerun that test and its neighbors. After two failed fixes, stop and question the diagnosis.
6. Remove temporary logs and cheats, or put them behind a debug flag.

Finish with a clean start: fresh launch, no errors or warnings in the log caused by the change, first minute of play as a new player.
