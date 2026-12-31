# Workflow: System Integration

Use after separate systems exist, or when effects feel disconnected. Load the engine file and the references of the systems involved.

1. **Event table.** For each important player action write who emits, what data travels, and who listens:

| Event | Emitter (truth) | Data | Listeners |
|---|---|---|---|
| Shot | Weapon state machine | muzzle transform, weapon, zone | sound, flash, recoil, shell, AI hearing |
| Hit | Damage pipeline | hit record, strength | health, reaction, particles, decal, sound, shake, UI |
| Footstep | Animation contact | foot, surface, speed | sound, dust, decal, AI hearing |
| Landed | Motor | fall speed, surface | animation, sound, camera, dust |
| Broken | Destructible | pieces, impulse, material | physics, sound, dust, navmesh, cover |
| Shot passes near | Projectile or ray | closest point, shooter | sound, suppression of AI, slight shake |
| Weapon changed | Loadout | weapon, attachments | handling, hearing radius, HUD, aim camera, save |
| Weather changed | Weather controller | state, blend | light, sky, rain, materials, ambience, wind |

   Then walk the links that make a world feel connected, and take those that fit: surface to footstep and dust; loudness to enemy hearing; weapon weight to turning and switching; wounds to gait and aim; material to penetration and impact; rain and fog to what enemies and player can see; broken cover to navigation; light to being noticed. Each works in both directions of the fight, or it feels like cheating.
2. **One source of truth** per fact. A listener never decides that the event happened, and no two systems compute the same thing on their own timers.
3. **Match the project's mechanism** (signals, delegates, event bus, direct calls); add one only if there is none. Missing listeners or assets must not break gameplay.
4. **Order within the frame:** input, simulation, animation, IK, camera, effects and audio. Fix one-frame lag here, not with offsets.
5. **Shared services:** one owner each for time scale, camera offsets, audio voices, pools, random seeds.
6. **Lifecycle:** pause, slow motion, death, restart, level change, focus loss. Every listener unsubscribes and resets.
7. **Prove it:** log one action with timestamps for all listeners; expect them inside one or two frames, unless delayed on purpose (sound travel, shells).

Then run `workflows/quality-assurance.md` over the chains, not just the parts.
