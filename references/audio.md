# Audio: Planning, Integration and Mix

## Plan from events, not from a sound list

Walk through one minute of play and note every event that should be heard: player actions, contacts, threats, state changes, space, UI. Rank them by how much they tell the player. Fill in `templates/audio-manifest.md`.

Set a **sound identity** in two or three lines before generating: recording perspective (close and dry, or roomy), character (mechanical, organic, synthetic), processing (clean, saturated, lo-fi). Reuse those words in every prompt so the results belong together.

## Choose a source for each sound

Audit what exists first: keep good files, list the poor and the missing. Then decide **per sound**, not once for the game:

| Order | Source | Best for | Guide |
|---|---|---|---|
| 1 | Good files already in the project | Anything | |
| 2 | Higgsfield, only if verified as free for this request | Realistic one-shots, complex events, creatures | `higgsfield-audio.md` |
| 3 | Another connected or installed generator, free to use | Same | Read its schema and license first |
| 4 | Licensed library, or Foley by the user | Footsteps, cloth, props, voices, ambience | `audio-production.md` |
| 5 | Synthesis and layering | UI, whooshes, engines, rain, wind, impacts, weapon layers, distant versions | `audio-production.md` |

A missing service moves you down the table; it never ends the work. Mixed sources are normal: a generated body with a synthesized low end and a recorded mechanism is often better than any one of them. The identity statement and the final processing keep them coherent.

Weapons: `weapon-systems.md`. Rooms, distance and walls: `spatial-audio.md`.

## Clean up files

`scripts/audio_qa.py` measures files (peak, clipping, late start, abrupt end, loop seam, near-duplicates), draws spectrograms and, with `--fix`, writes trimmed, faded and leveled copies. It accepts WAV only.

```
python scripts/audio_qa.py game/audio --spectrogram build/spec --fix build/audio_fixed
```

Late silence counts as input lag: keep it under 5 ms on player actions. It cannot tell whether a sound is convincing, so compare the spectrogram with what the real event should show: impacts start as a full-height vertical line, metal rings as horizontal lines, gunshots have wide-band energy and not one low blob.

Mono for positioned sounds, stereo for ambience, music and UI. Short effects uncompressed or ADPCM in memory; long beds compressed and streamed. Loop at zero crossings or cross-fade the ends; MP3 adds gaps, so use WAV or OGG for loops.

## Integrate

- **Trigger from truth:** foot-contact animation events for steps, the hit result for impacts, the state machine for reload stages. Never separate timers.
- **Surface matrix:** material x intensity chooses the set for footsteps and impacts.
- **Variation:** random without immediate repeat, pitch +-3-6 percent, volume +-1-2 dB.
- **Voice limits:** cap per sound (3-8) and overall (32-64), steal the quietest or oldest, and give threats priority.
- **Ambience:** a stereo bed, plus randomly spaced positional one-shots, cross-faded between zones over 2-4 s. Weather and vehicles follow continuous parameters.
- **Space:** attenuation, occlusion, zones and reverb per `spatial-audio.md`.

## Dynamic mix

Buses: Master, with Music, SFX (weapons, impacts, movement), Ambience, UI, Voice. Leave about 6 dB of headroom and a limiter on master. Rough levels under the loudest weapon: impacts -3 to -6 dB, player steps -12 to -18, ambience -18 to -24. Duck music and ambience under speech and explosions by 3-6 dB with quick attack and slow release. Give each family its own frequency area.

## Coverage

Go through the list and mark each as needed, present or not applicable: footsteps by surface and gait, jump and land, clothing and gear, weapon and handling, impacts, explosions, destruction, vehicles, doors and interactables, weather, water, room tone and ambience, NPC effort and speech, UI, cinematic events, music. Silence should be a decision.

## Test in the game

- **Level:** quiet, typical and busiest scene; nothing important masked; small speakers.
- **Clipping:** watch the master peak during the busiest scene, not only the files.
- **Sync:** log event time against play time; picture and sound within about 30 ms.
- **Space:** walk away, circle the source, step behind a wall, cross a zone border.
- **Repetition:** 60 seconds of walking and of sustained fire.
- **Concurrency:** twenty simultaneous impacts: voice count, frame cost, stealing order.
- **States:** pause, slow motion, mute, tab or window focus loss, missing file.

Replace what fails and test it again. State which sounds nobody has listened to yet.
