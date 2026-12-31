# Spatial Audio and Acoustics

A sound tells where, how far, and in what kind of space. Those are three separate systems.

## Position

- Mono sources, listener on the camera; in third person place it between camera and character (about 70 percent toward the character) for distance, using camera orientation for direction.
- Large sources (river, crowd, engine of a ship): nearest point on a line or volume, or several emitters, plus spread that widens up close so that they do not flip from side to side.
- HRTF for first-person, VR and headphones; plain panning elsewhere, or as an option. Never apply it to UI, music or the player's own weapon.
- Doppler lightly (0.3-0.6) for vehicles and projectiles. Teleports must reset it.

## Distance

| Source | Full level to | Silent at |
|---|---|---|
| Footstep, cloth | 1-2 m | 15-25 m |
| Speech | 2 m | 25-35 m |
| Impact, door | 2-3 m | 40-60 m |
| Vehicle | 5 m | 120-200 m |
| Gunshot | 5-10 m | 400-1000 m |
| Explosion | 15 m | 1000 m or more |

Use logarithmic falloff for realism, custom curves when gameplay needs a clear cut-off. Besides level, change three things with distance: a **low-pass** (roughly 20 kHz near, 5 kHz at 100 m, 1-2 kHz at 400 m), **direct-to-reverb ratio** (more reverb when far), and for loud events a **separate distant recording** cross-faded in. Delay loud far events by distance / 343 s. `scripts/synth_sfx.py --distance` makes such versions.

## Walls

| Case | Effect | Test |
|---|---|---|
| Occlusion: no direct or indirect path | -6 to -20 dB, low-pass 500-1500 Hz by material | Ray blocked, and no opening nearby |
| Obstruction: direct blocked, room shared | -3 to -6 dB dry only, low-pass 2-4 kHz, reverb unchanged | Center ray blocked, side rays clear |
| Portal: heard through a doorway | Reposition toward the opening, slight low-pass | Room graph or navmesh path |

Cast 1 ray, or 3-5 spread rays for a soft value, at 5-10 Hz per audible source, nearest or loudest 8-16 only. Smooth changes over 0.1-0.2 s. Transmission by material: curtain 0.8, wood 0.5, brick 0.2, concrete 0.1.

## Space

Define zones with an acoustic profile and blend over 0.3-1 s or by portal distance:

| Profile | Early reflections | Decay | Character |
|---|---|---|---|
| Small room | 3-20 ms, strong | 0.2-0.4 s | Boxy, loud shots, extra 3-6 dB of energy |
| Corridor | 8-50 ms, repeating | 0.8-1.2 s | Flutter |
| Hall, warehouse | 20-70 ms | 1.5-3 s | Slow build |
| Tunnel, cave | dense | 2-5 s | Dark, long |
| Street | 35-190 ms, distinct | 1-1.6 s | Slapback from facades |
| Open field | one ground reflection | almost none | Dry, short, no reverb wash |
| Forest | scattered, soft | 0.6-1 s | High end absorbed |

Materials: hard and bare raise brightness and decay; carpet, crowds and vegetation shorten the highs first. **Echo** (a separate repeat later than about 60 ms) is a delay by distance to a cliff or facade, not a longer reverb.

Gunfire shows the difference best. Switch the tail layer by zone in addition to the reverb send: a short dense room tail indoors, a long thin one outdoors. The first shot heard after crossing a doorway should already have the new tail.

**Impulse responses:** decode them at the rate of the output device, since Web Audio refuses a convolver buffer with another rate. Use recordings when licensed, or `scripts/sfx_master.py spaces`. Send only transients and voices to them, keep the send below the dry level outdoors, and cross-fade two convolvers on a change of space; swapping the buffer of one clicks.

**Without zones authored:** cast 8-16 rays from the listener at 2-4 Hz; mean distance gives size, share of misses gives openness, hit materials give brightness. Blend between three or four profiles.

## Engine support

| Engine | Position and distance | Occlusion | Reverb |
|---|---|---|---|
| Unreal | Attenuation assets, spatialization plugins | Attenuation occlusion trace, Audio Gameplay Volumes | Submix reverb, convolution reverb, Audio Volumes |
| Unity | AudioSource 3D curves, spatializer plugins | Own raycast + AudioLowPassFilter | Reverb zones, mixer snapshots |
| Godot | AudioStreamPlayer3D attenuation and filter | Own raycast changing `attenuation_filter_cutoff_hz` and volume | Area3D reverb bus |
| Web Audio, Three.js | PannerNode, PositionalAudio | BiquadFilterNode per source | ConvolverNode with an impulse response, shared send |
| FMOD, Wwise, Steam Audio | Follow the middleware if the project has it | | |

Mixing states: use snapshots for combat, menu, underwater, low health and slow motion. High-priority sounds duck others by a few dB instead of being made louder.

## Tests

Blindfold: can someone point to the source with eyes closed? Same shot in a small room, corridor and field: do they differ clearly? Same shot at 5, 100 and 400 m? Walk past a doorway with a loud room: no jump. Circle a wall corner at speed: no crackle or pumping. Voice count and CPU at the busiest moment.
