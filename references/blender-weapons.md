# Weapon Production in Blender

Game art only: outer shape, plausible moving parts, believable surface. Invent the design; do not copy trademarks, logos or a protected product shape.

## Proportions

Real sizes sell a weapon, and errors show at once in a character's hands. Typical figures in meters, measured from the firing hand:

| Class | Overall length | Barrel line above grip | Muzzle in front of grip | Support hand in front |
|---|---|---|---|---|
| Pistol | 0.19-0.21 | 0.04-0.05 | 0.13-0.15 | Wraps the grip |
| Compact automatic, stock open | 0.60-0.68 | 0.06-0.07 | 0.28-0.36 | 0.17-0.24 |
| Carbine | 0.82-0.90 | 0.07-0.08 | 0.50-0.58 | 0.28-0.36 |
| Pump shotgun | 0.95-1.05 | 0.05-0.06 | 0.62-0.72 | 0.34-0.44 |
| Bolt-action rifle | 1.05-1.20 | 0.05-0.06 | 0.72-0.85 | 0.32-0.40 |

Grips are 28-33 mm wide and 50-55 mm deep, leaning back 15-25 degrees; receivers 22-30 mm wide; rail 21 mm wide with 10 mm pitch; trigger guard opening 25-30 mm high. Game cameras flatten thin parts, so sights and levers may be 10-20 percent thicker than life.

## Parts

Main body or receiver, barrel with a hollow muzzle, muzzle device, stock and butt pad, grip, magazine or tube, trigger and guard, sights, rail, handguard, ejection port with the bolt visible inside, charging handle, slide or pump, selector and release levers, pins and screws, sling loops. Small honest parts at the right place persuade more than dense panel lines.

## Moving parts

| Part | Pivot | Motion | Driven by |
|---|---|---|---|
| Slide or bolt | On its rail | Back 40-90 mm, forward again, 40-90 ms in total | Shot; stays back on empty |
| Charging handle, pump | On its rail | Follows the hand | Reload, cycling |
| Trigger | At its pin | 10-15 degrees | Fire input |
| Magazine | At the well opening | Leaves along the well, follows the hand | Reload stages |
| Bolt handle | On the bore line | Turns 60-70 degrees, then slides | Cycling |
| Shell gate, hinge, selector | At its pin | A few degrees | Reload |

Keep each as its own object with an identity rotation, so code animates by local position. Hand targets follow the part they hold.

## The kit

`scripts/blender_weapon_kit.py` turns side-view outlines, front-view sections, lathe profiles and lofts into parts, cuts openings, adds rails and screws, and bakes one texture set for the whole weapon. Its header lists the coordinates and calls; running it alone builds a training pistol.

- **Bevels** are real geometry on every edge, plus a rounded normal in the bake.
- **Wear** is found per part: convex edges lose their finish, broken up by noise; contact areas collect dirt. `wear` on the weapon scales it, 0 for new.
- **Finishes:** steel, bright steel, aluminum, painted tan, polymer, stippled polymer, rubber, wood, brass, plus glass and a lit dot that stay unbaked. Add project colors to its `MATERIALS` table from the weapon script.
- **Result:** GLB or FBX with body, moving groups, sockets named `<weapon>_at_<name>`, one decimated LOD, textures, `.blend`, a JSON report and four renders.

Two or three finishes per weapon with clearly different roughness look better than one black mass; blacks belong at 0.02-0.06 linear, never at zero. For OBJ, which is geometry only, export from the saved `.blend`.

## Budgets

| Seen | Triangles | Texture |
|---|---|---|
| Third person, in the hero's hands | 8-25 k | 2K |
| First person | 25-60 k | 2K-4K |
| Carried by others, dropped | LOD of 2-5 k | shared |

## Attach

Parent to the hand bone or a weapon socket with the grip at the origin. Solve the support hand by IK to a marker on the handguard; let the hand leave it for the magazine and the bolt. Aim lines the sight, not the barrel, up with the eye. Unreal: skeletal mesh or static parts on sockets, X forward. Unity: child objects under the prefab root. Godot: `BoneAttachment3D`. Three.js: child of the hand bone or a group placed after the animation update.

## Common faults

| Seen | Cause |
|---|---|
| Looks like a toy | Parts too thick, no bevels, one roughness, oversized sights |
| Black shape without detail | Base color too dark, no environment light in the game |
| Bright outline everywhere | Wear too strong or bevel mask not broken up |
| Texture blurry | Many tiny islands, hidden faces taking space |
| Floating bits | Part does not reach into its neighbor; overlap by 1-2 mm |
| Moves the wrong way | Pivot left at the origin, or mirrored axes after export |
| Hand through the grip | Grip deeper than 55 mm, or origin not in the palm |
