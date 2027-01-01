"""Put clips from other GLB files onto a character with the same skeleton (Mesh2Motion library, team files). No Blender.

python glb_clips.py list file.glb [...]
python glb_clips.py add --to hero.glb --clips walk.glb run.glb --output hero_anim.glb
       [--rename Walk=walk,Run=run] [--in-place] [--map src_bone=dst_bone,...] [--hip NAME] [--allow-missing]
       [--stretch Walk=1.6,Attack=1.4]      # slower clips for a heavier body

Bones are matched by name, then their axes are compared: another stance is fine, another axis convention would
twist the body. Only rotations are copied. The hip travel is scaled to the legs of the new body
and corrected in every frame, so that feet keep the distance to the floor that they have in the source.
A skeleton with other names or axes needs blender_retarget.py instead (exit code 1).
"""
import argparse
import re
import sys
from pathlib import Path

try:
    import numpy as np

    from glb_lib import Glb, axis_errors
except ImportError as e:
    sys.exit(f"{e}. Needs numpy; Blender's own Python has it.")

HIPS = ("pelvis", "hips", "hip", "mixamorighips", "mixamorig:hips")


def joints(g):
    found = {i for s in g.doc.get("skins", []) for i in s["joints"]}
    if not found:  # a file with bones only
        found = {c["target"].get("node") for a in g.doc.get("animations", []) for c in a["channels"]} - {None}
    return {g.nodes[i].get("name", ""): i for i in g.order if i in found}


def find_hip(g, bones, wanted):
    if wanted:
        if wanted not in bones:
            sys.exit(f"no bone {wanted}")
        return wanted
    low = {n.lower(): n for n in bones}
    return next((low[h] for h in HIPS if h in low), None) or next((n for n in ("head",) if n in bones and not any("leg" in b.lower() for b in bones)), None)


def body(g, bones, hip):
    """Height of the hip above the lowest joint for walkers; length of the skeleton for snakes and fish."""
    w = g.world()[0][:, :3, 3]
    inner = [i for n, i in bones.items() if n.lower() != "root"]
    if any(re.search("leg|calf|shin|foot", n.lower()) for n in bones):
        return w[bones[hip], 1] - w[inner, 1].min(), inner
    return float(np.linalg.norm(np.ptp(w[inner], axis=0))), inner


def take(src, anim, dst, names, hip, a, problems):
    """Channels of one clip for the new skeleton."""
    sb, db = joints(src), joints(dst)
    used = {c["target"]["node"] for c in anim["channels"] if c["target"]["path"] == "rotation"}
    lost = sorted(n for n, i in sb.items() if i in used and names.get(n, n) not in db and not re.search("tip|leaf", n.lower()))
    if lost and not a.allow_missing:
        problems.append(f"{anim.get('name')}: bones not in the character: {', '.join(lost[:8])}")
        return None
    pairs = {i: db[names.get(n, n)] for n, i in sb.items() if names.get(n, n) in db}
    worst = axis_errors(src, dst, pairs)[:1] or [(0, "")]
    if worst[0][0] > a.max_axis:
        problems.append(f"{anim.get('name')}: axes of {worst[0][1]} differ by {worst[0][0]:.0f} deg. Import in Blender with bone_heuristic='BLENDER', or retarget with blender_retarget.py")
        return None
    first, last = src.length(anim)
    fps = max((len(src.read(s["input"])) - 1) / max(1e-6, np.ptp(src.read(s["input"]))) for s in anim["samplers"])
    fps = round(fps) if 10 <= fps <= 121 else 30
    times = np.linspace(first, last, max(2, round((last - first) * fps) + 1))
    pose = src.clip(anim, times)
    new = {(j, "rotation"): pose[i, "rotation"] for i, j in pairs.items() if (i, "rotation") in pose}
    shub, dhub = sb.get(next((n for n in sb if names.get(n, n) == hip), None)), db.get(hip)
    note = ""
    if shub is not None and (shub, "translation") in pose:
        (hs, si), (ht, di) = body(src, sb, src.nodes[shub]["name"]), body(dst, db, hip)
        # A size may sit in the scale of a parent, so work in world meters and turn the result back.
        sw, dw = src.world()[0], dst.world()[0]
        above = lambda g, w, i: w[g.parent[i]][:3, :3] if i in g.parent else np.eye(3)  # the hip may be the top node
        up_s, up_d = above(src, sw, shub), above(dst, dw, dhub)
        k = ht / hs
        move = (pose[shub, "translation"] - src.rest(shub)[0]) @ up_s.T * k
        root = src.parent.get(shub)
        travel = np.zeros_like(move)
        if (root, "translation") in pose:
            travel = (pose[root, "translation"] - src.rest(root)[0]) @ above(src, sw, root).T * k
        if a.in_place:
            travel[:, [0, 2]] = 0
            move[:, [0, 2]] -= np.linspace(0, 1, len(times))[:, None] * (move[-1] - move[0])[[0, 2]]
        move = move + travel
        back = np.linalg.inv(up_d).T
        new[dhub, "translation"] = dst.rest(dhub)[0] + move @ back
        low_s = (src.world(pose, len(times))[:, si, 1, 3].min(1) - sw[si, 1, 3].min()) * k
        low_d = dst.world(new, len(times))[:, di, 1, 3].min(1) - dw[di, 1, 3].min()
        fix = low_s - low_d
        move[:, 1] += fix
        new[dhub, "translation"] = dst.rest(dhub)[0] + move @ back
        note = f", travel x{k:.2f}, hip corrected by {np.abs(fix).max() * 100:.1f} cm at most"
    return times - first, new, note


