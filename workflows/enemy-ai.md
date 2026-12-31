# Workflow: Enemies and NPCs

Load: `references/ai-npc.md`, the engine file. Attack timing: `workflows/combat.md`. Movement: `references/character-locomotion.md`.

1. **Purpose.** What should the player do because of this character? Write its loop in one line: "holds a doorway, retreats when flanked".
2. **Audit** existing behavior, navigation and perception; watch it with debug drawing switched on. Most "stupid AI" is a navigation or perception fault, not a decision fault.
3. **Navigation first:** move between any two points of the level without getting stuck.
4. **Perception and memory,** with visible awareness states.
5. **Behavior:** the smallest set of states that gives the loop. Add position scoring only when plain rules look foolish.
6. **Body:** velocity-driven locomotion, look-at, telegraphs, reactions, barks and footsteps.
7. **Group:** tokens, spacing, shared knowledge.
8. **Fairness and difficulty:** reaction, accuracy ramp, off-screen rule.
9. **Scale:** staggered updates, level of detail, worst-case count.

Check: run the reference's test list, leave agents alone for several minutes, and have the player try to break them with doors, ledges and corners.
