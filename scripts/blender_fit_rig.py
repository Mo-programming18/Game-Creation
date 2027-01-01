"""Fit a library skeleton (Mesh2Motion or any GLB) into your own mesh, skin it, and keep the library's clips usable.

blender -b --factory-startup --python-exit-code 1 --python blender_fit_rig.py -- \\
    --mesh lion.glb --skeleton assets/fox/skeleton.glb --output lion_rig.glb --sheet look
    [--joints joints.json] [--write-joints joints.json] [--follow "upperarm|lowerarm"] [--drop "index|ring"] [--blend lion.blend]

The mesh stands on the floor and faces +Z in glTF (-Y in Blender). First the rig is stretched to the box of the
mesh; model.glb beside the skeleton gives the box it was made for. Look at the sheet, move joints in joints.json
({"back_leg_lower_l": [x, y, z]}, glTF meters, _l is mirrored to _r, joints between two given ones follow), run again.
Joints move, bone axes stay, so clips of that rig still play: add them with glb_clips.py afterwards.
--follow: these limbs take the clip's own pose, for arms that hang lower than the T-pose of the rig.
Weights come from a closed copy of the body, so separate parts (eyes, horns, armor) and open meshes work.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

END = re.compile(r"(tip|leaf)", re.I)


def to_gl(v):
    return np.array([v[0], v[2], -v[1]])


def to_bl(v):
    return Vector((v[0], -v[2], v[1]))


def bring(path):
    before = set(bpy.data.objects)
    if path.suffix == ".blend":
        with bpy.data.libraries.load(str(path)) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o)
    else:
        # This setting keeps the axes of the file. The others turn bones, and then no library clip fits.
        bpy.ops.import_scene.gltf(filepath=str(path), bone_heuristic="BLENDER")
        helpers = bpy.data.collections.get("glTF_not_exported")  # bone shapes that the importer adds
        for o in list(helpers.objects) if helpers else []:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in before]


def box(meshes):
    p = np.array([to_gl(o.matrix_world @ v.co) for o in meshes for v in o.data.vertices])
    return p.min(0), p.max(0)


def select(*obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]


def place(names, parent, pos, given):
    """Moves given joints; the others follow their neighbors along the chain."""
    move = {n: given[n] - pos[n] for n in given}
    out = {}
    for n in names:  # parents first
        if n in move:
            out[n] = move[n]
            continue
        up = parent[n]
        below = [m for m in move if n in lineage(m, parent)]
        if up is None or not below:
            out[n] = out.get(up, np.zeros(3)) if up else np.zeros(3)
            continue
        m = min(below, key=lambda x: lineage(x, parent).index(n))
        chain = lineage(m, parent)
        part = np.linalg.norm(pos[n] - pos[up])
        rest = sum(np.linalg.norm(pos[a] - pos[b]) for a, b in zip([m] + chain, chain[:chain.index(n) + 1]))
        t = part / max(1e-6, part + rest)
        out[n] = out[up] * (1 - t) + move[m] * t
    return {n: pos[n] + out[n] for n in names}


def lineage(n, parent):
    out = []
    while parent[n]:
        n = parent[n]
        out.append(n)
    return out


def main_child(n, kids, pos, parent):
    """The child that continues the limb."""
    if not kids[n]:
        return None
    if parent[n] and np.linalg.norm(pos[n] - pos[parent[n]]) > 1e-4:
        d = pos[n] - pos[parent[n]]
        return max(kids[n], key=lambda c: d @ (pos[c] - pos[n]) / max(1e-6, np.linalg.norm(pos[c] - pos[n])))
    size = lambda c: 1 + sum(size(x) for x in kids[c])
    return max(kids[n], key=size)


def skin(meshes, names, kids, parent, pos, diag, voxel):
    """Heat weights on a closed copy, then copied to the real surface. Returns the closed copy."""
    copies = []
    for o in meshes:
        c = o.copy()
        c.data = o.data.copy()
        c.modifiers.clear()
        bpy.context.scene.collection.objects.link(c)
        copies.append(c)
    select(*copies)
    if len(copies) > 1:
        bpy.ops.object.join()
    solid = bpy.context.view_layer.objects.active
    solid.data.remesh_voxel_size = diag * voxel
    bpy.ops.object.voxel_remesh()
    arm = bpy.data.armatures.new("weights")
    rig = bpy.data.objects.new("weights", arm)
    bpy.context.scene.collection.objects.link(rig)
    select(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    for n in names:
        c = main_child(n, kids, pos, parent)
        if parent[n] is None or END.search(n) or c is None or np.linalg.norm(pos[c] - pos[n]) < diag * .004:
            continue
        b = arm.edit_bones.new(n)
        b.head, b.tail = to_bl(pos[n]), to_bl(pos[c])
    bpy.ops.object.mode_set(mode="OBJECT")
    used = [b.name for b in arm.bones]
    select(solid, rig)
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    lost = [v.index for v in solid.data.vertices if sum(g.weight for g in v.groups) < .01]
    for i in lost:  # heat failed there: nearest bone
        v = to_gl(solid.data.vertices[i].co)

        def far(n):
            a, b = pos[n], pos[main_child(n, kids, pos, parent)]
            t = np.clip((v - a) @ (b - a) / max(1e-9, (b - a) @ (b - a)), 0, 1)
            return np.linalg.norm(v - a - t * (b - a))
        solid.vertex_groups[min(used, key=far)].add([i], 1, "REPLACE")
    for o in meshes:
        o.vertex_groups.clear()
        for n in used:
            o.vertex_groups.new(name=n)
        m = o.modifiers.new("take", "DATA_TRANSFER")
        m.object, m.use_vert_data, m.data_types_verts, m.vert_mapping = solid, True, {"VGROUP_WEIGHTS"}, "POLYINTERP_NEAREST"
        m.layers_vgroup_select_src, m.layers_vgroup_select_dst = "ALL", "NAME"
        select(o)
        bpy.ops.object.modifier_apply(modifier="take")
        bpy.ops.object.vertex_group_clean(group_select_mode="ALL", limit=.01)
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    bpy.data.objects.remove(rig, do_unlink=True)
    return solid, len(lost)


def outside(solid, pos, names):
    """Joints that lie out of the body, with their distance."""
    t = BVHTree.FromObject(solid, bpy.context.evaluated_depsgraph_get())
    out = []
    for n in names:
        p = to_bl(pos[n])
        hit, normal, _, d = t.find_nearest(p)
        if hit and (p - hit).dot(normal) > 0:
            out.append((d, n))
    return sorted(out, reverse=True)


def sheet(folder, meshes, pos, parent, diag):
    """Front, side and top with the bones drawn through the body. Left is blue, right is red."""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_xray, sh.xray_alpha = "STUDIO", "OBJECT", True, .35
    sh.background_type, sh.background_color = "VIEWPORT", (.8, .8, .8)
    sc.render.resolution_x = sc.render.resolution_y = 900
    sc.render.film_transparent = False
    drawn = []
    for n, up in parent.items():
        color = (.1, .3, 1, 1) if n.lower().endswith("_l") else (1, .15, .1, 1) if n.lower().endswith("_r") else (1, .7, 0, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=diag * .006, location=to_bl(pos[n]))
        drawn.append(bpy.context.object)
        if up and parent[up]:
            a, b = to_bl(pos[up]), to_bl(pos[n])
            if (b - a).length > 1e-4:
                bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=diag * .005, radius2=diag * .0015, depth=(b - a).length, location=(a + b) / 2, rotation=(b - a).to_track_quat("Z", "Y").to_euler())
                drawn.append(bpy.context.object)
        for o in drawn[-2:]:
            o.color = color
    for o in meshes:
        o.color = (.75, .75, .75, 1)
    lo, hi = box(meshes)
    mid, span = to_bl((lo + hi) / 2), float((hi - lo).max())
    cam = bpy.data.objects.new("sheet", bpy.data.cameras.new("sheet"))
    sc.collection.objects.link(cam)
    sc.camera, cam.data.type, cam.data.ortho_scale = cam, "ORTHO", span * 1.1
    cam.data.clip_end = span * 20
    for name, d in (("front", (0, -1, 0)), ("side", (1, 0, 0)), ("top", (0, 0, 1))):
        cam.location = mid + Vector(d) * span * 3
        cam.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(folder / f"fit_{name}.png")
        bpy.ops.render.render(write_still=True)
    for o in drawn + [cam]:
        bpy.data.objects.remove(o, do_unlink=True)


def main():
    p = argparse.ArgumentParser(prog="blender_fit_rig.py")
    p.add_argument("--mesh", required=True, help=".glb or .blend")
    p.add_argument("--skeleton", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--joints", help="corrected joint positions")
    p.add_argument("--write-joints", help="save all positions here, ready to edit")
    p.add_argument("--follow", default="", help="pattern of limbs that take the pose of the clip")
    p.add_argument("--drop", default="", help="pattern of bones to leave out, such as fingers of a mitten hand or of a crowd")
    p.add_argument("--sheet", help="folder for three pictures of the fit")
    p.add_argument("--blend", help="also save a .blend for painting weights")
    p.add_argument("--voxel", type=float, default=.008, help="detail of the closed copy, as part of the size")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    body = bring(Path(a.mesh).resolve())
    meshes = [o for o in body if o.type == "MESH" and o.data.vertices]
    if not meshes:
        sys.exit("no mesh in the file")
    for o in meshes:
        m = o.matrix_world.copy()
        o.parent = None
        o.modifiers.clear()
        o.data = o.data.copy()
        o.data.transform(m)
        if m.determinant() < 0:
            o.data.flip_normals()
        o.matrix_world = Matrix()
    for o in body:
        if o not in meshes:
            bpy.data.objects.remove(o, do_unlink=True)
    lo, hi = box(meshes)
    size, diag = hi - lo, float(np.linalg.norm(hi - lo))
    notes = []
    if abs(lo[1]) > .02 * size[1]:
        notes.append(f"the mesh stands {lo[1]:+.2f} m from the floor")
    if abs(lo[0] + hi[0]) > .05 * size[0]:
        notes.append("the mesh is not centered on x = 0, mirrored joints will miss")
    src = Path(a.skeleton).resolve()
    new = bring(src)
    rig = next((o for o in new if o.type == "ARMATURE"), None)
    if not rig:
        sys.exit("no skeleton in the file")
    made_for = [o for o in new if o.type == "MESH"]
    spare = []
    if not made_for and (src.parent / "model.glb").is_file():
        spare = bring(src.parent / "model.glb")
        made_for = [o for o in spare if o.type == "MESH"]
    select(rig)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
    if a.drop:
        bpy.ops.object.mode_set(mode="EDIT")
        for b in [b for b in rig.data.edit_bones if re.search(a.drop, b.name, re.I) or any(re.search(a.drop, x.name, re.I) for x in b.parent_recursive)]:
            rig.data.edit_bones.remove(b)
        bpy.ops.object.mode_set(mode="OBJECT")
    w = rig.matrix_world
    names = [b.name for b in rig.data.bones]
    parent = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
    kids = {n: [c for c in names if parent[c] == n] for n in names}
    home = {b.name: to_gl(w @ b.head_local) for b in rig.data.bones}
    if made_for:
        rlo, rhi = box(made_for)
    else:
        q = np.array([v for n, v in home.items() if parent[n]])
        rlo, rhi = q.min(0), q.max(0)
    k = size / np.maximum(rhi - rlo, 1e-6)
    pos = {n: np.array([v[0] * k[0], lo[1] + (v[1] - rlo[1]) * k[1], lo[2] + (v[2] - rlo[2]) * k[2]]) for n, v in home.items()}
    for n in names:
        if parent[n] is None:
            pos[n] = np.zeros(3)
    given = {}
    if a.joints:
        raw = json.loads(Path(a.joints).read_text(encoding="utf-8"))
        unknown = [n for n in raw if n not in pos]
        if unknown:
            sys.exit(f"joints that the rig lacks: {unknown[:6]}. It has: {', '.join(names)}")
        given = {n: np.array(v, float) for n, v in raw.items()}
        for n in list(given):
            m = re.sub(r"_([lL])$", lambda x: "_r" if x[1] == "l" else "_R", n)
            if m != n and m in pos and m not in given:
                given[m] = given[n] * (-1, 1, 1)
    first = pos
    pos = place(names, parent, pos, given)
    follow = re.compile(a.follow, re.I) if a.follow else None
    turn = {}
    for n in names:
        turn[n] = turn[parent[n]] if parent[n] else Matrix.Identity(3)
        if turn[n] != Matrix.Identity(3) and n not in given and not any(n in lineage(m, parent) for m in given):
            pos[n] = pos[parent[n]] + to_gl(turn[n] @ to_bl(first[n] - first[parent[n]]))  # fingers of a lowered arm
        c = main_child(n, kids, home, parent)
        if follow and c and follow.search(n):
            d0, d1 = to_bl(home[c] - home[n]), to_bl(pos[c] - pos[n])
            if d0.length > 1e-4 and d1.length > 1e-4:
                turn[n] = d0.rotation_difference(d1).to_matrix()
    solid, lost = skin(meshes, names, kids, parent, pos, diag, a.voxel)
    out = [(d, n) for d, n in outside(solid, pos, [n for n in names if parent[n] and not END.search(n)]) if d > diag * .01]
    bpy.data.objects.remove(solid, do_unlink=True)
    for o in new + spare:
        try:
            if o is not rig:
                bpy.data.objects.remove(o, do_unlink=True)
        except ReferenceError:
            pass
    back = w.inverted()
    select(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    for b in eb:
        b.use_connect = False
    frames = {n: eb[n].matrix.copy() for n in names}
    for n in names:
        m = (back.to_3x3() @ turn[n] @ w.to_3x3() @ frames[n].to_3x3()).to_4x4()
        m.translation = back @ to_bl(pos[n])
        c = main_child(n, kids, pos, parent)
        eb[n].length = max(diag * .004, float(np.linalg.norm(pos[c] - pos[n])) if c else diag * .01)
        eb[n].matrix = m
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in meshes:
        o.parent = rig
        o.matrix_world = Matrix()
        o.modifiers.new("Armature", "ARMATURE").object = rig
    if a.write_joints:
        Path(a.write_joints).write_text("{\n" + ",\n".join(f'  "{n}": [{", ".join(f"{x:.3f}" for x in pos[n])}]' for n in names if parent[n] and not n.lower().endswith("_r")) + "\n}\n", encoding="utf-8")
    dst = Path(a.output).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)
    select(*meshes, rig)
    bpy.ops.export_scene.gltf(filepath=str(dst), export_format="GLB", use_selection=True, export_animations=False, export_def_bones=False, export_influence_nb=4, export_yup=True)
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.blend).resolve()))
    if a.sheet:
        f = Path(a.sheet).resolve()
        f.mkdir(parents=True, exist_ok=True)
        sheet(f, meshes, pos, parent, diag)
    print(f"RESULT fitted {len(names)} bones to {' x '.join(f'{x:.2f}' for x in size)} m, stretched by {' x '.join(f'{x:.2f}' for x in k)}; {len(given)} joints given, {lost} vertices without heat")
    if k.max() / k.min() > 2.2:
        notes.append("the body is shaped very differently from the rig: check every joint, or choose another rig")
    if out:
        notes.append("joints outside the body: " + ", ".join(f"{n} {d * 100:.0f} cm" for d, n in out[:12]))
    for n in notes:
        print("RESULT note:", n)


main()