def files(given):
    """Files, folders and patterns such as clips/*.glb, which PowerShell does not expand."""
    out = []
    for x in given:
        p = Path(x)
        found = sorted(p.glob("*.glb")) if p.is_dir() else sorted(p.parent.glob(p.name)) if "*" in p.name else [p]
        if not found:
            sys.exit(f"nothing found at {x}")
        out += found
    return out


def add(a):
    dst = Glb(a.to)
    names = dict(p.split("=") for p in a.map.split(",") if p)
    slow = dict(p.split("=") for p in a.stretch.split(",") if p)
    new_names = dict(p.split("=") for p in a.rename.split(",") if p)
    db = joints(dst)
    hip = find_hip(dst, db, a.hip)
    if not hip:
        sys.exit("no hip bone found, name it with --hip")
    problems, lines = [], []
    have = {c.get("name") for c in dst.doc.get("animations", [])}
    for f in files(a.clips):
        src = Glb(f)
        if not src.doc.get("animations"):
            problems.append(f"{f}: no clips")
        for anim in src.doc.get("animations", []):
            got = take(src, anim, dst, names, hip, a, problems)
            if not got:
                continue
            times, new, note = got
            name = new_names.get(anim.get("name"), anim.get("name", Path(f).stem))
            if name in have:
                problems.append(f"{name}: the character has a clip of that name, use --rename")
                continue
            have.add(name)
            times = times * float(slow.get(anim.get("name"), slow.get(name, 1)))
            t = dst.add(times, "SCALAR")
            samplers, channels = [], []
            for (node, path), v in new.items():
                flat = np.allclose(v, v[0], atol=1e-5)
                if flat and np.allclose(v[0], dst.rest(node)[0 if path == "translation" else 1], atol=1e-5):
                    continue
                samplers.append({"input": t, "output": dst.add(v, "VEC4" if path == "rotation" else "VEC3"), "interpolation": "LINEAR"})
                channels.append({"sampler": len(samplers) - 1, "target": {"node": node, "path": path}})
            dst.doc.setdefault("animations", []).append({"name": name, "samplers": samplers, "channels": channels})
            lines.append(f"  {name}: {times[-1]:.2f} s, {len(channels)} channels{note}")
    if problems:
        sys.exit("FAILED, nothing written\n  " + "\n  ".join(problems))
    dst.save(a.output)
    print(f"ok  {a.output}  {Path(a.output).stat().st_size / 1e6:.2f} MB, {len(dst.doc['animations'])} clips\n" + "\n".join(lines))


def main():
    p = argparse.ArgumentParser(description="Lists clips, or adds clips to a character with the same skeleton.")
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("list")
    q.add_argument("files", nargs="+")
    q = sub.add_parser("add")
    q.add_argument("--to", required=True)
    q.add_argument("--clips", nargs="+", required=True, help="files, folders or patterns")
    q.add_argument("--output", required=True)
    q.add_argument("--rename", default="", help="Old=new, separated by commas")
    q.add_argument("--map", default="", help="source_bone=character_bone, separated by commas")
    q.add_argument("--hip", help="bone that carries the body, when it is not found by name")
    q.add_argument("--stretch", default="", help="Clip=factor, longer clips for heavier bodies")
    q.add_argument("--max-axis", type=float, default=12, help="degrees of axis difference to accept")
    q.add_argument("--in-place", action="store_true", help="remove travel over the ground")
    q.add_argument("--allow-missing", action="store_true", help="accept clips that move bones the character lacks")
    a = p.parse_args()
    try:
        if a.cmd == "add":
            add(a)
        else:
            for f in a.files:
                g = Glb(f)
                print(f"{f}: {len(joints(g))} bones")
                for c in g.doc.get("animations", []):
                    print(f"  {c.get('name')}: {g.length(c)[1] - g.length(c)[0]:.2f} s")
    except (OSError, ValueError, KeyError) as e:
        sys.exit(f"cannot be read: {type(e).__name__} {e}")


if __name__ == "__main__":
    main()
