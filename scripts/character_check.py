"""Play every clip of a skinned GLB without an engine and find what breaks a character. Needs numpy, not Blender.

python character_check.py hero.glb [--need walk,run,attack] [--loops walk,run,idle] [--rig skeleton.glb]
                          [--height 1.8] [--max-bones 80] [--json report.json]

Skeleton: weights, influences, scale, bones that a reference rig has and this file lacks, other bone axes.
Clips: torn or crushed skin, sinking or floating over the floor, sudden jumps, loops that do not close, travel.
It cannot judge beauty: look at the clip too (blender_inspect.py --clip). Exit code 1 on errors.
"""
import argparse
import json
import re
import sys

try:
    import numpy as np

    from glb_lib import Glb, angle, axis_errors
except ImportError as e:
    sys.exit(f"{e}. Needs numpy; Blender's own Python has it.")

OFF_GROUND = re.compile(r"fly|flap|glide|jump|fall|air|swim|take.?off|land|hop|climb|hang|levit|flip|roll|ladder|rope|wall|float|mount|driv|sit|slide|vault|ledge|dive", re.I)
LYING = re.compile(r"death|die|dead|sleep|lay|lie|prone|crawl|push.?up|burpee|knock|rise|tumbl", re.I)
LOOPS = re.compile(r"idle|walk|run|trot|sprint|jog|flap|glide|fly|swim|crawl|strafe|gallop", re.I)


def skin_data(g, limit):
    """One set of vertices, weights and edges per skinned mesh."""
    out = []
    for i, n in enumerate(g.nodes):
        if "skin" not in n or "mesh" not in n or "_LOD" in n.get("name", "").replace("_LOD0", ""):
            continue
        skin = g.doc["skins"][n["skin"]]
        inv = g.read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float) if "inverseBindMatrices" in skin else np.tile(np.eye(4), (len(skin["joints"]), 1, 1))
        for p in g.doc["meshes"][n["mesh"]]["primitives"]:
            at = p["attributes"]
            if "JOINTS_0" not in at:
                continue
            v = g.read(at["POSITION"]).astype(float)
            j, w = g.read(at["JOINTS_0"]).astype(int), g.read(at["WEIGHTS_0"]).astype(float)
            idx = (g.read(p["indices"])[:, 0] if "indices" in p else np.arange(len(v))).astype(int).reshape(-1, 3)
            e = np.unique(np.sort(np.concatenate([idx[:, :2], idx[:, 1:], idx[:, ::2]]), 1), axis=0)
            if len(e) > limit:
                e = e[np.random.default_rng(1).choice(len(e), limit, False)]
            out.append({"name": n.get("name", str(i)), "node": i, "joints": np.array(skin["joints"]), "inv": inv, "v": v, "j": j, "w": w, "e": e, "more": "JOINTS_1" in at, "tris": len(idx)})
    return out


def pose_mesh(s, world):
    """Vertices of one frame. `world` is (nodes, 4, 4)."""
    m = (world[s["joints"]] @ s["inv"])[:, :3]
    v = np.column_stack([s["v"], np.ones(len(s["v"]))])
    return np.einsum("nk,nkij,nj->ni", s["w"], m[s["j"]], v)


