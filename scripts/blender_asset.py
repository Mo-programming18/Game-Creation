"""Validate a mesh asset, add LODs and collision, export it game-ready.

blender -b --factory-startup --python-exit-code 1 --python blender_asset.py -- \
    --input a.blend --output a.glb [--engine three] [--lods 0.5,0.25] ...

The input file is never modified. Exit code is non-zero when an error is found.
"""
import argparse
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="blender_asset.py")
    p.add_argument("--input", required=True, help=".blend .glb .gltf .fbx .obj")
    p.add_argument("--output", required=True, help=".glb .gltf .fbx")
    p.add_argument("--engine", default="generic", type=lambda s: {"threejs": "three", "three.js": "three", "r3f": "three", "custom": "generic"}.get(s.lower(), s.lower()),
                   choices=["unreal", "unity", "godot", "three", "generic"])
    p.add_argument("--lods", default="", help="triangle ratios, e.g. 0.5,0.25")
    p.add_argument("--collision", default="none", choices=["none", "convex", "box"])
    p.add_argument("--hull-tris", type=int, default=64, help="limit per convex hull")
    p.add_argument("--max-tris", type=int, default=0, help="LOD0 budget for the file")
    p.add_argument("--report", help="write findings as JSON")
    return p.parse_args(argv)


def clip_fps(path):
    """Key rate of a glTF file. Importing at another rate would cut loops mid-frame."""
    raw = path.read_bytes()
    doc = json.loads(raw[20:20 + int.from_bytes(raw[12:16], "little")] if raw[:4] == b"glTF" else raw)
    rates = [0]
    for anim in doc.get("animations", []):
        for s in anim["samplers"]:
            acc = doc["accessors"][s["input"]]
            span = acc["max"][0] - acc["min"][0]
            if acc["count"] > 2 and span > 0:
                rates.append((acc["count"] - 1) / span)
    rate = round(max(rates))
    return rate if 10 <= rate <= 240 else 30


def load(path):
    ext = path.suffix.lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(path))
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext in (".glb", ".gltf"):
        bpy.context.scene.render.fps = clip_fps(path)
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(path))
    else:
        sys.exit(f"Unsupported input: {ext}")


def tris(mesh):
    return sum(len(p.vertices) - 2 for p in mesh.polygons)


def is_skinned(ob):
    return any(m.type == "ARMATURE" for m in ob.modifiers) or (
        ob.parent is not None and ob.parent.type == "ARMATURE")


def bake_modifiers(ob, warn):
    """Replace mesh data with the evaluated result, leaving armatures live."""
    active = [m for m in ob.modifiers if m.type != "ARMATURE"]
    if not active:
        return
    if ob.data.shape_keys:
        warn(f"{ob.name}: has shape keys, modifiers were not applied")
        return
    hidden = []
    for m in ob.modifiers:
        if m.type == "ARMATURE":
            hidden.append((m, m.show_viewport))
            m.show_viewport = False
    deps = bpy.context.evaluated_depsgraph_get()
    deps.update()
    mesh = bpy.data.meshes.new_from_object(
        ob.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    ob.data = mesh
    for m in active:
        ob.modifiers.remove(m)
    for m, shown in hidden:
        m.show_viewport = shown


def apply_scale(ob, warn):
    """Bake scale only; position and rotation are pivots the game may rely on."""
    loc, rot, scale = ob.matrix_basis.decompose()
    if all(abs(s - 1) < 1e-5 for s in scale):
        return
    if ob.data.shape_keys or ob.children:
        warn(f"{ob.name}: unapplied scale {tuple(round(s, 4) for s in scale)}; "
             "apply it in the source file")
        return
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    m = Matrix.Diagonal(scale).to_4x4()
    ob.data.transform(m)
    if m.determinant() < 0:
        ob.data.flip_normals()
    ob.matrix_basis = Matrix.LocRotScale(loc, rot, None)


def check(ob, skinned, err, warn):
    me = ob.data
    if not me.polygons:
        err(f"{ob.name}: no faces")
        return
    if not me.uv_layers:
        warn(f"{ob.name}: no UV map")
    if not me.materials or any(m is None for m in me.materials):
        warn(f"{ob.name}: missing material")
    if len(me.materials) > 3:
        warn(f"{ob.name}: {len(me.materials)} materials means as many draw calls")
    for mat in filter(None, me.materials):
        if not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type.startswith("TEX_") and node.type not in ("TEX_IMAGE", "TEX_COORD"):
                warn(f"{mat.name}: procedural node {node.name} will not export; bake it")
    bm = bmesh.new()
    bm.from_mesh(me)
    loose = sum(not v.link_faces for v in bm.verts)
    open_edges = sum(e.is_boundary for e in bm.edges)
    bad_edges = sum(len(e.link_faces) > 2 for e in bm.edges)
    degenerate = sum(f.calc_area() < 1e-10 for f in bm.faces)
    closed = open_edges == 0 and bad_edges == 0 and loose == 0
    if closed and bm.calc_volume(signed=True) < 0:
        err(f"{ob.name}: normals face inward")
    bm.free()
    if loose:
        warn(f"{ob.name}: {loose} loose vertices")
    if open_edges:
        warn(f"{ob.name}: {open_edges} open edges (fine for planes and cards)")
    if bad_edges:
        warn(f"{ob.name}: {bad_edges} edges shared by over two faces")
    if degenerate:
        warn(f"{ob.name}: {degenerate} zero-area faces")
    size = max(ob.dimensions)
    if size > 1000 or 0 < size < 0.005:
        warn(f"{ob.name}: largest side is {size:.4g} m, check the units")
    if skinned:
        over = sum(sum(g.weight > 1e-4 for g in v.groups) > 4 for v in me.vertices)
        if over:
            warn(f"{ob.name}: {over} vertices with over 4 bone influences")


def duplicate(ob, name):
    c = ob.copy()
    c.data = ob.data.copy()
    c.name = c.data.name = name
    c.animation_data_clear()
    for coll in ob.users_collection:
        coll.objects.link(c)
    return c


def reduce(ob, ratio, warn):
    if ob.data.shape_keys:
        ob.shape_key_clear()
    m = ob.modifiers.new("LOD", "DECIMATE")
    m.ratio = ratio
    m.use_collapse_triangulate = True
    bake_modifiers(ob, warn)


def collision(ob, name, kind, limit, warn):
    bm = bmesh.new()
    if kind == "box":
        lo = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]
        hi = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = [(lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)]
    else:
        for v in ob.data.vertices:
            bm.verts.new(v.co)
        res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        junk = {g for key in ("geom_interior", "geom_unused") for g in res[key]
                if isinstance(g, bmesh.types.BMVert)}
        bmesh.ops.delete(bm, geom=list(junk), context="VERTS")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    c = bpy.data.objects.new(name, me)
    c.parent = ob.parent
    c.matrix_parent_inverse = ob.matrix_parent_inverse.copy()
    c.matrix_basis = ob.matrix_basis.copy()
    for coll in ob.users_collection:
        coll.objects.link(c)
    if tris(me) > limit:
        reduce(c, limit / tris(me), warn)
    return c


