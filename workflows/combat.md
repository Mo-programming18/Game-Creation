# Workflow: Combat

Load: `references/game-feel.md`, `references/animation.md`, `references/audio.md`, the engine file. Firearms: `workflows/weapon-development.md`.

1. **Define the decision** the player makes each second: spacing, timing, resources, target choice. If one move wins always, no polish helps.
2. **Data-driven moves:** startup, active, recovery, cancel windows, hit shape, damage, stagger, hit stop. First set as a sketch: light 6-10 / 3-4 / 12-18 frames, heavy 16-24 / 4-6 / 24-36.
3. **Hit detection:** sweep the weapon between frames, only in active frames, one hit per target per swing, team filter.
4. **Damage pipeline:** a single hit event with attacker, victim, point, normal, direction, strength, surface. Health, reaction, effects, audio, camera and UI all listen to it.
5. **Defense:** dodge with clear invulnerability frames, block, parry with generous timing. Buffer them as well as attacks.
6. **Movement in attacks:** step toward the target with warping limits, soft lock by input direction.
7. **Enemies:** readable silhouettes and wind-ups (400-800 ms, plus a sound), distinct roles, recover windows, limited simultaneous attackers, off-screen cues. Behavior: `workflows/enemy-ai.md`.
8. **Layer the impact:** hit stop, reaction, spark or dust, sound, small shake; scaled by strength.
9. **Balance** with time-to-kill, hits to die, and stamina per encounter.

Check: input queued in every phase; interrupt and death during an attack; walls and slopes; multiple attackers; hits visible in slow motion match the blade; damage equal at 30 and 144 fps.
