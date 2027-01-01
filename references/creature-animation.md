# Creature Movement

What makes an animal or monster believable is its footfall, weight and timing, not the number of clips. Choose these before looking for clips, and write what no library has with `scripts/glb_motion.py`.

## Size sets time

Gravity is the same for everybody, so a body that is *k* times larger moves about the square root of *k* slower in its swings, falls and recoveries. A lion three times life size: steps and blows take 1.7 times as long. Top speed still rises with the same factor. Stretch library clips accordingly (`glb_clips.py --stretch Walk=1.7`), and lengthen anticipation and recovery more than the strike, or the giant becomes sluggish instead of heavy.

Heavy also means: little bounce, feet long on the floor, body sinking after each step, the head arriving last, and an answer from the world, such as dust, a low thump and a slight camera tremor that falls with distance.

## Footfall

Phase is the moment a foot lands, as a part of the cycle; duty the part it stays down. H hind, F front, L left, R right.

| Gait | HL | FL | HR | FR | Duty |
|---|---|---|---|---|---|
| Walk, four beats | 0 | .25 | .5 | .75 | .6-.7 |
| Trot, diagonal pairs | 0 | .5 | .5 | 0 | .4-.5 |
| Pace, same side (camel, giraffe) | 0 | 0 | .5 | .5 | .4-.5 |
| Gallop | 0 | .5 | .12 | .62 | .2-.3 |
| Bound (small, or a leap) | 0 | .5 | .05 | .55 | .2-.3 |
| Two legs, walk | 0 | | .5 | | .6 |
| Two legs, run | 0 | | .5 | | .3-.4 |

Six legs: two tripods in turn. Eight: opposite groups of four. Snakes: a wave running backward along the body at the speed of the ground.

## Characters

- **Gorilla:** walks on knuckles, back sloping up to the shoulders, arms longer than legs, head low and steady. Stands only to threaten. Slow look, sudden charge, blows with the whole torso from above. Never the human walk with its swinging arms.
- **Lion, large cat:** shoulder blades rise in turn, spine nearly still in the walk and bending strongly in the gallop, head level. Stalks low, gathers on the hind legs, strikes with forelegs and mouth, then lands, slides and turns before it can attack again. That recovery is the player's chance.
- **Dragon:** two separate sets. On the ground heavy, wings folded, tail as counterweight. In the air the body hangs below the shoulders, rises on the down stroke, banks into turns, glides when fast, flaps when slow or climbing. Take-off is a crouch, a leap and two strong strokes; landing flares, touches with the hind legs, then folds.
- **Bird:** hops or walks with the head held still between steps.
- **Upright giant:** hips swing over the standing leg, tail opposite to the chest, turns in several steps, never on the spot.

## Actions of an attack

Notice, threaten, anticipate, strike, hit frame, follow-through, recover. Give the anticipation a readable silhouette and its own sound: 0.5-1 s for a giant, 0.2-0.4 s for a wolf. The hit frame drives damage, sound and dust together. Recovery is where balance lives: tune it before damage.

Each enemy needs at least idle, move, one attack, hit, death. Add alert, turn and a second attack before a third kind of walk.

## Writing moves

`scripts/glb_motion.py --help` shows the format: a stance, gaits with speed, duty, lift and phases, and key poses with planted feet. Start from a stance that looks right at rest, then the walk, then attacks. It reports when a foot cannot reach its place, and the speed at which the game must move the body. Then look: `scripts/blender_inspect.py --clip Walk --frames 8` from the side, and run `scripts/character_check.py`. For acting, faces or a hero shot, animate by hand in Blender from the same rig.

Checks: no planted foot drifts more than about 1 % of the body height; strikes land where the damage is; the creature is recognizable as a black silhouette while moving.