def check(a):
    g = Glb(a.file)
    bad, warn, clips = [], [], {}
    parts = skin_data(g, 40000)
    if not parts:
        return {"file": a.file, "errors": ["no skinned mesh: the model is not bound to a skeleton"], "warnings": [], "clips": {}}
    bones = sorted({int(x) for s in parts for x in s["joints"]})
    names = {i: g.nodes[i].get("name", str(i)) for i in bones}
    rest = g.world()
    rv = [pose_mesh(s, rest[0]) for s in parts]
    lo, hi = np.min([v.min(0) for v in rv], 0), np.max([v.max(0) for v in rv], 0)
    size = hi - lo
    big = float(np.linalg.norm(size))
    for s, v in zip(parts, rv):
        total = s["w"].sum(1)
        if (total < .01).any():
            bad.append(f"{s['name']}: {int((total < .01).sum())} vertices follow no bone")
        elif (np.abs(total - 1) > .02).any():
            warn.append(f"{s['name']}: weights of {int((np.abs(total - 1) > .02).sum())} vertices do not add up to 1")
        if s["more"]:
            warn.append(f"{s['name']}: more than 4 bones on a vertex, most engines drop the rest")
    if len(bones) > a.max_bones:
        warn.append(f"{len(bones)} bones, over {a.max_bones}")
    if len({g.nodes[s["node"]]["skin"] for s in parts}) > 1:
        warn.append("several skins: each needs its own update, join the meshes or share one skeleton")
    scales = [names[i] for i in bones if np.ptp(np.linalg.norm(rest[0][i][:3, :3], axis=0)) > 1e-3]
    if scales:
        warn.append(f"uneven bone scale at {', '.join(scales[:4])}: children will shear")
    if abs(lo[1]) > .03 * size[1]:
        warn.append(f"rest pose stands {lo[1]:+.2f} m from the floor")
    if a.height and abs(size[1] / a.height - 1) > .05:
        bad.append(f"height is {size[1]:.2f} m, expected {a.height}")
    if a.rig:
        r = Glb(a.rig)
        want = {n["name"]: i for i, n in enumerate(r.nodes) if n.get("name") and "mesh" not in n and not re.search("armature|rig$|tip|leaf", n["name"], re.I)}
        have = {n: i for i, n in names.items()}
        lost = sorted(set(want) - set(have))
        if lost:
            bad.append(f"bones of the rig missing: {', '.join(lost[:8])}" + (f" and {len(lost) - 8} more" if len(lost) > 8 else ""))
        turned = [x for x in axis_errors(r, g, {want[n]: have[n] for n in set(want) & set(have)}) if x[0] > 12]
        if turned:
            bad.append("bone axes differ from the rig: " + ", ".join(f"{n} {d:.0f} deg" for d, n in turned[:4]) + ". Its clips will twist the body")
        for n in set(want) & set(have):
            up, mine = r.nodes[r.parent[want[n]]].get("name") if want[n] in r.parent else None, g.nodes[g.parent[have[n]]].get("name") if have[n] in g.parent else None
            if up in want and up != mine:
                bad.append(f"{n} hangs on {mine}, in the rig on {up}")
    edges = sum(len(s["e"]) for s in parts)
    loops = {x.lower() for x in a.loops.split(",") if x}
    for anim in g.doc.get("animations", []):
        name = anim.get("name", "?")
        t0, t1 = g.length(anim)
        if t1 - t0 <= 0:
            warn.append(f"{name}: a single pose, no length")
            continue
        moved = {c["target"].get("node") for c in anim["channels"]}
        if not moved & set(bones):
            bad.append(f"{name}: moves no bone of this skeleton")
            continue
        fine = np.linspace(t0, t1, max(2, min(400, round((t1 - t0) * 30) + 1)))
        pose = g.clip(anim, fine)
        world = g.world(pose, len(fine))
        if not np.isfinite(world).all():
            bad.append(f"{name}: broken numbers")
            continue
        turn = {i: angle(pose[i, "rotation"][1:], pose[i, "rotation"][:-1]) for i in bones if (i, "rotation") in pose}
        jump, where = max(((float(d.max()), names[i]) for i, d in turn.items()), default=(0, ""))
        gap = max((float(angle(pose[i, "rotation"][0], pose[i, "rotation"][-1])) for i in turn), default=0)
        pick = np.unique(np.linspace(0, len(fine) - 1, 16).astype(int))
        low, torn, crushed, worst = [], 0, 0, 1
        for f in pick:
            for s, v in zip(parts, rv):
                p = pose_mesh(s, world[f])
                low.append((f, p[:, 1].min()))
                a0, a1 = np.linalg.norm(v[s["e"][:, 0]] - v[s["e"][:, 1]], axis=1), np.linalg.norm(p[s["e"][:, 0]] - p[s["e"][:, 1]], axis=1)
                r = a1 / np.maximum(a0, big * 1e-4)
                torn = max(torn, int(((r > 2.5) & (a1 - a0 > .05 * big)).sum()))
                crushed = max(crushed, float((r < .2).mean()))
                worst = max(worst, float(np.percentile(r, 99.5)))
        per = np.array([min(y for f, y in low if f == k) for k in pick]) - lo[1]
        root = [i for i in bones if g.parent.get(i) not in bones]
        hub = max(root + [c for r in root for c in g.nodes[r].get("children", []) if c in names], key=lambda i: np.ptp(world[:, i, :3, 3], axis=0).max())
        way = world[-1, hub, :3, 3] - world[0, hub, :3, 3]
        info = {"seconds": round(t1 - t0, 2), "lowest_m": round(float(per.min()), 3), "highest_low_m": round(float(per.max()), 3), "stretch_p99": round(worst, 2), "torn_edges": torn, "loop_gap_deg": round(gap, 1),
                "jump_deg": round(jump, 1), "travel_m": round(float(np.hypot(way[0], way[2])), 2), "start_s": round(t0, 3), "bones_moved": len(turn)}
        clips[name] = info
        h = size[1]
        share = torn / edges
        if share > .002:  # folding wings of good models reach 0.8 percent
            (bad if share > .02 else warn).append(f"{name}: {share:.1%} of the edges stretch far, look at weights and joints")
        if crushed > .05:
            warn.append(f"{name}: {crushed:.0%} of the skin collapses")
        if per.min() < -.06 * h and not OFF_GROUND.search(name) and not LYING.search(name):
            warn.append(f"{name}: sinks {-per.min() * 100:.0f} cm into the floor")
        if per.min() > .05 * h and not OFF_GROUND.search(name):
            warn.append(f"{name}: never touches the floor, {per.min() * 100:.0f} cm above it")
        if jump > 75:
            warn.append(f"{name}: {where} turns {jump:.0f} deg within a thirtieth of a second")
        if (name.lower() in loops or not loops and LOOPS.search(name) and not re.search(r"enter|exit|start|end|stand|shoot", name, re.I)) and gap > 12:
            warn.append(f"{name}: a loop that does not close, {gap:.0f} deg between its ends")
        if t0 > .001:
            warn.append(f"{name}: starts at {t0:.3f} s, players that loop from 0 will freeze that long")
    for want in filter(None, a.need.split(",")):
        if want.lower() not in {c.lower() for c in clips}:
            bad.append(f"clip missing: {want}")
    return {"file": a.file, "size_m": [round(float(x), 3) for x in size], "bones": len(bones), "vertices": sum(len(s["v"]) for s in parts), "triangles": sum(s["tris"] for s in parts), "clips": clips, "errors": bad, "warnings": warn}


