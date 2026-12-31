# Workflow: Gameplay System

For missions, loadout, progression, saving, modes, menus and other rules around the action. Load `references/gameplay-systems.md` and the engine file.

1. **State the decision** that the system gives the player, and what they see in the first ten seconds of using it. No decision, no system.
2. **Find what exists.** Search for the state, the save format, the menus and any half-built version. Extend those.
3. **Impact list:** who reads or writes the same state (HUD, save, AI, tests, other modes)? Everything on it gets a regression check.
4. **Write the data** and its validator, then the pure rules without engine calls, with unit tests for the edges: zero, full, twice, out of order, reload in the middle.
5. **Connect** input, HUD, sound and saving in one thin slice that can be played from the menu to its end screen.
6. **Test the life cycle:** start, pause, die, restart, checkpoint, quit, load, second run. State left over from the first run is the usual fault.
7. **Old saves:** load a file from before the change.
8. **Tune by playing** with the numbers exposed; note time to first success and where it stalls.
9. Finish with `workflows/quality-assurance.md`.
