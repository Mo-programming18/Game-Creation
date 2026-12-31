# Audio Production Without a Generator

Used when no AI generator is available, affordable or good enough. Aim for sounds that hold up in the game, not placeholders: a lone filtered noise burst or a bare sine is not finished work.

## Synthesis

`scripts/synth_sfx.py` renders layered one-shots and seamless loops: weapons and handling, shells, near misses, footsteps on eight surfaces, impacts, explosions, collapses, cloth, whooshes, doors, thunder, UI, rain, wind, water, engines. It needs numpy; if the system Python lacks it, use the one inside Blender's installation (`<version>/python/bin/python`).

```
python scripts/synth_sfx.py --list
python scripts/synth_sfx.py footstep --preset gravel --variations 6 --intensity 0.7 --out game/audio/steps
python scripts/synth_sfx.py --batch audio_jobs.json --out game/audio
```

Batch files are lists such as `[{"sound": "gunshot", "preset": "rifle", "variations": 5, "folder": "weapons"}]`, so the whole set can be rebuilt. `--distance` makes far versions; `--space` bakes in a room when the engine has no reverb.

**How good is it?** Strong for UI, whooshes, weather, engines, debris and distant layers; serviceable for impacts, steps and stylized or mid-realism guns; weak for voices, animals, crowds and close-up realistic foley. Say so, and mark weak ones in the manifest for replacement.

### Making it better

1. **Think in causes.** What strikes what, what rings, what is loose, where is it? One layer each: contact (1-10 ms), body (10-150 ms), resonance (modes of the object), debris or friction, space.
2. **Noise over tones.** Real impacts are mostly shaped noise; pitch sweeps beyond a hint sound like drum machines.
3. **Unrelated partials.** Struck objects ring at non-harmonic ratios, high ones die first. Harmonic ratios sound like instruments.
4. **Irregularity.** Vary time, level and tone of every grain and shot.
5. **Shape:** saturate the sum of the layers lightly to glue them, high-pass at 25-40 Hz, cut 200-400 Hz if boxy, 2-5 kHz for presence.
6. **Compare** the spectrogram and octave balance (`bands` in the JSON report of `scripts/audio_qa.py`) with a known good recording, when the project has one, and correct the largest difference first.
7. For a small fix the stock presets are fine. When sound is a main part of the work, copy the script into the project and add presets, or every game will sound alike.

## Foley

Best route to realistic movement and handling, needing only a phone and a quiet room. Give the user a short shot list: action, material, takes (8-10), distance (20-30 cm), leave 1 s of silence between takes, record WAV or the highest quality, avoid automatic gain. Useful stand-ins: leather glove for cloth and wings, cornstarch bag for snow, gravel tray, celery for bones, stapler and door latch for weapon mechanisms.

Process: cut takes, remove noise gently, trim, equalize, layer with synthesized low end, export variations. Read-only sources stay untouched; write new files.

## Libraries

Check that the license allows use inside a distributed game, what credit it asks for, and whether it is per project. CC0 is simplest; CC BY needs a credits entry; NC excludes commercial games. Record source, author, license and link in the manifest. Ask before downloading, and never take audio out of films, other games or video sites.

## Process with what is there

`scripts/sfx_master.py` does this for generated, recorded and synthesized takes alike: it cuts takes at silences, aligns layers at their onsets, equalizes, saturates, levels and writes variations from a JSON recipe, so the whole set can be rebuilt. `spaces` renders impulse responses for the profiles in `spatial-audio.md`.

Pitch a sound down 3-7 semitones for size, reverse for a rise, layer two materials for a third, stretch for ambience, convolve for a space. Use ffmpeg or SoX when installed, numpy otherwise, or the engine's own effects at run time, which save files. Two processed copies of one recording are still one sound: use different sources for things the player compares.
