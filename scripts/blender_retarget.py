"""Move animation clips from one skeleton to another and prove that the pose survived.

blender -b --factory-startup --python-exit-code 1 --python blender_retarget.py -- \
    --source walk.fbx [--source run.fbx] --target hero.glb --output hero_anim.glb [--map map.json] [--in-place] [--keep-mesh]

Bones are matched by name through a table of common rigs (3ds Max Biped, Mixamo, Unreal mannequin, Rigify,
Unity style names); --map {"target bone": "source bone"} adds or overrides. Rotation is copied in world space
relative to a common reference pose, so different bone rolls and an A-pose against a T-pose do not matter as
long as both meshes stand upright. Hip movement is scaled by leg length. The report gives the largest angle
between matched limbs in both skeletons: over about 5 degrees means that a bone is mapped wrongly.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

# role: name patterns after removing prefixes, spaces and case. {s} is the side.
ROLES = {
    "hips": r"^(pelvis|hips?|root_?hips|torso)$", "spine": r"^(spine|spine_?0?1|abdomen)$", "spine1": r"^(spine1|spine_?0?2)$", "chest": r"^(spine2|spine_?0?3|chest|upperchest)$", "neck": r"^(neck|neck_?0?1)$", "head": r"^head$",
    "clavicle_{s}": r"^{s}(clavicle|shoulder|collar)$", "upperarm_{s}": r"^{s}(upperarm|arm|uparm)$", "forearm_{s}": r"^{s}(forearm|lowerarm|elbow)$", "hand_{s}": r"^{s}(hand|wrist)$",
    "thigh_{s}": r"^{s}(thigh|upleg|upperleg)$", "shin_{s}": r"^{s}(calf|shin|leg|lowerleg|knee)$", "foot_{s}": r"^{s}(foot|ankle)$", "toe_{s}": r"^{s}(toe0?|toebase|toes|ball)$",
}
LIMBS = [("upperarm", "forearm"), ("forearm", "hand"), ("thigh", "shin"), ("shin", "foot")]


def plain(name):
    """'mixamorig:LeftForeArm', 'Bip01 L Forearm', 'lowerarm_l' and 'forearm.L' all become 'lforearm' or alike."""
    n = re.sub(r"^(mixamorig\d*[:_]?|bip0*\d*[ _]?|def-|org-)", "", name, flags=re.I).strip()
    side = ""
    m = re.match(r"^(left|right)", n, re.I) or re.match(r"^([lr])[ _.]", n, re.I)
    if m:
        side, n = m[1][0].lower(), n[m.end():]
    else:
        m = re.search(r"[ _.\-](left|right|l|r)$", n, re.I)
        if m:
            side, n = m[1][0].lower(), n[:m.start()]
    return side + re.sub(r"[ _.\-]", "", n).lower()


def roles(arm):
    out = {}
    for role, pat in ROLES.items():
        for s in ("l", "r") if "{s}" in role else ("",):
            rx = re.compile(pat.replace("{s}", s))
            hit = next((b.name for b in arm.data.bones if rx.match(plain(b.name)) or rx.match(plain(b.name).replace("_", ""))), None)
            if hit:
                out[role.replace("{s}", s)] = hit
    return out


def bring(path):
    before, acts = set(bpy.data.objects), set(bpy.data.actions)
    if path.suffix.lower() == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path), automatic_bone_orientation=False)
    elif path.suffix.lower() in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif path.suffix == ".blend":
        with bpy.data.libraries.load(str(path)) as (src, dst):
            dst.objects, dst.actions = src.objects, src.actions
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o)
    else:
        raise SystemExit(f"cannot open {path.name}")
    new = [o for o in bpy.data.objects if o not in before]
    arm = next((o for o in new if o.type == "ARMATURE"), None)
    if not arm:
        raise SystemExit(f"{path.name}: no skeleton")
    return arm, new, [a for a in bpy.data.actions if a not in acts]


def assign(arm, act):
    ad = arm.animation_data or arm.animation_data_create()
    for t in ad.nla_tracks:
        t.mute = True
    ad.action = act
    if act and hasattr(act, "slots") and act.slots:
        ad.action_slot = act.slots[0]


def moves_bones(act):
    """FBX files also bring one clip per mesh or camera; only clips with bone channels count."""
    if hasattr(act, "fcurves"):
        curves = list(act.fcurves)
    else:  # layered actions, Blender 5
        curves = [c for layer in act.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
    return any(c.data_path.startswith("pose.bones") for c in curves)


def rot(m):
    return m.to_quaternion().normalized()


def main():
    p = argparse.ArgumentParser(prog="blender_retarget.py")
    p.add_argument("--source", action="append", required=True)
    p.add_argument("--target", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--map")
    p.add_argument("--in-place", action="store_true", help="remove travel, for games that move the body themselves")
    p.add_argument("--keep-mesh", action="store_true")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--max-error", type=float, default=8)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.fps = a.fps
    tgt, tobs, _ = bring(Path(a.target).resolve())
    assign(tgt, None)
    own = json.loads(Path(a.map).read_text(encoding="utf-8")) if a.map else {}
    report, made = [], []
    for src_path in map(Path, a.source):
        src, sobs, acts = bring(src_path.resolve())
        extra = [x for x in acts if not moves_bones(x)]
        acts = [x for x in acts if x not in extra]
        if not acts:
            raise SystemExit(f"{src_path.name}: no clip that moves bones")
        tr, sr = roles(tgt), roles(src)
        pairs = {tr[k]: sr[k] for k in tr if k in sr}
        pairs.update(own)
        lost = [k for k in ("hips", "thigh_l", "thigh_r", "upperarm_l", "upperarm_r") if k not in tr or k not in sr]
        if lost and not own:
            raise SystemExit(f"{src_path.name}: could not match {', '.join(lost)}. Pass --map. Source bones: {[b.name for b in src.data.bones][:40]}")
        order = [b.name for b in tgt.data.bones if b.name in pairs]  # parents come first
        # Reference pose: limbs of the target are turned to point where those of the source point at rest.
        rest_t = {b.name: rot(tgt.matrix_world @ b.matrix_local) for b in tgt.data.bones}
        rest_s = {b.name: rot(src.matrix_world @ b.matrix_local) for b in src.data.bones}
        head = lambda arm, n: arm.matrix_world @ arm.data.bones[n].head_local
        for up, low in LIMBS:
            for s in "lr":
                k, j = f"{up}_{s}", f"{low}_{s}"
                if all(x in r for x in (k, j) for r in (tr, sr)):
                    dt, ds = head(tgt, tr[j]) - head(tgt, tr[k]), head(src, sr[j]) - head(src, sr[k])
                    rest_t[tr[k]] = dt.rotation_difference(ds) @ rest_t[tr[k]]
        leg = lambda arm, r: (head(arm, r["thigh_l"]) - head(arm, r["foot_l"])).length if "thigh_l" in r and "foot_l" in r else 1
        size = leg(tgt, tr) / max(1e-6, leg(src, sr))
        hip_t, hip_s = tr.get("hips"), sr.get("hips")
        for act in acts:
            assign(src, act)
            f0, f1 = (int(round(x)) for x in act.frame_range)
            name = src_path.name.split(".")[0] if len(acts) == 1 else act.name.split("|")[-2] if act.name.count("|") > 1 else act.name
            new = bpy.data.actions.new(name)
            new.use_fake_user = True
            tgt.animation_data_create()
            tgt.animation_data.action = new
            for b in tgt.pose.bones:
                b.rotation_mode = "QUATERNION"
                b.matrix_basis = Matrix()
            last, worst = {}, (0, "")
            for f in range(f0, f1 + 1):
                sc.frame_set(f)
                pose = {n: rot(src.matrix_world @ src.pose.bones[s].matrix) for n, s in pairs.items()}
                world = {}
                for b in tgt.data.bones:  # forward pass, because every child depends on the new parent
                    up = world[b.parent.name] if b.parent else tgt.matrix_world.copy()
                    free = up @ ((b.parent.matrix_local.inverted() if b.parent else Matrix()) @ b.matrix_local)
                    if b.name in pairs:
                        q = pose[b.name] @ rest_s[pairs[b.name]].inverted() @ rest_t[b.name]
                        at = free.translation.copy()
                        if b.name == hip_t:
                            go = (src.matrix_world @ src.pose.bones[hip_s].matrix).translation
                            base = head(src, hip_s)
                            d = go - base
                            if a.in_place:
                                d.x, d.y = 0, 0
                            at = head(tgt, hip_t) + d * size
                        m = Matrix.LocRotScale(at, q, free.to_scale())
                        basis = free.inverted() @ m
                        pb = tgt.pose.bones[b.name]
                        r = basis.to_quaternion().normalized()
                        if b.name in last and last[b.name].dot(r) < 0:
                            r.negate()
                        last[b.name] = r.copy()
                        pb.rotation_quaternion = r
                        pb.keyframe_insert("rotation_quaternion", frame=f - f0, group=b.name)
                        if b.name == hip_t:
                            pb.location = basis.translation
                            pb.keyframe_insert("location", frame=f - f0, group=b.name)
                        world[b.name] = m
                    else:
                        world[b.name] = free
            swing = {}
            for f in range(f0, f1 + 1, max(1, (f1 - f0) // 12)):  # what Blender plays back, not what was planned
                sc.frame_set(f)
                src_pose = {n: (src.matrix_world @ src.pose.bones[n].matrix).translation.copy() for n in sr.values()}
                sc.frame_set(f - f0)
                tgt_pose = {n: (tgt.matrix_world @ tgt.pose.bones[n].matrix).translation.copy() for n in tr.values()}
                for up, low in LIMBS:
                    for s in "lr":
                        k, j = f"{up}_{s}", f"{low}_{s}"
                        if all(x in r for x in (k, j) for r in (tr, sr)):
                            x, y = tgt_pose[tr[j]] - tgt_pose[tr[k]], src_pose[sr[j]] - src_pose[sr[k]]
                            worst = max(worst, (x.angle(y) * 57.2958, f"{k} at frame {f - f0}"))
                            first = swing.setdefault(k, [x.copy(), 0])
                            first[1] = max(first[1], x.angle(first[0]) * 57.2958)
            made.append(new)
            report.append({"clip": name, "frames": f1 - f0 + 1, "bones": len(order), "unmatched_target": sorted(k for k in tr if k not in sr), "worst_limb_error_deg": round(worst[0], 2), "where": worst[1], "largest_swing_deg": round(max((v[1] for v in swing.values()), default=0), 1), "scale": round(size, 3)})
        for o in sobs:
            bpy.data.objects.remove(o, do_unlink=True)
        for x in acts + extra:
            bpy.data.actions.remove(x)
    if not a.keep_mesh:
        for o in tobs:
            if o.type == "MESH":
                bpy.data.objects.remove(o, do_unlink=True)
    ad = tgt.animation_data
    ad.action = None
    for x in made:
        t = ad.nla_tracks.new()
        t.name = x.name
        strip = t.strips.new(x.name, 0, x)
        if hasattr(strip, "action_slot") and x.slots:
            strip.action_slot = x.slots[0]
    out = Path(a.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB" if out.suffix == ".glb" else "GLTF_SEPARATE", export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_yup=True)
    out.with_suffix(".retarget.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    for r in report:
        print(json.dumps(r))
    if any(r["worst_limb_error_deg"] > a.max_error for r in report):
        raise SystemExit("a limb points the wrong way: check the bone map")


main()
