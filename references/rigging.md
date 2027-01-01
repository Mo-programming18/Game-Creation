# Rigging and Moving Clips Between Skeletons

Motion quality and layering in the engine belong to `animation.md`. This file gets a skeleton and clips into a file that the engine accepts.

## Which rig

| Subject | Rig |
|---|---|
| Weapon, door, machine | No bones: separate objects with correct origins, moved by code or object clips. Cheapest, exact, and code can stop halfway |
| Weapon held by an animated character | One root per hand socket; the weapon is parented to it in the engine |
| Humanoid | Keep the skeleton that the clips and the engine already use; a new one costs every clip |
| Creature, cloth, cable | Deform bones for the shape, IK only as an authoring aid |

**Weapon parts and their motion:** magazine (out along the well, 3-6 cm, before any rotation), bolt or slide (along the bore, length of a cartridge), charging handle, trigger (4-8 deg about its pin), selector, cylinder or pump. Empties mark muzzle, ejection port, grip, support hand, magazine, sight line and rail.

A ready skeleton with a clip library, for people and for animals: `mesh2motion.md`. `scripts/blender_fit_rig.py` puts such a skeleton into your mesh without changing its bone axes, so that its clips keep working.

Import a GLB rig into Blender with `bone_heuristic="BLENDER"` whenever it goes out again: the other choices turn the axes, and older clips then twist the body.

## Control rig in Blender, deform rig in the engine

IK targets and poles live in Blender. The engine gets only deform bones with sampled keys: constraints do not export.

```python
import bpy
from mathutils import Vector

def ik_leg(arm, thigh, shin, foot, forward=Vector((0, -1, 0))):
    """Adds a foot target and a knee pole. Give the knee a slight bend at rest, or IK picks a side by chance."""
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    t = eb.new("CTRL_" + foot)
    t.head, t.tail = eb[foot].head, eb[foot].head + Vector((0, 0, .1))
    p = eb.new("POLE_" + shin)
    p.head = eb[shin].head + forward * .5
    p.tail = p.head + Vector((0, 0, .1))
    t.use_deform = p.use_deform = False
    names = t.name, p.name
    bpy.ops.object.mode_set(mode="POSE")
    c = arm.pose.bones[shin].constraints.new("IK")
    c.target = c.pole_target = arm
    c.subtarget, c.pole_subtarget, c.chain_count = *names, 2
    best = (9e9, 0)                      # bone roll decides the pole angle: try, and keep the rest pose
    rest = arm.data.bones[shin].head_local
    for deg in range(-180, 180, 15):
        c.pole_angle = deg * .0174533
        bpy.context.view_layer.update()
        best = min(best, ((arm.pose.bones[shin].head - rest).length, c.pole_angle))
    c.pole_angle = best[1]
    bpy.ops.object.mode_set(mode="OBJECT")
    return names

def bake(arm, start, end, name):
    """Turns constraints into keys on every bone. The control clip is removed, or it would be exported too."""
    old = arm.animation_data.action if arm.animation_data else None
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.nla.bake(frame_start=start, frame_end=end, only_selected=True, visual_keying=True, clear_constraints=True, bake_types={"POSE"})
    if old and old != arm.animation_data.action:
        bpy.data.actions.remove(old)
    arm.animation_data.action.name = name
    bpy.ops.object.mode_set(mode="OBJECT")
```

Key loops from **frame 0** to N, with N equal to 0: the exporter keeps the offset of a clip that starts at frame 1, and players that loop from time 0 (Three.js) then freeze for a frame in every cycle. Export with `export_def_bones=True`, `export_force_sampling=True`. **FK or IK:** planted feet and hands on props want IK; free arms swing better in FK, since IK moves the hand along a straight line.

**Weights:** automatic weights, then limit to 4 per vertex, normalize, and test bends of 90 deg at elbow and knee, 120 deg at the hip, arm overhead. Shoulders and hips fail first. A rigid part (helmet, plate, weapon) belongs fully to one bone.

## Moving clips to another skeleton

`scripts/blender_retarget.py` matches bones by name across common rigs, corrects a different rest pose, scales hip travel by leg length and writes one file with all clips:

```
python scripts/blender_run.py scripts/blender_retarget.py -- --source walk.fbx --source run.fbx \
  --target hero.glb --output hero_anim.glb --keep-mesh --in-place
```

It reports the largest angle between matching limbs during playback, and the largest swing, which proves that the clip moves at all. Then:

- Look at the clip: `python scripts/blender_run.py scripts/blender_inspect.py -- --input hero_anim.glb --out look --clip run --frames 6`. Twisted wrists and turned feet do not show in limb angles.
- Measure ground speed and contacts of the result with `scripts/blender_clip_report.py`; stride changed with the legs.
- Hands no longer meet props, because arms differ: solve them with hand IK in the engine.
- In-engine retargeters (Unreal IK Retargeter, Unity Humanoid, Godot SkeletonProfileHumanoid) are the better choice when the project already uses them.

Fingers, face and twist bones are not matched. Add them with `--map`, or leave them to the target's own clips.

## Before handing over

One root, all scales 1, rest pose unchanged from the mesh that is already in the game, clip names final, loop ends equal to the start, `scripts/glb_check.py model.glb --need-clips "walk,run"` and `scripts/character_check.py model.glb` pass, and the character has moved in the game next to a wall and on a slope.
