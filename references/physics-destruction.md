# Physics and Destruction

## Foundations

- Fixed step (50-60 Hz; 100-120 for vehicles or precise stacks) with interpolated rendering. Never simulate on the variable frame delta.
- Real scale in meters, plausible mass ratios (under 10:1 between touching bodies).
- Primitive and convex colliders. Concave triangle meshes only for static world.
- Fast small objects: raycast or sweep between positions, or continuous collision. Bullets are normally hitscan or swept points, not rigid bodies.
- Layers decide who can touch whom; define them early. Let bodies sleep.
- Apply forces in the fixed step. Never move a dynamic body by setting its transform; use kinematic targets.

If it feels weightless, check gravity, scale and drag first, then sound and animation response.

## Characters

Kinematic capsule: sweep, slide along the contact plane, step up (0.3-0.4 m), limit slopes (45-50 deg), snap down to the ground when walking. Project velocity onto the surface normal so speed is constant uphill. Inherit velocity from moving platforms. Dynamic-body characters suit physical comedy or heavy interaction only.

## Raycast suspension

Per wheel, cast from the mount along the car's down axis:

```
compression = restLength - (hitDistance - wheelRadius)
velocity    = dot(pointVelocity(mount), up)
force       = max(0, stiffness * compression - damping * velocity)
```

Start with stiffness = (mass * g / wheels) / (0.3-0.4 * travel) and damping = 2 * ratio * sqrt(stiffness * mass / wheels), ratio 0.3-0.6. Apply it at the mount along the surface normal. Tires: lateral force from slip angle with a peak then falloff, longitudinal from slip ratio, both limited by a friction circle (grip * load). Add anti-roll bars, lower the center of mass, and scale downforce by speed squared. Use a sphere or several casts if wheels catch on curbs.

## Destruction

**Pick by need**

| Level | Technique | Use |
|---|---|---|
| Cosmetic | Decals, chips, dust | Walls that must stand |
| Swap | Intact to damaged to destroyed mesh | Many props, low-end |
| Pre-fractured | Voronoi pieces made offline, hidden until impact | Default for hero breakables |
| Structural | Pieces in a support graph; unsupported islands fall | Walls and buildings |
| Runtime fracture | Cut at the hit point | Only if location must match |

**Voronoi fracture:** scatter seeds, assign each region of the solid to the nearest seed, cap the cuts. Concentrate seeds near the expected impact so shards grow with distance. Material shapes it: glass thin radial shards, wood long splinters (scale the space along the grain before cutting), concrete chunky. `scripts/blender_fracture.py` does this and exports the pieces.

**Runtime sequence:** health or impulse passes a threshold; swap the mesh in the same frame; copy velocity; apply a radial impulse with falloff and slight upward bias; emit dust, chips and sound; keep 10-30 active pieces; fade or shrink after 3-8 s or freeze to static. Give the inner faces their own material.

**Structure:** connect neighbors; flood fill from anchors after a break; detach islands as one body, then break them again on landing. Update navigation, cover and AI perception after collapse. Gate debris collisions with characters so nobody is trapped.

## Cloth, rope and soft bodies

Position-based dynamics: distance constraints, 4-8 iterations or several substeps, pinned points. For characters see `animation.md`.

## Water interaction

Buoyancy at 4-8 sample points: `force = density * g * submergedVolume_i`, plus linear and angular drag scaled by submersion. Sample the same wave function as the renderer (`environment-effects.md`), on the CPU with matching time, or boats float above visible water. Trigger splash by vertical entry speed.

## Networked or replayed games

Physics engines are seldom deterministic across machines. The server owns gameplay-relevant bodies; debris is local and cosmetic.
