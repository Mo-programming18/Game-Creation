"""Run the bundled tools on small made-up cases with known answers. No network, nothing written outside a temp folder.

python self_test.py [--no-blender] [--search folder-with-blender] [--keep folder]

Also takes the Python recipes out of the Blender documents and runs them, so that the text cannot drift from what works.
"""
import argparse
import json
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

RIG = '''
import bpy, bmesh, sys
from mathutils import Matrix, Vector as V
def human(kind, out, act=False):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    arm = bpy.data.armatures.new("a"); ob = bpy.data.objects.new("Rig", arm); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode="EDIT")
    N = {"mix": lambda s, n: "mixamorig:" + {"l": "Left", "r": "Right", "": ""}[s] + n[0], "ue": lambda s, n: n[1] + ("_" + s if s else "")}[kind]
    k, drop, segs = (1, 0, []) if kind == "ue" else (1.2, .35, [])
    def b(s, n, h, t, p=None):
        e = arm.edit_bones.new(N(s, n)); e.head, e.tail = V(h) * k, V(t) * k; e.parent = arm.edit_bones.get(p) if p else None; segs.append((e.name, e.head.copy(), e.tail.copy())); return e.name
    hip = b("", ("Hips", "pelvis"), (0, 0, .95), (0, 0, 1.05)); sp = b("", ("Spine", "spine_01"), (0, 0, 1.05), (0, 0, 1.4), hip); b("", ("Head", "head"), (0, 0, 1.5), (0, 0, 1.7), sp)
    for s, x in (("l", 1), ("r", -1)):
        u = b(s, ("Arm", "upperarm"), (.17 * x, 0, 1.4), (.42 * x, 0, 1.4 - drop), sp); f = b(s, ("ForeArm", "lowerarm"), (.42 * x, 0, 1.4 - drop), (.65 * x, 0, 1.4 - 2 * drop), u); b(s, ("Hand", "hand"), (.65 * x, 0, 1.4 - 2 * drop), (.75 * x, 0, 1.4 - 2 * drop), f)
        t = b(s, ("UpLeg", "thigh"), (.1 * x, 0, .92), (.1 * x, -.02, .5), hip); c = b(s, ("Leg", "calf"), (.1 * x, -.02, .5), (.1 * x, 0, .08), t); b(s, ("Foot", "foot"), (.1 * x, 0, .08), (.1 * x, -.15, .02), c)
    bpy.ops.object.mode_set(mode="OBJECT")
    me = bpy.data.meshes.new("body"); bm = bmesh.new(); own = []
    for n, h, t in segs:
        d = t - h; own += [n] * len(bmesh.ops.create_cube(bm, size=1, matrix=Matrix.LocRotScale((h + t) / 2, d.to_track_quat("Z", "Y"), (.07, .07, d.length * .9)))["verts"])
    bm.to_mesh(me); m = bpy.data.objects.new("Body", me); bpy.context.scene.collection.objects.link(m); m.parent = ob
    for i, n in enumerate(own): (m.vertex_groups.get(n) or m.vertex_groups.new(name=n)).add([i], 1, "REPLACE")
    m.modifiers.new("a", "ARMATURE").object = ob
    if act:
        import math
        for f in range(0, 31, 5):
            for n, s in (("thigh_l", 1), ("thigh_r", -1), ("calf_l", 1), ("upperarm_l", -1), ("upperarm_r", 1)):
                p = ob.pose.bones[n]; p.rotation_mode = "XYZ"; p.rotation_euler = (s * .6 * math.sin(f / 30 * 6.283), 0, 0); p.keyframe_insert("rotation_euler", frame=f)
        ob.animation_data.action.name = "stride"
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_force_sampling=True)
o = sys.argv[-1]
human("ue", o + "/walk.glb", True); human("mix", o + "/hero.glb")
'''
SCENE = '''
import sys, bmesh
def cube(n, s, z=0):
    me = bpy.data.meshes.new(n); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = [v.co[i] * s[i] for i in range(3)]; v.co.z += z
    bm.to_mesh(me); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); return o
g = cube("G", (4, 4, .1)); it = cube("I", (.2, .1, .15), .05); scatter(g, it, 3, 7); bpy.context.view_layer.update()
assert freeze(g) > 80; it.hide_render = True
stage([g], sys.argv[-1] + "/stage.png", size=(320, 180), samples=4)
'''
LEG = '''
import sys
a = bpy.data.armatures.new("a"); ob = bpy.data.objects.new("Rig", a); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
bpy.ops.object.mode_set(mode="EDIT"); V = Vector
def b(n, h, t, p=None):
    x = a.edit_bones.new(n); x.head, x.tail = V(h), V(t); x.parent = a.edit_bones.get(p) if p else None; return x
b("hips", (0, 0, 1), (0, 0, 1.2)); b("thigh", (0, 0, 1), (0, -.03, .52), "hips"); b("shin", (0, -.03, .52), (0, 0, .08), "thigh").roll = .7; b("foot", (0, 0, .08), (0, -.15, .02), "shin")
bpy.ops.object.mode_set(mode="OBJECT")
t, p = ik_leg(ob, "thigh", "shin", "foot"); bpy.context.view_layer.update()
assert (ob.pose.bones["shin"].head - a.bones["shin"].head_local).length < .004, "IK changed the rest pose"
for f, z in ((1, 0), (10, .3), (20, 0)): ob.pose.bones[t].location = (0, z, 0); ob.pose.bones[t].keyframe_insert("location", frame=f)
bpy.context.scene.frame_set(10); hi, knee = ob.pose.bones["foot"].head.z, ob.pose.bones["shin"].head.y
bake(ob, 1, 20, "lift"); bpy.context.scene.frame_set(10)
assert abs(hi - ob.pose.bones["foot"].head.z) < 1e-3 and knee < -.1, "bake lost the pose, or the knee bends backwards"
bpy.ops.export_scene.gltf(filepath=sys.argv[-1] + "/leg.glb", export_def_bones=True, export_force_sampling=True)
'''


