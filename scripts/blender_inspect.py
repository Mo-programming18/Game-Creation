"""Look inside a 3D file: facts as JSON plus a contact sheet to judge by eye.

blender -b --factory-startup --python-exit-code 1 --python blender_inspect.py -- \
    --input model.glb --out check/ [--views front,right,back,top,hero] [--clip walk --frames 6] [--size 512]

Opens .blend, .glb, .gltf, .fbx and .obj. The input is never changed. Writes report.json and sheet.png.
With --clip, the sheet shows the clip at even steps from the hero view instead, which reveals broken
weights, flipped limbs and sliding that a single still hides.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

VIEWS = {"front": (0, -1, .12), "back": (0, 1, .12), "left": (1, 0, .12), "right": (-1, 0, .12), "top": (0, -.01, 1), "hero": (-.7, -1, .5)}


def args():
    p = argparse.ArgumentParser(prog="blender_inspect.py")
    p.add_argument("--input", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--views", default="front,right,back,hero")
    p.add_argument("--clip")
    p.add_argument("--frames", type=int, default=6)
    p.add_argument("--size", type=int, default=512)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def load(path):
    if path.suffix == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(path))
        return
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    ext = path.suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
        helpers = bpy.data.collections.get("glTF_not_exported")  # bone shapes that the importer adds
        for o in list(helpers.objects) if helpers else []:
            bpy.data.objects.remove(o, do_unlink=True)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(path))
    else:
        raise SystemExit(f"cannot open {ext}")


def facts():
    meshes, arms = [], []
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            me = o.data
            me.calc_loop_triangles()
            groups = {g.index for g in o.vertex_groups}
            most = max((sum(1 for g in v.groups if g.group in groups and g.weight > 1e-4) for v in me.vertices), default=0)
            meshes.append({"name": o.name, "tris": len(me.loop_triangles), "size_m": [round(x, 3) for x in o.dimensions], "origin": [round(x, 3) for x in o.matrix_world.translation], "scale": [round(x, 3) for x in o.scale],
                           "uv": len(me.uv_layers), "materials": [m.name if m else None for m in me.materials], "bones_per_vertex": most, "unweighted": sum(1 for v in me.vertices if not v.groups) if o.vertex_groups else 0,
                           "modifiers": [m.type for m in o.modifiers]})
        elif o.type == "ARMATURE":
            arms.append({"name": o.name, "bones": len(o.data.bones), "deform": sum(b.use_deform for b in o.data.bones), "roots": [b.name for b in o.data.bones if not b.parent],
                         "constraints": sum(len(b.constraints) for b in o.pose.bones)})
    warn = [f"{m['name']}: scale {m['scale']} is not applied" for m in meshes if any(abs(s - 1) > 1e-3 for s in m["scale"])]
    warn += [f"{m['name']}: no UVs" for m in meshes if not m["uv"] and not m["name"].startswith(("COL_", "UCX_"))] + [f"{m['name']}: {m['bones_per_vertex']} bones on one vertex, engines use 4" for m in meshes if m["bones_per_vertex"] > 4]
    warn += [f"{m['name']}: {m['unweighted']} vertices follow no bone" for m in meshes if m["unweighted"]]
    warn += [f"image not found: {i.name}" for i in bpy.data.images if i.source == "FILE" and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).is_file()]
    procedural = {n.bl_idname for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.bl_idname.startswith("ShaderNodeTex") and n.bl_idname != "ShaderNodeTexImage"}
    if procedural:
        warn.append("procedural nodes will not export, bake them: " + ", ".join(sorted(procedural)))
    return {"meshes": meshes, "triangles": sum(m["tris"] for m in meshes), "armatures": arms, "clips": {a.name: [round(x, 1) for x in a.frame_range] for a in bpy.data.actions}, "images": [[i.name, *i.size] for i in bpy.data.images if i.type != "RENDER_RESULT"], "warnings": warn}


def play(name):
    act = bpy.data.actions.get(name)
    if not act:
        raise SystemExit(f"no clip {name}; there are: {', '.join(a.name for a in bpy.data.actions)}")
    for o in bpy.context.scene.objects:
        if o.type == "ARMATURE":
            ad = o.animation_data or o.animation_data_create()
            for t in ad.nla_tracks:
                t.mute = True
            ad.action = act
            if hasattr(act, "slots") and act.slots:  # Blender 4.4 and later
                ad.action_slot = act.slots[0]
    return act.frame_range


def main():
    a = args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    load(Path(a.input).resolve())
    rep = facts()
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    shown = [o for o in sc.objects if o.type == "MESH" and not o.hide_render and "_LOD1" not in o.name and "_LOD2" not in o.name and not o.name.startswith(("COL_", "UCX_"))]
    for o in sc.objects:
        o.hide_render = o not in shown
    pts = [o.evaluated_get(dg).matrix_world @ Vector(c) for o in shown for c in o.evaluated_get(dg).bound_box]
    if not pts:
        raise SystemExit("nothing to draw")
    lo, hi = (Vector(f(p[i] for p in pts) for i in range(3)) for f in (min, max))
    mid, rad = (lo + hi) / 2, max((hi - lo).length / 2, 1e-3)
    rep["size_m"] = [round(x, 3) for x in hi - lo]
    cam = bpy.data.objects.new("InspectCam", bpy.data.cameras.new("InspectCam"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", rad * 2.05
    cam.data.clip_start, cam.data.clip_end = rad * .01, rad * 20
    sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "STUDIO", "TEXTURE", True, True
    sc.render.resolution_x = sc.render.resolution_y = a.size
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    if a.clip:
        f0, f1 = play(a.clip)
        shots = [("hero", f0 + (f1 - f0) * i / max(1, a.frames - 1)) for i in range(a.frames)]
    else:
        shots = [(v, None) for v in a.views.split(",")]
    tiles = []
    for i, (view, frame) in enumerate(shots):
        if frame is not None:
            sc.frame_set(int(frame))
        d = Vector(VIEWS[view]).normalized()
        cam.location = mid + d * rad * 6
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        f = out / f"_{i}.png"
        sc.render.filepath = str(f)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(f))
        tiles.append(np.array(im.pixels[:], dtype=np.float32).reshape(a.size, a.size, 4))
        f.unlink()
    cols = min(3, len(tiles)) if len(tiles) != 4 else 2
    rows = math.ceil(len(tiles) / cols)
    sheet = np.ones((rows * a.size, cols * a.size, 4), dtype=np.float32) * .2
    for i, t in enumerate(tiles):
        r, c = rows - 1 - i // cols, i % cols
        t[..., :3] = t[..., :3] * t[..., 3:] + .2 * (1 - t[..., 3:])
        t[..., 3] = 1
        sheet[r * a.size:(r + 1) * a.size, c * a.size:(c + 1) * a.size] = t
    im = bpy.data.images.new("sheet", cols * a.size, rows * a.size, alpha=False)
    im.pixels = sheet.ravel()
    im.filepath_raw, im.file_format = str(out / "sheet.png"), "PNG"
    im.save()
    (out / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(f"{rep['triangles']} triangles, {len(rep['meshes'])} meshes, {rep['size_m']} m, {len(rep['clips'])} clips, {len(rep['armatures'])} armatures")
    for w in rep["warnings"]:
        print("warning:", w)
    print("sheet:", out / "sheet.png", "(left to right, top to bottom: " + ", ".join(v if f is None else f"frame {f:.0f}" for v, f in shots) + ")")


main()
