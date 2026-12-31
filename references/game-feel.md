# Game Feel and Core Mechanics

Values are starting points at 60 Hz. Expose them as tunables, then adjust by playing.

## Responsiveness

- Sample input every rendered frame; consume it in the fixed step. Dropping a press that lands between fixed steps is a common "unresponsive" bug.
- Visible reaction within 100 ms of a press, ideally the next frame. Put anticipation in the pose, or keep it to 2-5 frames for player actions; enemies can telegraph far longer.
- Acceleration: time to top speed 0.05-0.15 s for arcade, 0.2-0.4 s for grounded realism. Braking is normally faster than accelerating.
- Use frame-rate-independent smoothing everywhere: `x += (target - x) * (1 - exp(-k * dt))`. A bare `lerp(x, target, 0.1)` changes feel with frame rate.

## Forgiveness

| Technique | What | Start |
|---|---|---|
| Coyote time | Jump still allowed just after leaving a ledge | 80-120 ms |
| Input buffering | Early press is remembered and fires when legal | 100-150 ms, melee up to 250 ms |
| Variable jump | Releasing early cuts upward speed | multiply velocity by 0.4-0.5 |
| Corner correction | Nudge past a clipped ledge | few cm or px |
| Hang time | Reduced gravity near the apex | 0.5x while vertical speed is small |
| Fast fall | Higher gravity downward | 1.5-2.5x |

Consume both timers when a jump fires, or the player gets a double jump:

```
coyote = grounded ? COYOTE : coyote - dt
buffer = jumpPressed ? BUFFER : buffer - dt
if buffer > 0 and coyote > 0:
    velocity.y = sqrt(2 * gravity * jumpHeight)
    coyote = buffer = 0
```

Design jumps from height `h` and time to apex `t`: `gravity = 2h/t^2`, `v0 = 2h/t`. It is far easier to tune than raw gravity.

## Impact

One gameplay event should fan out to animation, particle, sound, camera and UI, so nothing lags or is forgotten.

- **Hit stop:** freeze attacker and victim for 40-80 ms on light hits, 100-150 ms on heavy ones. Prefer pausing the two actors over global time, which stutters music and other players. Skip it for rapid fire.
- **Reaction:** direction-aware flinch, knockback that decays, a 1-3 frame flash if the style permits.
- **Screen shake:** see `camera.md`.
- **Scale with importance.** If every hit is maximal, none is. Reserve the strongest response for kills, parries and heavy hits.
- **Near miss:** detect the closest approach of a projectile or vehicle to the head or body within a radius (0.5-1.5 m); answer with a whiz sound panned to the pass direction and a tiny camera nudge. Rate-limit to one per 0.2-0.3 s, and never trigger it on a real hit.

## Combos

Model attacks as data: startup, active and recovery frames, cancel windows, next moves, hitbox, damage, hit stop. Accept the next input during a buffer window near the end of active and into recovery; branch at the cancel point. Let dodge cancel recovery early or combat feels sticky. Track hits per swing to avoid multi-hitting one target.

## Time

- **Bullet time:** ramp the time scale (to about 0.2-0.4 over 0.1-0.2 s), scale the fixed step or interpolate physics so slow motion stays smooth, keep the camera and UI on unscaled time, and pitch or low-pass the audio.
- **One owner.** A small service holds time-scale requests with priorities and restores the correct value when each ends. Scattered writes to a global time scale leave games stuck in slow motion.
- **Instant restart:** under one second from failure to control. Reset state in place rather than reloading the scene; that requires every system to implement a reset, so plan it early.

## Ghosts and catch-up AI

- **Ghost:** record transform and key states at 10-20 Hz with timestamps, interpolate on playback, version the format, no collision. Input replay is smaller but needs determinism.
- **Catch-up AI:** adjust the opponent's skill target (braking point, corner speed, mistakes) by gap before touching top speed. Cap it at roughly 5-10 percent, blend slowly, and disable near the finish. Visible cheating is worse than an easy race.

## Player comfort

Offer sliders or toggles for shake, flash, motion blur and head bob, and hold/toggle options for sustained inputs. Avoid flashing above three times per second.