def main():
    p = argparse.ArgumentParser(description="Tests the bundled tools on cases with known answers.")
    p.add_argument("--no-blender", action="store_true")
    p.add_argument("--search", default="")
    p.add_argument("--keep", help="write the test files here and keep them")
    a = p.parse_args()
    tmp = Path(a.keep or tempfile.mkdtemp(prefix="gc-test-")).resolve()
    tmp.mkdir(parents=True, exist_ok=True)

    def py(script, *args):
        r = subprocess.run([sys.executable, str(HERE / script), *map(str, args)], capture_output=True, text=True, errors="replace", timeout=300, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr

    def blender(script, *args):
        return py("blender_run.py", *(["--search", a.search] if a.search else []), script, "--", *args)

    def skill():
        code, out = py("validate_skill.py")
        assert code == 0, out

    def inspector():
        g = tmp / "proj"
        for d, body in {"game/package.json": '{"dependencies":{"three":"^0.180.0"}}', "backups/old/package.json": '{"dependencies":{"three":"^0.100.0"}}', "tools/blender/blender.exe": "", "tools/blender/x.py": "", "game/src/player.ts": "velocity", "game/lib/three.module.js": "AnimationMixer", "game/src/logic.ts": "state = 'patrol'"}.items():
            (g / d).parent.mkdir(parents=True, exist_ok=True)
            (g / d).write_text(body)
        code, out = py("inspect_project.py", g)
        assert code == 0 and out.count("Engine:") == 1 and "0.180" in out and "backups" in out, out
        assert re.search(r"animation +no match", out) and re.search(r"ai +\S*logic.ts", out), "libraries or systems read wrongly: " + out

    def ledger():
        t = lambda i, **k: {"id": i, "for": ["R1"], "role": "gameplay", "title": i, "files": [], "status": "planned", **k}
        f = tmp / "ledger.json"
        f.write_text(json.dumps({"name": "t", "requirements": [{"id": "R1", "text": "a", "priority": "critical"}, {"id": "R2", "text": "b", "priority": "high"}], "tasks": [t("A", status="verified"), t("B", needs=["C"]), t("C", needs=["B"]), t("D", files=["x"]), t("E", files=["x"]), t("F", files=["y"])]}))
        code, out = py("ledger.py", "check", f)
        assert code == 1 and all(x in out for x in ("R2: no task", "A: says verified", "wait for each other")), out
        out = py("ledger.py", "next", f)[1]
        assert "B [" not in out and out.index("D [") < out.index("F [") < out.index("Wave 2") < out.index("E ["), out

    def frames():
        rnd = random.Random(1)
        run = lambda m: [[max(1, rnd.gauss(m, 2)) for _ in range(500)] for _ in range(3)]
        for n, m in (("a", 12), ("b", 9), ("c", 12.02)):
            (tmp / f"{n}.json").write_text(json.dumps(run(m)))
        c1, faster = py("perf_compare.py", tmp / "a.json", tmp / "b.json")
        c2, same = py("perf_compare.py", tmp / "a.json", tmp / "c.json")
        c3, _ = py("perf_compare.py", tmp / "b.json", tmp / "a.json")
        assert (c1, c2, c3) == (0, 0, 1) and "better" in faster and "within noise" in same.splitlines()[1], faster + same

    def recipes():
        blocks = lambda f: re.findall(r"```python\n(.*?)```", (ROOT / "references" / f).read_text(encoding="utf-8"), re.S)
        clear = "import bpy\nfor o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)\n"
        (tmp / "scene.py").write_text(clear + "".join(blocks("blender-automation.md")) + SCENE, encoding="utf-8")
        (tmp / "leg.py").write_text(clear + "".join(blocks("rigging.md")) + LEG, encoding="utf-8")
        for s in ("scene.py", "leg.py"):
            code, out = blender(tmp / s, tmp)
            assert code == 0, out
        assert (tmp / "stage.png").stat().st_size > 5000
        code, out = py("glb_check.py", tmp / "leg.glb", "--need-clips", "lift")
        assert code == 0 and "Action" not in out and "lift starts at 0.0" in out, "a clip that starts late was not noticed: " + out

    def retarget():
        (tmp / "rig.py").write_text(RIG, encoding="utf-8")
        code, out = blender(tmp / "rig.py", tmp)
        assert code == 0, out
        code, out = blender(HERE / "blender_retarget.py", "--source", tmp / "walk.glb", "--target", tmp / "hero.glb", "--output", tmp / "out.glb", "--keep-mesh")
        assert code == 0, out
        r = json.loads((tmp / "out.retarget.json").read_text())[0]
        assert r["worst_limb_error_deg"] < 1 and r["largest_swing_deg"] > 20 and 1.1 < r["scale"] < 1.3, r
        code, out = py("glb_check.py", tmp / "out.glb", "--need-clips", "walk", "--need-nodes", "mixamorig:LeftFoot")
        assert code == 0 and "skinned" in out and "starts at" not in out, out
        assert py("glb_check.py", tmp / "out.glb", "--need-clips", "swim", "--need-textures")[0] == 1, "a missing clip was not noticed"
        code, out = blender(HERE / "blender_inspect.py", "--input", tmp / "out.glb", "--out", tmp / "look", "--clip", "walk", "--frames", 3, "--size", 128)
        assert code == 0 and (tmp / "look/sheet.png").is_file(), out

    def failures():
        (tmp / "broken.py").write_text("raise RuntimeError('on purpose')")
        code, out = blender(tmp / "broken.py")
        assert code == 1 and "on purpose" in out, out

    def browser():
        g = tmp / "web"
        g.mkdir()
        (g / "index.html").write_text("""<canvas id=c width=64 height=64></canvas><script>const g=c.getContext('webgl2');let n=0;const f=()=>{g.clearColor(0,.5,0,1);g.clear(16384);n++;requestAnimationFrame(f)};f();
const keys=[];addEventListener('keydown',e=>keys.push(e.code));setTimeout(()=>{window.__late={keys}},700)</script>""")
        (g / "bad.html").write_text("<script>setTimeout(()=>{throw new Error('on purpose')},100)</script>")
        (tmp / "play.mjs").write_text("export default async ({ev,key})=>{await key('KeyW',true);await key('KeyW',false);if(!await ev(\"__late.keys.includes('KeyW')\"))throw new Error('key did not arrive')}")
        run = lambda *x: (lambda r: (r.returncode, r.stdout + r.stderr))(subprocess.run(["node", str(HERE / "browser_test.mjs"), *map(str, x)], capture_output=True, text=True, errors="replace", timeout=120, encoding="utf-8"))
        code, out = run("--dir", g, "--ready", "window.__late", "--scenario", tmp / "play.mjs", "--frames", tmp / "web.json", "--out", tmp / "shots")
        assert code == 0 and "graphics " in out and (tmp / "shots/start.png").is_file(), out
        got = json.loads((tmp / "web.json").read_text())
        assert len(got) == 3 and all(len(r) > 50 and min(r) >= 0 for r in got), out
        code, out = run("--url", "file:///" + str(g / "bad.html").replace("\\", "/"), "--out", tmp / "shots2")
        assert code == 1 and "on purpose" in out, out

    def characters():
        """A made-up two-legged body: weights, a written walk with a known speed, clips moved over, faults found."""
        import numpy as np
        from glb_lib import Glb
        names = ["pelvis", "thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r"]
        at = [(0, 1, 0), (.1, 1, 0), (.1, .52, .03), (.1, .05, 0), (-.1, 1, 0), (-.1, .52, .03), (-.1, .05, 0)]
        par = [-1, 0, 1, 2, 0, 4, 5]
        pos, joint, tri = [], [], []
        for i, h in enumerate(at):
            end = at[i + 1] if i in (1, 2, 4, 5) else (h[0], h[1] - .05, h[2] + .05) if i else (0, 1.5, 0)
            base = len(pos)
            pos += [(h[0] - .03, h[1], h[2]), (h[0] + .03, h[1], h[2]), (end[0], end[1], end[2] + .01)]
            joint += [(i, 0, 0, 0)] * 3
            tri += [base, base + 1, base + 2]
        bind = np.tile(np.eye(4, dtype="<f4"), (7, 1, 1))
        bind[:, :3, 3] = -np.array(at)
        parts = [np.array(pos, "<f4"), np.array(joint, "<u2"), np.tile(np.array([1, 0, 0, 0], "<f4"), (21, 1)), np.array(tri, "<u2"), bind.transpose(0, 2, 1).astype("<f4")]
        kinds, types, blob, views, acc = ["VEC3", "VEC4", "VEC4", "SCALAR", "MAT4"], [5126, 5123, 5126, 5123, 5126], b"", [], []
        for x, k, t in zip(parts, kinds, types):
            raw = x.tobytes() + b"\0" * (-len(x.tobytes()) % 4)
            acc.append({"bufferView": len(views), "componentType": t, "count": x.size if k == "SCALAR" else len(x), "type": k})
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(raw)})
            blob += raw
        acc[0].update(min=parts[0].min(0).tolist(), max=parts[0].max(0).tolist())
        nodes = [{"name": n, "translation": [float(at[i][k] - (at[par[i]][k] if par[i] >= 0 else 0)) for k in range(3)], "children": [j for j in range(7) if par[j] == i]} for i, n in enumerate(names)]
        for n in nodes:
            if not n["children"]:
                del n["children"]
        doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0, 7]}], "nodes": nodes + [{"name": "Body", "mesh": 0, "skin": 0}], "skins": [{"joints": list(range(7)), "inverseBindMatrices": 4}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "JOINTS_0": 1, "WEIGHTS_0": 2}, "indices": 3}]}], "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}

        def write(d, name):
            j = json.dumps(d).encode()
            j += b" " * (-len(j) % 4)
            (tmp / name).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(blob)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
        write(doc, "legs.glb")
        bad = json.loads(json.dumps(doc))
        bad["nodes"][1]["rotation"] = [0, .7071068, 0, .7071068]
        write(bad, "turned.glb")
        moves = {"body": "pelvis", "legs": {"L": {"chain": ["thigh_l", "calf_l", "foot_l"]}, "R": {"chain": ["thigh_r", "calf_r", "foot_r"]}}, "stance": {"body": [0, -.06, 0]},
                 "clips": [{"name": "Walk", "seconds": 1, "gait": {"speed": .8, "duty": .6, "lift": .1, "phase": {"L": 0, "R": .5}}}]}
        (tmp / "moves.json").write_text(json.dumps(moves))
        run = lambda f, *x: (lambda r: (r.returncode, r.stdout + r.stderr))(subprocess.run([sys.executable, str(HERE / f), *map(str, x)], capture_output=True, text=True, errors="replace"))
        code, out = run("glb_motion.py", "--to", tmp / "legs.glb", "--moves", tmp / "moves.json", "--output", tmp / "legs_walk.glb")
        assert code == 0 and "0.8 m/s" in out, out
        g = Glb(str(tmp / "legs_walk.glb"))
        an = g.doc["animations"][0]
        t = np.linspace(0, g.length(an)[1], 61)
        foot = g.world(g.clip(an, t), 61)[:, 3, :3, 3]
        down = foot[:, 1] < foot[:, 1].min() + .004
        v = (np.diff(foot[:, 2]) / np.diff(t))[down[1:] & down[:-1]]
        assert len(v) > 20 and abs(np.median(v) + .8) < .03, f"planted foot moves {np.median(v):.3f} m/s, not -0.8"
        code, out = run("glb_clips.py", "add", "--to", tmp / "legs.glb", "--clips", tmp / "legs_walk.glb", "--output", tmp / "moved.glb")
        assert code == 0, out
        code, out = run("character_check.py", tmp / "moved.glb", "--need", "Walk", "--rig", tmp / "legs.glb")
        assert code == 0, out
        code, out = run("character_check.py", tmp / "moved.glb", "--need", "Run")
        assert code == 1 and "Run" in out, out
        code, out = run("glb_clips.py", "add", "--to", tmp / "turned.glb", "--clips", tmp / "legs_walk.glb", "--output", tmp / "twisted.glb")
        assert code == 1 and not (tmp / "twisted.glb").exists(), "other bone axes were accepted: " + out

    tests = [skill, inspector, ledger, frames]
    if find_spec("numpy"):
        tests.append(characters)
    else:
        print("skipped, numpy not found: characters")
    if shutil.which("node"):
        tests.append(browser)
    else:
        print("skipped, Node not found: browser")
    if not a.no_blender:
        from capabilities import find_blender
        if find_blender([a.search] if a.search else []):
            tests += [recipes, retarget, failures]
        else:
            print("skipped, Blender not found: recipes, retarget, failures")

    def one(f):
        t = time.time()
        try:
            f()
            return f.__name__, None, time.time() - t
        except Exception as e:
            return f.__name__, f"{type(e).__name__}: {e}", time.time() - t
    with ThreadPoolExecutor(4) as pool:
        got = list(pool.map(one, tests))
    for name, err, sec in got:
        print(f"{'FAILED' if err else 'ok    '} {name} {sec:.0f} s" + (f"\n    {err[-900:]}" if err else ""))
    if not a.keep:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(any(e for _, e, _ in got))


if __name__ == "__main__":
    main()