def main():
    p = argparse.ArgumentParser(description="Finds broken skeletons, weights and clips in a skinned GLB.")
    p.add_argument("file")
    p.add_argument("--need", default="", help="clip names that must exist")
    p.add_argument("--loops", default="", help="clips that must close; by name when left out")
    p.add_argument("--rig", help="GLB with the skeleton that the clips were made for")
    p.add_argument("--height", type=float, help="expected height in meters")
    p.add_argument("--max-bones", type=int, default=100)
    p.add_argument("--json")
    a = p.parse_args()
    try:
        r = check(a)
    except (OSError, ValueError, KeyError) as e:
        r = {"file": a.file, "errors": [f"cannot be read: {type(e).__name__} {e}"], "warnings": [], "clips": {}}
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(r, f, indent=1)
    print(f"{'FAILED' if r['errors'] else 'ok'}  {r['file']}")
    if "bones" in r:
        print(f"  {' x '.join(map(str, r['size_m']))} m, {r['bones']} bones, {r['vertices']} vertices, {r['triangles']} triangles, {len(r['clips'])} clips")
    for n, c in r["clips"].items():
        print(f"  {n}: {c['seconds']} s, lowest {c['lowest_m']:+.3f} m, stretch {c['stretch_p99']}, loop gap {c['loop_gap_deg']} deg, travel {c['travel_m']} m")
    for k in ("errors", "warnings"):
        for x in r[k][:30]:
            print(f"  {k[:-1]}: {x}")
    sys.exit(bool(r["errors"]))


if __name__ == "__main__":
    main()
