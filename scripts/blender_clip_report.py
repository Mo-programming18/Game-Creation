"""Measure animation clips: true travel speed, foot contacts, loop gap, foot drift.

blender -b --factory-startup --python-exit-code 1 --python blender_clip_report.py -- \
    --input hero.glb [--feet foot.L,foot.R] [--actions Walk,Run] [--speed Walk=1.4] [--json out.json]

Use it to match movement speed to clip speed (the main cause of sliding feet), to place
footstep events, and to find bad loops. Speeds are in m/s at the file's frame rate.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import bpy
import numpy as np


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


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="blender_clip_report.py")
    p.add_argument("--input", required=True, help=".blend .glb .gltf .fbx")
    p.add_argument("--feet", help="bone names; default finds foot, then ankle or toe, and compares with the ball of the foot")
    p.add_argument("--actions", help="only these clips")
    p.add_argument("--speed", action="append", default=[], metavar="CLIP=M/S",
                   help="speed the game moves at, to get a play rate")
    p.add_argument("--json")
    a = p.parse_args(argv)
    src = Path(a.input).resolve()
    ext = src.suffix.lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(src))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if ext in (".glb", ".gltf"):
            bpy.context.scene.render.fps = clip_fps(src)
            bpy.ops.import_scene.gltf(filepath=str(src))
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(src))
        else:
            sys.exit(f"Unsupported input: {ext}")
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    if len(rigs) != 1:
        sys.exit(f"Need exactly one armature, found {len(rigs)}")
    rig = rigs[0]
    names = [b.name for b in rig.pose.bones]
    if a.feet:
        feet, balls = a.feet.split(","), []
        if set(feet) - set(names):
            sys.exit("Bones: " + ", ".join(names))
    else:
        feet, balls = [], [n for n in names if re.search("ball|toe", n, re.I) and not re.search(r"ik|pole|ctrl|target|end|tip|leaf|_2", n, re.I)][:4]
        for word in ("foot", "ankle", "toe"):
            feet = [n for n in names if re.search(word, n, re.I)
                    and not re.search(r"ik|pole|ctrl|target|end", n, re.I)][:4]
            if feet:
                break
    if not feet:
        sys.exit("No foot bones found; pass --feet. Bones: " + ", ".join(names))
    main_feet, feet = len(feet), feet + [b for b in balls if b not in feet]
    want = dict(s.split("=") for s in a.speed)
    acts = [x for x in bpy.data.actions if not a.actions or x.name in a.actions.split(",")]
    if not acts:
        sys.exit("No matching actions")

    scene, fps = bpy.context.scene, bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
    rig.animation_data_create()
    for t in rig.animation_data.nla_tracks:
        t.mute = True
    root = next(b.name for b in rig.pose.bones if b.parent is None)
    out = []
    for act in acts:
        for b in rig.pose.bones:
            b.matrix_basis.identity()
        rig.animation_data.action = act
        slots = getattr(rig.animation_data, "action_suitable_slots", None)
        if slots is not None and rig.animation_data.action_slot is None:
            if not len(slots):
                continue
            rig.animation_data.action_slot = slots[0]
        f0, f1 = (int(round(v)) for v in act.frame_range)
        n = f1 - f0 + 1
        if n < 3:
            continue
        pos, pose = np.zeros((n, len(feet), 3)), []
        base = np.zeros((n, 3))
        for i in range(n):
            scene.frame_set(f0 + i)
            for j, name in enumerate(feet):
                pos[i, j] = rig.matrix_world @ rig.pose.bones[name].head
            base[i] = rig.matrix_world @ rig.pose.bones[root].head
            pose.append(np.array([rig.matrix_world @ b.head for b in rig.pose.bones]))
        dt = 1 / fps
        travel = (base[-1] - base[0]) / ((n - 1) * dt)
        travel[2] = 0
        rooted = np.linalg.norm(travel) > .1
        reach = pos[..., 2].max() - pos[..., 2].min()
        contacts, stance, ball_stance = {}, [], []
        vel = np.gradient(pos, dt, axis=0)
        for j, name in enumerate(feet):
            z = pos[:, j, 2]
            down = z < z.min() + max(.015, .12 * (z.max() - z.min()))
            down &= np.abs(vel[:, j, 2]) < max(.25, .15 * np.abs(vel[:, j, 2]).max() + .05)
            starts = [i for i in range(n) if down[i] and not down[i - 1]]
            if j < main_feet:
                contacts[name] = {"phases": [round(i / (n - 1), 3) for i in starts], "on_ground": round(float(down.mean()), 2)}
            inner = down & np.roll(down, 1) & np.roll(down, -1)
            inner[[0, -1]] = False
            if j < main_feet:
                stance += list(vel[inner, j, :2])
            else:  # sprints touch the floor for two or three frames only: use every step between two low ones
                low = z < z.min() + max(.015, .1 * (z.max() - z.min()))
                ball_stance += [(pos[i + 1, j, :2] - pos[i, j, :2]) / dt for i in range(n - 1) if low[i] and low[i + 1]]
        info = {"clip": act.name, "first_key_s": round(f0 / fps, 3) if ext in (".glb", ".gltf") else 0.0, "frames": n, "seconds": round((n - 1) * dt, 3),
                "root_motion": bool(rooted), "contacts": contacts}
        # In a run the ankle rises while the ball of the foot still stands, so take whichever is steadier.
        uneven = lambda v: np.linalg.norm(np.array(v) - np.median(v, axis=0), axis=1).mean() if len(v) >= 3 else np.inf
        if uneven(ball_stance) < uneven(stance) * .9:
            stance, info["measured_at"] = ball_stance, "ball of the foot"
        moves = reach > .03 and len(stance) >= 3
        if moves:
            v = np.array(stance)
            mid = np.median(v, axis=0)
            speed = float(np.linalg.norm(travel[:2] - mid))
            info["clip_speed"] = round(speed, 3)
            info["stance_speed_spread"] = round(float(np.linalg.norm(v - mid, axis=1).mean()), 3)
            if speed > .3 and info["stance_speed_spread"] > .25 * speed:
                info["note"] = "planted foot changes speed: expect some sliding, use foot lock"
            if act.name in want:
                rate = float(want[act.name]) / speed if speed > .05 else 0
                info["play_rate"] = round(rate, 3)
                if not .85 <= rate <= 1.15:
                    info["advice"] = ("outside 0.85-1.15: use another clip; without one, combine stride warping "
                                  f"x{min(1.4, rate / 1.15):.2f} with the rest as play rate, and judge by eye"
                                  if rate > 1 else "outside 0.85-1.15: use another clip, or shorten the stride")
        elif reach > .03 and not rooted:
            info["note"] = "no steady ground contact: pass other --feet, or find the speed in the game by eye"
        if info["first_key_s"] > 1e-3:
            info["start_gap"] = ("clip data starts late; players that loop from time 0 (three.js) freeze for "
                                 "this long every cycle. Re-export with scripts/blender_asset.py or shift the keys")
        first, last = pose[0] - base[0], pose[-1] - base[-1]
        info["loop_gap_m"] = round(float(np.linalg.norm(first - last, axis=1).max()), 4)
        out.append(info)
    print(json.dumps(out, indent=1))
    if not out:
        sys.exit("No clip could be measured on this armature")
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1), encoding="utf-8")


main()
