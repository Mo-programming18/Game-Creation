"""Write clips that no library has: gaits for any legs, attacks, hits, roars, from a short JSON description. No Blender.

python glb_motion.py --to gorilla.glb --moves moves.json --output gorilla_anim.glb

{"body": "pelvis",
 "legs": {"HL": {"chain": ["thigh_l", "calf_l", "foot_l"], "toe": "ball_l"}, "FL": {"chain": ["upperarm_l", "lowerarm_l", "hand_l"], "knee": "back"}},
 "groups": {"back": ["spine_01", "spine_02"]},
 "stance": {"body": [0, -0.2, 0], "turn": {"back": [20, 0, 0]}, "feet": {"FL": [0.1, 0, 0.3]}},
 "clips": [
  {"name": "Walk", "seconds": 1.6, "gait": {"speed": 1.5, "duty": 0.65, "lift": 0.15, "phase": {"HL": 0, "FL": 0.25}},
   "wave": {"body": [["y", 0.03, 2, 0.1]], "turn": {"back": [["roll", 4, 1, 0]]}}},
  {"name": "Slam", "seconds": 1.4, "keys": [{"at": 0.4, "turn": {"back": [-25, 0, 0]}, "feet": {"FL": [0, 1.2, 0.2]}, "hold": 0.1}, {"at": 0.6, "turn": {"back": [30, 0, 0]}, "ease": "hit"}]},
  {"name": "Hit", "seconds": 0.5, "from": "Idle", "keys": [...]}]}

Character axes: x to its left, y up, z forward; meters and degrees. Turn = [pitch, yaw, roll]: + leans forward, turns left,
lifts the left side. Feet are solved by IK on a flat floor, so a body that moves keeps its feet planted; in a gait they travel
back at exactly `speed`, which the game must use. `duty` is the part of the cycle on the floor. Keys are offsets from the
stance, or from the clip named in `from`; the move starts and ends at zero unless a key says otherwise. wave: axis, size, cycles, phase.
"""
import argparse
import json
import sys
from pathlib import Path

try:
    import numpy as np

    from glb_lib import Glb, matrix, quat
except ImportError as e:
    sys.exit(f"{e}. Needs numpy; Blender's own Python has it.")

AXIS = {"x": 0, "y": 1, "z": 2, "pitch": 0, "yaw": 1, "roll": 2}


def euler(d):
    """Pitch, yaw, roll in degrees around the character's axes."""
    x, y, z = np.radians(d)
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])


def between(a, b):
    """Shortest rotation matrix that turns a into b."""
    a, b = a / max(1e-9, np.linalg.norm(a)), b / max(1e-9, np.linalg.norm(b))
    q = np.append(np.cross(a, b), 1 + a @ b)
    return matrix(q / np.linalg.norm(q)) if np.linalg.norm(q) > 1e-6 else np.diag([-1., -1, 1])


