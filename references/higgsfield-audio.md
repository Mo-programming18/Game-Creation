# Higgsfield Audio Workflow

Preferred generator for sound effects when it is connected. If it is not, or the user declines the cost, go straight to `audio-production.md`; production does not stop here.

## Verify access

Look for connected Higgsfield tools and read their current schemas; names and models change, so the schema wins over this file. When this skill was written (December 2026) the connector offered audio generation, a batch version, a cost estimate and job polling, with a sound-effect use case and a duration in seconds. If a tool search finds nothing, treat Higgsfield as not connected.

## Generate

1. **Estimate and ask.** Generation uses the user's credits. Quote the batch and get a yes. A request that names Higgsfield as the source to use is a yes for a modest batch: keep it small, reuse takes, and report the credits spent. Look for unlimited or free modes first. Start with one test sound per family before the full set.
2. Mark requests as sound effects and use the server's automatic model unless the user or the schema's own guidance points to a specific one. Some dedicated effect models expose WAV output, seeds, negative prompts and several variants per request; those suit games.
3. Submit independent sounds as a batch, then wait for the jobs. Accounts limit how many run at once (8 were allowed in December 2026), so queue the rest. After a timeout, look up the original jobs before resubmitting, to avoid a double charge.
4. Download into the project's audio folder with meaningful names: `sfx_rifle_fire_close_01.wav`.
5. Keep prompt, model and job id in the audio manifest for later regeneration.

## Licensing

Generated audio falls under the user's plan terms. A Higgsfield connector may also offer a **stock sound catalog**. When checked, its terms were per video, one download for one track in one video. Do not ship catalog sounds in a game unless the user confirms that their license covers it. Use generation instead.

## Prompts

Formula: source and action, material, intensity, perspective and space, envelope, exclusions.

- "Single suppressed rifle shot, close first-person perspective, sharp mechanical click and low thump, dry, quick decay under half a second, no music, no voice, no reverb"
- "One leather boot step on wet gravel, medium weight, close, dry, short"
- "Large concrete wall collapse, deep initial crack, heavy rubble tumbling, dust settling, 4 seconds, distant"
- "Steady heavy rain on forest leaves, wide, constant intensity, no thunder, no birds, loopable"

Ask for one event per file and for dry sound; the engine adds the room. Generate layers separately (transient, body, mechanical, tail) for hero sounds such as guns and explosions, so they can vary and react to distance. For repeats make 4-6 variations by changing wording or seed.

## Choose and refine

Run `scripts/audio_qa.py` on the downloads with `--spectrogram` and discard clipped, silent, late or near-identical takes. Judge each survivor against the event: right material, right size, one event only, no added music or voice, no baked-in room. Change one phrase of the prompt at a time. After two or three failed attempts, change the method: layer it with a synthesized or recorded part instead of spending more credits.

Then process, import, position and synchronize as described in `audio.md`.

## If tools exist but not as an integration

When the user can open the Higgsfield site, give them a ready list from the audio manifest: prompt, duration, variations, filename. Wire up the events meanwhile, with sounds from `audio-production.md` in place, so the game is never silent.