def export(path, objects):
    for o in bpy.context.view_layer.objects:
        o.hide_set(False)
        o.select_set(o in objects)
    ext = path.suffix.lower()
    path.parent.mkdir(parents=True, exist_ok=True)
    if ext in (".glb", ".gltf"):
        bpy.ops.export_scene.gltf(
            filepath=str(path), use_selection=True, export_yup=True, export_extras=True,
            export_anim_slide_to_zero=True,        # else loops hold still until the first key
            export_format="GLB" if ext == ".glb" else "GLTF_SEPARATE")
    elif ext == ".fbx":
        bpy.ops.export_scene.fbx(
            filepath=str(path), use_selection=True, add_leaf_bones=False,
            apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE",
            path_mode="COPY", embed_textures=True, bake_anim_use_all_actions=True)
    else:
        sys.exit(f"Unsupported output: {ext}")


def main():
    a = parse()
    src, dst = Path(a.input).resolve(), Path(a.output).resolve()
    if src == dst:
        sys.exit("Input and output must differ")
    if not src.exists():
        sys.exit(f"Not found: {src}")
    try:
        ratios = [float(x) for x in a.lods.split(",") if x.strip()]
    except ValueError:
        sys.exit("--lods needs numbers such as 0.5,0.25")
    if any(not 0 < r < 1 for r in ratios):
        sys.exit("--lods ratios must be between 0 and 1")

    load(src)
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    errors, warnings = [], []
    err, warn = errors.append, warnings.append

    scene_objects = [o for o in bpy.context.view_layer.objects if not o.hide_render]
    meshes = [o for o in scene_objects if o.type == "MESH"]
    keep = {o for o in scene_objects if o.type in ("MESH", "ARMATURE", "EMPTY")}
    if not meshes:
        sys.exit("No renderable mesh objects in the input")

    assets = []
    for ob in meshes:
        base, skinned = ob.name, is_skinned(ob)
        bake_modifiers(ob, warn)
        if not skinned:
            apply_scale(ob, warn)
        bpy.context.view_layer.update()
        check(ob, skinned, err, warn)
        info = {"name": base, "size_m": [round(d, 4) for d in ob.dimensions],
                "lod_tris": [tris(ob.data)], "collision_tris": 0,
                "materials": [m.name for m in ob.data.materials if m]}
        if ob.data.polygons:
            for i, r in enumerate(ratios, 1):
                lod = duplicate(ob, f"{base}_LOD{i}")
                reduce(lod, r, warn)
                keep.add(lod)
                info["lod_tris"].append(tris(lod.data))
            if a.collision != "none" and skinned:
                warn(f"{base}: skinned, use capsules in the engine for collision")
            elif a.collision != "none":
                # Unreal pairs UCX_ with the render mesh name, so LOD0 keeps its name there.
                name = {"unreal": f"UCX_{base}_00",
                        "godot": f"{base}-convcolonly"}.get(a.engine, f"COL_{base}")
                c = collision(ob, name, a.collision, a.hull_tris, warn)
                keep.add(c)
                info["collision_tris"] = tris(c.data)
            if ratios and a.engine != "unreal":
                ob.name = f"{base}_LOD0"
        assets.append(info)

    total = sum(i["lod_tris"][0] for i in assets)
    if a.max_tris and total > a.max_tris:
        err(f"LOD0 total is {total} triangles, budget {a.max_tris}")

    verified = False
    if not errors:
        export(dst, keep)
        expected = {o.name for o in keep if o.type == "MESH"}
        load(dst)
        # By name: importers add helper meshes of their own, so counts mislead.
        lost = expected - {o.name for o in bpy.data.objects if o.type == "MESH"}
        verified = not lost
        if lost:
            err(f"Missing after re-import: {', '.join(sorted(lost))}")

    report = {"output": str(dst) if not errors else None, "total_lod0_tris": total,
              "reimport_ok": verified, "assets": assets,
              "warnings": warnings, "errors": errors}
    text = json.dumps(report, indent=2)
    if a.report:
        rp = Path(a.report)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(text, encoding="utf-8")
    print(text)
    if errors:
        sys.exit(1)


main()
