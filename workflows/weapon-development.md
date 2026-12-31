# Workflow: Weapon Development

Load: `references/weapon-systems.md`, `references/animation.md`, `references/game-feel.md`, the engine file. For melee, use `workflows/combat.md`.

1. **Audit** existing weapon code, model, sockets, clips and sounds. List what is shared between weapons and should not be.
2. **Identity card** per weapon: role, range, rhythm, weight, sound in one line, drawback. If two cards read alike, merge them.
3. **Mechanics in grey-box:** data record, state machine, shot and hit record. Prove rate, ammunition and accuracy by numbers on a target range.
4. **Handling:** recoil, spread, sway, aim, switch. Tune by hitting targets at three distances.
5. **Model** via `workflows/blender-weapon.md`: actual geometry, separate moving parts, sockets. Go on with step 6 only when it is in the character's hands.
6. **Animation:** hold pose, fire, staged reload, empty reload, equip, holster, dry fire. Events mark each stage. Support hand by IK, released while it handles the magazine.
7. **Sound** via `workflows/sound-design.md`: transient, body, low end, mechanism, tails by environment, distant version, handling, shells, impacts.
8. **Effects:** flash, light, smoke, shell, tracer, impacts by surface.
9. **Synchronize:** a single shot event starts sound, flash, recoil and shell. Reload events drive sound and ammunition alike. Verify in a frame-by-frame capture or a time-stamped log.
10. **Victim side:** directional reaction, hit confirm, death.
11. Run the test list in the reference, then add the next weapon as data only. If that needs new code, generalize now.
