# Weapon Systems and Weapon Audio

One weapon that feels right beats ten that share a template. Finish a weapon fully (mechanics, animation, sound, effects, tests) before adding the next.

## Data, not code

Each weapon is a data record; code reads it. Minimum fields: fire mode and rate, damage with falloff curve, projectile type and speed, spread (base, per shot, recovery, movement and aim multipliers), recoil pattern and recovery, magazine and reserve, reload stage times, equip and holster times, aim time and FOV, sound set, effect set, animation set, surface penetration.

## State machine

`Holstered > Equipping > Ready > Firing > Ready`, with `Reloading (stages)`, `DryFire`, `Inspecting`, `Holstering`. Rules that prevent the usual bugs:

- Only the state machine changes ammunition, and only at a defined moment (magazine seated), never at reload start.
- **Interrupted reloads** resume at the last completed stage: magazine out stays out.
- **Switching** is queued during fire recovery, cancels a reload, and is blocked only for as long as the player can see why.
- **Fire rate** uses an accumulator, so 900 rounds per minute is the same at 30 and 144 fps: `while (timer <= 0) { shoot(); timer += 60 / rpm }`. Cap the catch-up at a few shots.
- A trigger press on empty gives dry fire once, then auto-reload if the option is on.
- Keep a chambered round if the weapon and tone call for it.

## Shot and hit

- **Hitscan** for short-range or arcade weapons. **Swept projectile** (segment cast from last to next position, gravity and drag) for slow rounds, long range, or dodgeable shots. Pool projectiles and give them a lifetime.
- Aim resolution (camera ray, then muzzle ray) is in `camera.md`.
- Return a full hit record: point, normal, surface, body part, distance, direction. Every response reads it.
- Shotgun: pellets in a fixed or lightly randomized pattern, one combined damage number, limited decals.
- Penetration: continue the ray with reduced damage by material thickness, with a limit of 1-2.
- Networked: the server validates; the client shows immediate cosmetic feedback.

## Handling

Give every weapon its own numbers here; shared springs are why weapons feel alike even when damage differs. The model with its moving parts comes from `workflows/blender-weapon.md`.

- **Recoil:** split into camera kick (affects aim, recovers partly), weapon kick (spring, visual only) and spread. A learnable vertical pattern with small sideways noise beats pure randomness. Recover only the part the player did not compensate for.
- **Sway and inertia:** springs driven by look and movement delta: rotate 1-3 deg, stiffness high enough to settle in 0.2-0.3 s; reduce by about 80 percent when aiming.
- **Positioning:** sockets for grip, support hand, muzzle, ejection port, sight. Align the sight with the camera axis when aiming; two-hand IK follows the weapon.
- **Reactions by weight:** heavy weapons get longer equip, larger inertia and slower settle. Do not add drama a real weapon of that class lacks, unless the style is openly arcade.

## Optics and attachments

**A scope in a third-person game** is a short look through the glass, entered from aiming and left the same way. The body stays in the world.

- **The aimed point must not move.** Before the switch, find the point under the reticle; put the camera at the eyepiece; turn it to that same point. Solve it again in every frame of the way, not once at the end. Without this step a shoulder offset of 0.5 m misses by the same amount. Do it again when leaving.
- **Magnification** M gives `fov = 2 * atan(tan(base / 2) / M)`. Look speed follows `tan(fov / 2) / tan(base / 2)` times the player's own scope setting.
- Move in 0.15-0.25 s: camera to the eye, then lens picture, then the character hidden. Swap at the moment when the edge of the scope covers the view. The straight way from shoulder to eye can cut a corner although both ends are free: cast from the eye to the travelling camera and stop short of what it meets.
- The picture inside: dark tube edge with slight eye shift from sway, thin reticle with holdover marks if bullets drop, no distance blur that hides targets. Sharpness must hold: check level of detail, shadow range and fog at the magnified distance, since they were tuned for the wide view.
- **Sway** 0.1-0.3 deg from breath, less when crouched, held still for 3-4 s at the cost of recovery. Recoil lifts the picture; the player brings it back.
- Leave on sprint, reload, vault, roll, weapon change, hit reaction and death. The price of the zoom is the lost surrounding view: keep threat sounds and hit direction clear. In a regular shooter stay at 2-4x, so that it helps at mid range and does not turn the game into sniping.
- Test: the same point under the reticle before, during and after at 5, 30 and 100 m; a shot lands there at each; thousands of random places and view angles, at a quarter, half and three quarters of the way too, never put the camera inside something.

**Attachments** sit on named sockets, are own models with own material, and act through one function that computes final values from base plus parts. Suppressor: smaller flash, own sound, hearing radius cut to about a third, some damage lost at range. Grip or stock: recoil against switch speed. Replace what they cover: a mounted scope hides the iron sight. Changing parts must survive saving, weapon switching and dropping.

## Visual response

Muzzle flash 1-3 frames with random roll and scale, light for the same time, smoke that builds in sustained fire. Eject shells from the port with inherited velocity and spin; pool them and play their sound on contact. Tracers every 3-5 rounds, starting at the muzzle. Impact by surface: decal, particles, sound. See `gpu-particles.md` and `materials.md`.

## Weapon audio

Give each weapon an **identity card** before producing: caliber feel, mechanism, distinctive feature ("dry crack, loud steel bolt", "deep boom, slow pump"). Two weapons should be distinguishable with eyes closed.

| Layer | Character | Play |
|---|---|---|
| Transient | 1-5 ms crack, wide band | Every shot, 4-6 variations |
| Body | 150-3000 Hz blast, 20-80 ms | Every shot |
| Low end | 40-160 Hz punch | Every shot; reduced for others' weapons |
| Mechanism | Bolt, slide, pump at +35-60 ms | First-person and near only |
| Tail | Room or landscape decay, 0.3-3 s | One voice per weapon, restarted, chosen by environment |
| Distant | Low-passed, smeared, tail-heavy | Replaces near layers, cross-faded over 40-120 m |

- **Automatic fire:** do not restart a long file per shot; overlapping tails become mud. Play short shots (`gunshot --dry`) plus one shared `guntail` that restarts with each shot and rings after the last.
- **Handling set:** magazine out, magazine in, bolt or slide, equip, dry fire, aim cloth movement. Trigger each from an animation event, so that an interrupted reload stops them.
- **Shells:** by floor surface, 0.3-0.6 s after ejection, quiet, limited to a few voices.
- **Near miss:** supersonic crack panned to the pass point, then muzzle report delayed by distance / 343 s. Subsonic rounds only whiz. Detection is in `game-feel.md`.
- **Impacts:** by material and energy, separate from the shot, delayed by travel time.
- **Environment:** indoor, outdoor or street tail by zone, see `spatial-audio.md`.

Produce the layers with a generator (`higgsfield-audio.md`) and combine them with `scripts/sfx_master.py`, or with `scripts/synth_sfx.py` (`gunshot`, `guntail`, `weapon`, `shell`, `nearmiss`, `impact`). Never map one gunshot to several weapons, even with pitch changes; `scripts/audio_qa.py` reports files that are the same underneath.

## Tests

Ammunition is right after interrupting the reload at each stage; measured rounds per minute at 30, 60 and 144 fps; reticle against impact at 2, 10 and 50 m; empty, switch, sprint and death while firing; sound, flash and recoil begin in the same frame; ten seconds of full auto stay clear and unclipped; each weapon recognizable by sound.
