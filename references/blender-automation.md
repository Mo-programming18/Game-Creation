# Blender Automation

Reaching Blender, driving it safely, and recipes for scenes, lights, cameras, nodes and renders. Making a game asset from start to finish is in `blender-pipeline.md`.

## Find the route

Run `scripts/capabilities.py`; add `--search <folder>` for a portable copy. Take the first that works:

1. **Local program without a window.** Repeatable, private, free. `scripts/blender_run.py` finds it, runs one or more scripts, and fails when they fail.
2. **Connected Blender tools (MCP)** in the user's own window. Right for a scene that is already open, for selections and viewport pictures.
3. **Hosted Blender or image-to-3D services.** They upload content, so ask first, and use them only where the request is verified to be free. Generated meshes need new topology, scale and UV checks like any other source.
4. **None.** Write the full script, give the one command to run, and use code-built shapes with the final names and sizes meanwhile. Report the assets as pending. Install nothing without permission.

## Connected tools (MCP)

Servers differ. Read the tool list and schemas that this session offers; never call a tool from memory.

1. Ask for scene information first: file name, unsaved changes, objects, units. An answer proves the connection; a config file does not.
2. If the user's file is open, do not clear it, and do not open another over unsaved work. Build in a new collection with your own prefix, so that the result can be removed again.
3. Send code in steps of under a minute. The window is frozen meanwhile, and a long call can time out while the work goes on. Print results: usually only text returns.
4. Bakes, big exports and batches run better headless on a copy (`bpy.ops.wm.save_as_mainfile(copy=True)`).
5. Two clients cannot share one port. If it is taken, find out by whom and leave it running.

## Rules for scripts

- `bpy.data` and `bmesh` first. Operators need the right mode, selection and context, which are missing without a window. For those that have no replacement use `with bpy.context.temp_override(active_object=ob, selected_objects=[ob]):`.
- Read results from the evaluated object: `ob.evaluated_get(bpy.context.evaluated_depsgraph_get())`. Without it, modifiers and constraints are missing from every measurement.
- Same input, same output: fixed random seeds, no dependence on the open file, everything created by the script. Keep the script next to the asset; it is the source.
- Find nodes by type and sockets by name. Node names are translated in localized builds, and socket numbers move between versions.
- Version differences that break scripts: actions have slots and layers since 4.4, and `action.fcurves` is gone in 5.x (`bpy_extras.anim_utils.action_ensure_channelbag_for_slot`); `use_nodes` is always on in 5.x; mesh `use_auto_smooth` ended with 4.1.

## Recipe: a stage to judge an asset

Three lights, a floor, a lens like that of the game, and exposure that does not flatter.

```python
import bpy, math
from mathutils import Vector

def stage(target, out, lens_deg=50, size=(1280, 720), samples=64):
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [o.matrix_world @ Vector(c) for o in target for c in o.evaluated_get(dg).bound_box]
    lo, hi = (Vector(f(p[i] for p in pts) for i in range(3)) for f in (min, max))
    mid, r = (lo + hi) / 2, (hi - lo).length / 2
    for name, d, watts, width in (("Key", (-1, -1, 1.2), 90, 1), ("Fill", (1.4, -.8, .4), 25, 2), ("Rim", (.6, 1.3, 1), 70, .6)):
        L = bpy.data.lights.new(name, "AREA")
        L.energy, L.size = watts * r * r * 4, width * r * 2
        ob = bpy.data.objects.new(name, L)
        ob.location = mid + Vector(d).normalized() * r * 4
        ob.rotation_euler = (mid - ob.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(ob)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.angle = math.radians(lens_deg)
    away = r / math.sin(cam.data.angle_y / 2) * 1.05 if size[0] > size[1] else r / math.sin(cam.data.angle / 2)
    cam.location = mid + Vector((-.75, -1, .45)).normalized() * away
    cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
```

On a GPU set `bpy.context.preferences.addons["cycles"].preferences`: `compute_device_type` to OPTIX, CUDA, HIP, METAL or ONEAPI, call `get_devices()`, enable the devices, then `scene.cycles.device = "GPU"`. A clean factory start forgets this, so every script sets it.

## Recipe: Geometry Nodes from code

Good for repeats that must stay editable: scattered debris, fences, cables, rivets. Engines know no nodes; convert before export.

```python
import bpy

def scatter(ground, item, density=4.0, seed=1):
    g = bpy.data.node_groups.new("Scatter", "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    add = lambda kind: g.nodes.new(kind)
    a, z = add("NodeGroupInput"), add("NodeGroupOutput")
    pts, inst = add("GeometryNodeDistributePointsOnFaces"), add("GeometryNodeInstanceOnPoints")
    info, turn, real, join = add("GeometryNodeObjectInfo"), add("FunctionNodeRandomValue"), add("GeometryNodeRealizeInstances"), add("GeometryNodeJoinGeometry")
    info.inputs["Object"].default_value = item
    pts.inputs["Density"].default_value, pts.inputs["Seed"].default_value = density, seed
    turn.data_type = "FLOAT_VECTOR"
    vec = [s for s in turn.inputs if s.type == "VECTOR"]
    vec[0].default_value, vec[1].default_value = (0, 0, 0), (0, 0, 6.283)
    link = g.links.new
    link(a.outputs[0], pts.inputs["Mesh"]); link(pts.outputs["Points"], inst.inputs["Points"])
    link(info.outputs["Geometry"], inst.inputs["Instance"])
    link(next(s for s in turn.outputs if s.type == "VECTOR"), inst.inputs["Rotation"])
    link(inst.outputs[0], real.inputs[0]); link(real.outputs[0], join.inputs[0]); link(a.outputs[0], join.inputs[0])
    link(join.outputs[0], z.inputs[0])
    m = ground.modifiers.new("Scatter", "NODES")
    m.node_group = g
    return m

def freeze(ob):
    """The mesh as an engine will get it."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear()
    ob.data = me
    return len(me.vertices)
```

For hundreds of copies export one item and a list of transforms instead, and instance them in the engine.

## Look inside any file

`scripts/blender_inspect.py` opens .blend, .glb, .fbx or .obj, lists sizes, triangles, bones, clips and faults, and renders a contact sheet, or a clip in even steps. Use it on every purchased, generated or old asset before planning with it, and on your own export.

## Animation from code

Key values with `keyframe_insert`, name each action as the engine calls it, and push it to its own NLA track: the glTF exporter then writes one clip per track (`export_animation_mode="NLA_TRACKS"`). Rigs, IK and moving clips between skeletons are in `rigging.md`.