class Maker:
    def __init__(self, g, plan):
        self.g, self.plan = g, plan
        self.ids = {n.get("name"): i for i, n in enumerate(g.nodes)}
        self.groups = plan.get("groups", {})
        self.body = self.id(plan["body"])
        self.legs = plan.get("legs", {})
        for leg in self.legs.values():
            for n in leg["chain"]:
                self.id(n)
        self.rest = g.world()[0]
        self.notes = []
        skinned = {i for s in g.doc.get("skins", []) for i in s["joints"]}
        self.order = [i for i in g.order if i in skinned]

    def id(self, n):
        if n not in self.ids:
            sys.exit(f"no bone {n}. There are: {', '.join(x for x in self.ids if x)}")
        return self.ids[n]

    def bones(self, turn):
        """Spreads the turn of a group evenly over its bones."""
        out = {}
        for n, d in turn.items():
            many = self.groups.get(n, [n])
            for b in many:
                out[self.id(b)] = out.get(self.id(b), 0) + np.array(d, float) / len(many)
        return out

    def blank(self):
        return {"body": np.zeros(3), "turn": {}, "feet": {k: np.zeros(3) for k in self.legs}, "toe": {k: 0. for k in self.legs}}

    def put(self, p, d, k=1.):
        p["body"] = p["body"] + k * np.array(d.get("body", (0, 0, 0)), float)
        for b, v in self.bones(d.get("turn", {})).items():
            p["turn"][b] = p["turn"].get(b, 0) + k * v
        for n, v in d.get("feet", {}).items():
            for leg in self.groups.get(n, [n]):
                p["feet"][leg] = p["feet"][leg] + k * np.array(v, float)
        for n, v in d.get("foot_pitch", {}).items():
            for leg in self.groups.get(n, [n]):
                p["toe"][leg] += k * v

    def keyed(self, clip, t):
        """Weights of the keys at a moment. Every key eases in from the one before."""
        keys = [{"at": 0}] + sorted(clip.get("keys", []), key=lambda k: k["at"])
        if keys[-1]["at"] < clip["seconds"] - 1e-6:
            keys.append({"at": clip["seconds"]})
        for a, b in zip(keys, keys[1:]):
            start = min(a["at"] + a.get("hold", 0), b["at"])
            if t <= b["at"] + 1e-9:
                f = np.clip((t - start) / max(1e-6, b["at"] - start), 0, 1)
                f = {"hit": f ** 3, "out": 1 - (1 - f) ** 3, "linear": f}.get(b.get("ease"), f * f * (3 - 2 * f))
                return [(a, 1 - f), (b, f)]
        return [(keys[-1], 1)]

    def gait(self, clip, p, t):
        w = clip["gait"]
        duty, T = w.get("duty", .6), clip["seconds"]
        half = w["speed"] * duty * T / 2
        for n in self.legs:
            own = w.get(n, {})
            f = (t / T + w["phase"][n]) % 1
            if f < duty:
                x, y, pitch = 1 - 2 * f / duty, 0, 0
                left = (f / duty - .75) / .25
                pitch = w.get("heel", 25) * max(0, left) ** 2  # the heel rises before the foot leaves
            else:
                s = (f - duty) / (1 - duty)
                x = -1 + 2 * (s * s * (3 - 2 * s))
                y = np.sin(np.pi * s) ** 1.3
                pitch = w.get("heel", 25) * (1 - s) ** 2 * np.cos(np.pi * s * .5) + w.get("toe_up", 8) * -np.sin(np.pi * s) * s
            p["feet"][n] = p["feet"][n] + [0, y * own.get("lift", w.get("lift", .1)), x * half]
            p["toe"][n] += pitch

    def solve(self, base, p, flat):
        """Local rotations of one frame, and how far each foot is out of reach."""
        g, world, local, miss = self.g, {}, {}, {}
        held = {}
        for n, leg in self.legs.items():
            held.update(dict.fromkeys(map(self.id, leg["chain"]), n))
        bw = g.world({k: v[None] for k, v in base.items()})[0]

        def up(i):
            return world.get(g.parent[i], bw[g.parent[i]]) if i in g.parent else np.eye(4)
        shift = np.zeros(3)
        for i in self.order:
            t, r, s = (base.get((i, k), v) for k, v in zip(("translation", "rotation", "scale"), g.rest(i)))
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = matrix(r) * s, t
            u = up(i)
            if i == self.body:
                shift = np.linalg.solve(u[:3, :3], p["body"])
                m[:3, 3] += shift
            w = u @ m
            if i in p["turn"]:
                w[:3, :3] = euler(p["turn"][i]) @ w[:3, :3]
            if i in held:
                leg = self.legs[held[i]]
                a, b, c = (self.id(x) for x in leg["chain"])
                if i == a:
                    goal = (self.rest if flat else bw)[c][:3, 3] + p["feet"][held[i]]
                    pitch = euler([p["toe"][held[i]], 0, 0])
                    toe = self.ids.get(leg.get("toe"))
                    if toe is not None:  # the foot rolls over the ball, not around the ankle
                        arm = (self.rest if flat else bw)[toe][:3, 3] - (self.rest if flat else bw)[c][:3, 3]
                        goal = goal + arm - pitch @ arm
                    hip = w[:3, 3]
                    l1, l2 = np.linalg.norm(bw[b][:3, 3] - bw[a][:3, 3]), np.linalg.norm(bw[c][:3, 3] - bw[b][:3, 3])
                    d = goal - hip
                    far = np.linalg.norm(d)
                    miss[held[i]] = far - (l1 + l2) * .998
                    far = np.clip(far, abs(l1 - l2) * 1.02, (l1 + l2) * .998)
                    d = d / max(1e-9, np.linalg.norm(d))
                    knee = {"front": np.array([0, 0, 1.]), "back": np.array([0, 0, -1.])}.get(leg.get("knee"))
                    if knee is None:
                        line = bw[c][:3, 3] - bw[a][:3, 3]
                        knee = (bw[b][:3, 3] - bw[a][:3, 3]) - line * ((bw[b][:3, 3] - bw[a][:3, 3]) @ line) / max(1e-9, line @ line)
                        if np.linalg.norm(knee) < .02 * l1:
                            knee = np.array([0, 0, 1.])
                    knee = knee + np.array([np.sign(bw[a][0, 3]) * leg.get("out", 0), 0, 0])
                    knee = knee - d * (knee @ d)
                    knee /= max(1e-9, np.linalg.norm(knee))
                    cos = (l1 * l1 + far * far - l2 * l2) / (2 * l1 * far)
                    joint = hip + d * l1 * cos + knee * l1 * np.sqrt(max(0, 1 - cos * cos))
                    self.goal = {b: joint, c: hip + d * far, "turn": pitch @ (self.rest if flat else bw)[c][:3, :3]}
                    now = (u @ m)[:3, :3] @ np.linalg.solve(bw[a][:3, :3], bw[b][:3, 3] - bw[a][:3, 3])
                    w[:3, :3] = between(now, joint - hip) @ (u @ m)[:3, :3]
                elif i == b:
                    now = w[:3, :3] @ np.linalg.solve(bw[b][:3, :3], bw[c][:3, 3] - bw[b][:3, 3])
                    w[:3, :3] = between(now, self.goal[c] - w[:3, 3]) @ w[:3, :3]
                else:
                    w[:3, :3] = self.goal["turn"]
                    if i in p["turn"]:
                        w[:3, :3] = euler(p["turn"][i]) @ w[:3, :3]
            toes = next((n for n, x in self.legs.items() if self.ids.get(x.get("toe")) == i), None)
            if toes and p["toe"][toes] > 0:  # the toes stay on the floor while the heel rises
                w[:3, :3] = euler([-p["toe"][toes], 0, 0]) @ w[:3, :3]
            world[i] = w
            inner = np.linalg.solve(u, w)[:3, :3]
            local[i] = quat(inner / np.linalg.norm(inner, axis=0))
        return local, self_rest(g, self.body, base) + shift, miss

    def clip(self, clip):
        g, T = self.g, clip["seconds"]
        n = max(2, round(T * clip.get("fps", 30)) + 1)
        src = None
        if clip.get("from"):
            src = next((a for a in g.doc.get("animations", []) if a["name"] == clip["from"]), None)
            if not src:
                sys.exit(f"{clip['name']}: no clip {clip['from']}")
            t0, t1 = g.length(src)
        rows, hub, worst = [], [], {}
        for t in np.linspace(0, T, n):
            base = {}
            if src:
                at = t0 + (t % max(1e-6, t1 - t0))
                base = {k: v[0] for k, v in g.clip(src, np.array([at])).items()}
            p = self.blank()
            if not src:
                self.put(p, self.plan.get("stance", {}))
            self.put(p, clip.get("stance", {}))
            for key, k in self.keyed(clip, t) if clip.get("keys") else []:
                self.put(p, key, k)
            wave = clip.get("wave", {})
            beat = lambda size, cycles, phase=0: size * np.sin(2 * np.pi * (cycles * t / T + phase))
            for ax, *w in wave.get("body", []):
                p["body"] = p["body"] + np.eye(3)[AXIS[ax]] * beat(*w)
            for name, many in wave.get("turn", {}).items():
                for ax, *w in many:
                    self.put(p, {"turn": {name: np.eye(3)[AXIS[ax]] * beat(*w)}})
            if clip.get("gait"):
                self.gait(clip, p, t)
            q, h, miss = self.solve(base, p, not src)
            rows.append(q)
            hub.append(h)
            for leg, m in miss.items():
                worst[leg] = max(worst.get(leg, (0, 0)), (m, t))
        times = g.add(np.linspace(0, T, n), "SCALAR")
        samplers, channels = [], []
        for i in self.order:
            v = np.array([r[i] for r in rows])
            for k in range(1, n):
                if v[k] @ v[k - 1] < 0:
                    v[k] = -v[k]
            if not np.allclose(v, g.rest(i)[1], atol=1e-5) and not np.allclose(v, -g.rest(i)[1], atol=1e-5):
                samplers.append({"input": times, "output": g.add(v, "VEC4"), "interpolation": "LINEAR"})
                channels.append({"sampler": len(samplers) - 1, "target": {"node": i, "path": "rotation"}})
        samplers.append({"input": times, "output": g.add(hub, "VEC3"), "interpolation": "LINEAR"})
        channels.append({"sampler": len(samplers) - 1, "target": {"node": self.body, "path": "translation"}})
        g.doc["animations"] = [a for a in g.doc.get("animations", []) if a["name"] != clip["name"]] + [{"name": clip["name"], "samplers": samplers, "channels": channels}]
        line = f"  {clip['name']}: {T} s"
        if clip.get("gait"):
            w = clip["gait"]
            line += f", move the character at {w['speed']} m/s, each foot {w['speed'] * w.get('duty', .6) * T:.2f} m on the floor"
        late = [f"{leg} {m * 100:.0f} cm at {t:.2f} s" for leg, (m, t) in worst.items() if m > .005]
        if late:
            self.notes.append(f"{clip['name']}: out of reach: {', '.join(late)}. Lower the body, shorten the step, or move that foot under its hip or shoulder")
        return line


def self_rest(g, i, base):
    return base.get((i, "translation"), g.rest(i)[0])


def main():
    p = argparse.ArgumentParser(description="Writes gaits and actions for a skinned GLB from a JSON description.")
    p.add_argument("--to", required=True)
    p.add_argument("--moves", required=True)
    p.add_argument("--output", required=True)
    a = p.parse_args()
    try:
        g = Glb(a.to)
        plan = json.loads(Path(a.moves).read_text(encoding="utf-8"))
        for c in plan["clips"]:
            lost = [n for n in plan.get("legs", {}) if c.get("gait") and n not in c["gait"].get("phase", {})]
            if lost:
                sys.exit(f"{c['name']}: no phase for {', '.join(lost)}")
        m = Maker(g, plan)
        lines = [m.clip(c) for c in plan["clips"]]
        g.save(a.output)
    except (OSError, ValueError, KeyError) as e:
        sys.exit(f"FAILED: {type(e).__name__} {e}")
    print(f"ok  {a.output}\n" + "\n".join(lines + [f"  warning: {n}" for n in m.notes]))


if __name__ == "__main__":
    main()
