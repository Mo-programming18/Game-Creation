# Audio: Generation, Integration and Mix

## Plan from events, not from a sound list

Walk through one minute of play and note every event that should be heard: player actions, contacts, threats, state changes, space, UI. Rank them by how much they tell the player. Fill in `templates/audio-manifest.md`.

Set a **sound identity** in two or three lines before generating: recording perspective (close and dry, or roomy), character (mechanical, organic, synthetic), processing (clean, saturated, lo-fi). Reuse those words in every prompt so the results belong together.

## Higgsfield

### Verify access

Look for connected Higgsfield tools and read their current schemas; names and models change, so the schema wins over this file. When this skill was written (December 2026) the connector offered audio generation, a batch version, a cost estimate and job polling, with a sound-effect use case and a duration in seconds. If a tool search finds nothing, treat Higgsfield as not connected.

### Generate

1. **Estimate and ask.** Generation uses the user's credits. Quote the batch and get a yes, unless they already approved spending. Start with one test sound per family before the full set.
2. Mark requests as sound effects and use the server's automatic model unless the user or the schema's own guidance points to a specific one. Some dedicated effect models expose WAV output, seeds, negative prompts and several variants per request; those suit games.
3. Submit independent sounds as a batch, then wait for the jobs. After a timeout, look up the original jobs before resubmitting, to avoid a double charge.
4. Download into the project's audio folder with meaningful names: `sfx_rifle_fire_close_01.wav`.
5. Keep prompt, model and job id in the audio manifest for later regeneration.

### Licensing

Generated audio falls under the user's plan terms. A Higgsfield connector may also offer a **stock sound catalog**. When checked, its terms were per video, one download for one track in one video. Do not ship catalog sounds in a game unless the user confirms that their license covers it. Use generation instead.

### Prompts

Formula: source and action, material, intensity, perspective and space, envelope, exclusions.

- "Single suppressed rifle shot, close first-person perspective, sharp mechanical click and low thump, dry, quick decay under half a second, no music, no voice, no reverb"
- "One leather boot step on wet gravel, medium weight, close, dry, short"
- "Large concrete wall collapse, deep initial crack, heavy rubble tumbling, dust settling, 4 seconds, distant"
- "Steady heavy rain on forest leaves, wide, constant intensity, no thunder, no birds, loopable"

Ask for one event per file and for dry sound; the engine adds the room. Generate layers separately (transient, body, mechanical, tail) for hero sounds such as guns and explosions, so they can vary and react to distance. For repeats make 4-6 variations by changing wording or seed.

### When it is unavailable

1. If the user can open the Higgsfield site, give them ready prompts with duration and filename from the manifest.
2. Reuse project sounds, or synthesize simple UI, whoosh, hum and impact sounds in code.
3. Hook up every event anyway with the final filenames and a safe fallback for missing files, so dropping files in completes the job.
4. Report which sounds are absent. Do not call them done.

## Clean up files

Listen where possible; otherwise check length, peak, silence and clipping, and say it was not auditioned. Trim leading silence to under 5 ms (it reads as input lag), add 2-10 ms fades, high-pass rumble, normalize by family. Example with ffmpeg, if installed:

```
ffmpeg -i in.wav -af "silenceremove=start_periods=1:start_threshold=-50dB,afade=t=in:d=0.003" -ac 1 -ar 48000 out.wav
```

Mono for positioned sounds, stereo for ambience, music and UI. Short effects uncompressed or ADPCM in memory; long beds compressed and streamed. Loop at zero crossings or cross-fade the ends; MP3 adds gaps, so use WAV or OGG for loops.

## Integrate

- **Trigger from truth:** foot-contact animation events for steps, the hit result for impacts, the state machine for reload stages. Never separate timers.
- **Surface matrix:** material x intensity chooses the set for footsteps and impacts.
- **Variation:** random without immediate repeat, pitch +-3-6 percent, volume +-1-2 dB.
- **Attenuation:** by source: footsteps 10-20 m, speech 25, gunshots several hundred with a distinct distant layer. Add low-pass with distance and occlusion.
- **Voice limits:** cap per sound (3-8) and overall (32-64), steal the quietest or oldest, and give threats priority.
- **Ambience:** a stereo bed, plus randomly spaced positional one-shots, cross-faded between zones over 2-4 s. Weather and vehicles follow continuous parameters.
- **Reverb** by zone, smoothly blended.

## Mix

Buses: Master, with Music, SFX (weapons, impacts, movement), Ambience, UI, Voice. Leave about 6 dB of headroom and a limiter on master. Rough levels under the loudest weapon: impacts -3 to -6 dB, player steps -12 to -18, ambience -18 to -24. Duck music and ambience under speech and explosions by 3-6 dB with quick attack and slow release. Give each family its own frequency area.

## Test

Rapid fire, twenty simultaneous impacts, distance walk-away, zone borders, pause, slow motion, mute, missing file, small speakers. Check that sound and picture start within about 30 ms of each other.
