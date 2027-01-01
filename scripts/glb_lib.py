"""Shared reader and writer for GLB and glTF files, used by glb_clips.py and character_check.py. Needs numpy, not Blender."""
import base64
import json
import struct
from pathlib import Path
from urllib.parse import unquote

import numpy as np

TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


class Glb:
    def __init__(self, path):
        self.path = Path(path)
        raw = self.path.read_bytes()
        self.doc, blob = None, b""
        if raw[:4] == b"glTF":
            at = 12
            while at + 8 <= len(raw):
                n, kind = struct.unpack_from("<II", raw, at)
                if kind == 0x4E4F534A:
                    self.doc = json.loads(raw[at + 8:at + 8 + n])
                elif kind == 0x004E4942:
                    blob = raw[at + 8:at + 8 + n]
                at += 8 + n
        else:
            self.doc = json.loads(raw)
        if "KHR_draco_mesh_compression" in self.doc.get("extensionsRequired", []):
            raise ValueError(f"{self.path.name} has Draco compression: use the file from before compression")
        self.buffers = [self._buffer(b, blob) for b in self.doc.get("buffers", [])]
        self._unpack()
        self.nodes = self.doc.setdefault("nodes", [])
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get("children", [])}
        self.order = []
        stack = [i for i in range(len(self.nodes)) if i not in self.parent]
        while stack:
            i = stack.pop()
            self.order.append(i)
            stack += self.nodes[i].get("children", [])

    def _buffer(self, b, blob):
        uri = b.get("uri")
        if not uri:
            return b"" if any(x.get("fallback") for x in b.get("extensions", {}).values()) else blob
        return base64.b64decode(uri.split(",", 1)[1]) if uri.startswith("data:") else (self.path.parent / unquote(uri)).read_bytes()

    def _unpack(self):
        """Opens Meshopt compression, so that the rest of the code sees plain data in one buffer."""
        names = ("EXT_meshopt_compression", "KHR_meshopt_compression")
        views = self.doc.get("bufferViews", [])
        if not any(n in v.get("extensions", {}) for v in views for n in names) and len(self.buffers) < 2:
            return
        out = bytearray()
        for v in views:
            x = next((v["extensions"][n] for n in names if n in v.get("extensions", {})), None)
            if x:
                src = self.buffers[x["buffer"]][x.get("byteOffset", 0):][:x["byteLength"]]
                if x["mode"] == "ATTRIBUTES":
                    part = unfilter(meshopt_attributes(src, x["count"], x["byteStride"]), x.get("filter", "NONE"), x["byteStride"])
                else:
                    part = meshopt_triangles(src, x["count"], x["byteStride"]) if x["mode"] == "TRIANGLES" else meshopt_indices(src, x["count"], x["byteStride"])
                if v.get("target") == 34962 and x["mode"] == "ATTRIBUTES":
                    v["byteStride"] = x["byteStride"]
                v.pop("extensions")
            else:
                part = self.buffers[v["buffer"]][v.get("byteOffset", 0):][:v["byteLength"]]
            out += b"\0" * (-len(out) % 4)
            v.update(buffer=0, byteOffset=len(out), byteLength=len(part))
            out += part
        self.buffers = [bytes(out)]
        for k in ("extensionsUsed", "extensionsRequired"):
            left = [e for e in self.doc.get(k, []) if e not in names]
            self.doc.pop(k, None)
            if left:
                self.doc[k] = left

    def read(self, i):
        """Accessor as an array of shape (count, width); normalized integers become floats."""
        a = self.doc["accessors"][i]
        kind, w = TYPES[a["componentType"]], WIDTH[a["type"]]
        if "bufferView" not in a:
            out = np.zeros((a["count"], w), kind)
        else:
            out = self._view(a["bufferView"], a.get("byteOffset", 0), kind, a["count"], w)
        if "sparse" in a:
            s = a["sparse"]
            at = self._view(s["indices"]["bufferView"], s["indices"].get("byteOffset", 0), TYPES[s["indices"]["componentType"]], s["count"], 1)[:, 0]
            out = out.copy()
            out[at] = self._view(s["values"]["bufferView"], s["values"].get("byteOffset", 0), kind, s["count"], w)
        if a.get("normalized"):
            out = np.maximum(out / np.iinfo(kind).max, -1)
        return out

    def _view(self, i, offset, kind, count, w):
        v = self.doc["bufferViews"][i]
        size = np.dtype(kind).itemsize * w
        step = v.get("byteStride", size)
        start = v.get("byteOffset", 0) + offset
        raw = np.frombuffer(self.buffers[v["buffer"]], np.uint8, (count - 1) * step + size if count else 0, start)
        rows = np.lib.stride_tricks.as_strided(raw, (count, size), (step, 1)) if count else raw.reshape(0, size)
        return np.ascontiguousarray(rows).view(kind).reshape(count, w)

    def rest(self, i):
        """Local translation, rotation (x, y, z, w) and scale of a node."""
        n = self.nodes[i]
        if "matrix" in n:
            m = np.array(n["matrix"], float).reshape(4, 4).T
            s = np.linalg.norm(m[:3, :3], axis=0)
            return m[:3, 3], quat(m[:3, :3] / s), s
        return np.array(n.get("translation", (0, 0, 0)), float), np.array(n.get("rotation", (0, 0, 0, 1)), float), np.array(n.get("scale", (1, 1, 1)), float)

    def world(self, pose=None, frames=1):
        """World matrices (frames, nodes, 4, 4). `pose` maps (node, path) to an array with one row per frame."""
        pose = pose or {}
        out = np.zeros((frames, len(self.nodes), 4, 4))
        for i in self.order:
            t, r, s = (np.broadcast_to(pose.get((i, k), v), (frames, len(v))) for k, v in zip(("translation", "rotation", "scale"), self.rest(i)))
            m = np.zeros((frames, 4, 4))
            m[:, :3, :3] = matrix(r) * s[:, None, :]
            m[:, :3, 3], m[:, 3, 3] = t, 1
            out[:, i] = out[:, self.parent[i]] @ m if i in self.parent else m
        return out

    def clip(self, anim, times):
        """Pose of one animation at the given times, for world()."""
        pose = {}
        for c in anim["channels"]:
            if "node" not in c["target"] or c["target"]["path"] == "weights":
                continue
            s = anim["samplers"][c["sampler"]]
            t, v = self.read(s["input"])[:, 0].astype(float), self.read(s["output"]).astype(float)
            if s.get("interpolation") == "CUBICSPLINE":
                v = v[1::3]
            k = np.clip(np.searchsorted(t, times, "right") - 1, 0, max(len(t) - 2, 0))
            n = np.minimum(k + 1, len(t) - 1)
            f = np.clip((times - t[k]) / np.maximum(t[n] - t[k], 1e-9), 0, 1)[:, None]
            if s.get("interpolation") == "STEP":
                f = (f >= 1).astype(float)
            a, b = v[k], v[n]
            if c["target"]["path"] == "rotation":
                b = np.where((a * b).sum(1, keepdims=True) < 0, -b, b)
            p = a + (b - a) * f
            pose[c["target"]["node"], c["target"]["path"]] = p / np.linalg.norm(p, axis=1, keepdims=True) if c["target"]["path"] == "rotation" else p
        return pose

    def length(self, anim):
        t = [self.read(s["input"]) for s in anim["samplers"]]
        return min(float(x.min()) for x in t), max(float(x.max()) for x in t)

    def add(self, data, kind):
        """Appends float data as a new accessor and returns its index."""
        data = np.asarray(data, np.float32).reshape(-1, WIDTH[kind])
        if len(self.buffers) != 1:
            raise ValueError("save the file as one GLB first")
        buf = self.buffers[0] + b"\0" * (-len(self.buffers[0]) % 4)
        self.doc.setdefault("bufferViews", []).append({"buffer": 0, "byteOffset": len(buf), "byteLength": data.nbytes})
        self.buffers[0] = buf + data.tobytes()
        self.doc.setdefault("accessors", []).append({"bufferView": len(self.doc["bufferViews"]) - 1, "componentType": 5126, "count": len(data), "type": kind, "min": data.min(0).tolist(), "max": data.max(0).tolist()})
        return len(self.doc["accessors"]) - 1

    def save(self, path):
        for im in self.doc.get("images", []):
            if "uri" in im and not im["uri"].startswith("data:"):
                raise ValueError("textures lie outside the file: export it as GLB")
        self.doc["buffers"] = [{"byteLength": len(self.buffers[0])}]
        js = json.dumps(self.doc, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        blob = self.buffers[0] + b"\0" * (-len(self.buffers[0]) % 4)
        Path(path).write_bytes(b"glTF" + struct.pack("<II", 2, 28 + len(js) + len(blob)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + blob)


def matrix(q):
    x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                     2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(*np.shape(q)[:-1], 3, 3)


def quat(m):
    w = np.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2
    if w > 1e-3:
        return np.array([(m[2, 1] - m[1, 2]) / (4 * w), (m[0, 2] - m[2, 0]) / (4 * w), (m[1, 0] - m[0, 1]) / (4 * w), w])
    i = int(np.argmax(np.diag(m)))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = np.sqrt(max(1e-12, 1 + m[i, i] - m[j, j] - m[k, k])) * 2
    q = np.zeros(4)
    q[i], q[j], q[k], q[3] = s / 4, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s, (m[k, j] - m[j, k]) / s
    return q


def angle(a, b):
    """Degrees between rotations."""
    return np.degrees(2 * np.arccos(np.clip(np.abs((np.asarray(a) * np.asarray(b)).sum(-1)), 0, 1)))


def times(a, b):
    """Product of two rotations (x, y, z, w)."""
    (x, y, z, w), (i, j, k, r) = a, b
    return np.array([w * i + x * r + y * k - z * j, w * j - x * k + y * r + z * i, w * k + x * j - y * i + z * r, w * r - x * i - y * j - z * k])


def swing(a, b):
    """Shortest rotation that turns direction a into b."""
    a, b = a / max(1e-9, np.linalg.norm(a)), b / max(1e-9, np.linalg.norm(b))
    q = np.append(np.cross(a, b), 1 + a @ b)
    return q / np.linalg.norm(q) if np.linalg.norm(q) > 1e-6 else np.array([1., 0, 0, 0])


def axis_errors(src, dst, pairs):
    """Degrees by which bone axes disagree, worst first. `pairs` maps nodes of src to nodes of dst.

    A bone is fine when its rest rotation is the same, or when it only points elsewhere because the body stands
    differently (arms lower, legs wider). Anything left over is another axis convention, and clips would twist it.
    """
    ws, wd, out = src.world()[0], dst.world()[0], []
    for i, j in pairs.items():
        same = float(angle(src.rest(i)[1], dst.rest(j)[1]))
        kids = [(c, pairs[c]) for c in src.nodes[i].get("children", []) if c in pairs]
        if not kids:
            continue  # tips carry no skin
        qs, qd = (quat(w[:3, :3] / np.linalg.norm(w[:3, :3], axis=0)) for w in (ws[i], wd[j]))
        for c, d in kids:
            a, b = ws[c][:3, 3] - ws[i][:3, 3], wd[d][:3, 3] - wd[j][:3, 3]
            if same > 1 and min(np.linalg.norm(a), np.linalg.norm(b)) > 1e-4:
                same = min(same, float(angle(times(swing(a, b), qs), qd)))
        out.append((same, dst.nodes[j].get("name", "?")))
    return sorted(out, reverse=True)


# ---------- Meshopt decoding, after the public description of EXT_meshopt_compression (version 0 streams) ----------
def meshopt_attributes(src, count, stride):
    if src[0] != 0xA0:
        raise ValueError("unknown Meshopt attribute stream")
    data, at = np.frombuffer(src, np.uint8), 1
    last = data[len(data) - stride:].astype(np.int64)
    size = min((8192 // stride) & ~15, 256)
    out = np.zeros((count, stride), np.uint8)
    for start in range(0, count, size):
        n = min(size, count - start)
        groups = (n + 15) // 16
        for k in range(stride):
            head, at = at, at + (groups + 3) // 4
            vals = np.zeros(groups * 16, np.int64)
            for g in range(groups):
                mode = data[head + g // 4] >> (g % 4 * 2) & 3
                if mode == 3:
                    vals[g * 16:g * 16 + 16] = data[at:at + 16]
                    at += 16
                elif mode:
                    bits, full = (2, 3) if mode == 1 else (4, 15)
                    raw = data[at:at + 2 * bits]
                    v = np.stack([raw >> (8 - bits * (j + 1)) & full for j in range(8 // bits)], 1).reshape(16).astype(np.int64)
                    at += 2 * bits
                    big = np.flatnonzero(v == full)
                    v[big] = data[at:at + len(big)]
                    at += len(big)
                    vals[g * 16:g * 16 + 16] = v
            delta = (vals >> 1) ^ -(vals & 1)
            col = (last[k] + np.cumsum(delta[:n])) & 255
            out[start:start + n, k] = col
            last[k] = col[-1]
    return out.tobytes()


def unfilter(raw, kind, stride):
    if kind == "NONE":
        return raw
    if kind == "EXPONENTIAL":
        v = np.frombuffer(raw, np.int32)
        return np.ldexp(((v << 8) >> 8).astype(np.float64), v >> 24).astype(np.float32).tobytes()
    if kind == "QUATERNION":
        q = np.frombuffer(raw, np.int16).reshape(-1, 4).astype(int)
        v = q[:, :3] * (np.sqrt(.5) / (q[:, 3] | 3))[:, None]
        full = np.column_stack([np.sqrt(np.maximum(0, 1 - (v * v).sum(1))), v])
        out = np.zeros_like(full)
        for j in range(4):
            out[np.arange(len(q)), ((q[:, 3] & 3) + j) & 3] = full[:, j]
        return np.round(out * 32767).astype(np.int16).tobytes()
    if kind == "OCTAHEDRAL":
        t, top = (np.int8, 127) if stride == 4 else (np.int16, 32767)
        q = np.frombuffer(raw, t).reshape(-1, 4).astype(float)
        x, y = q[:, 0], q[:, 1]
        z = q[:, 2] - np.abs(x) - np.abs(y)
        f = np.minimum(z, 0)
        v = np.column_stack([x + np.where(x >= 0, f, -f), y + np.where(y >= 0, f, -f), z])
        v *= (top / np.maximum(np.linalg.norm(v, axis=1), 1e-9))[:, None]
        return np.column_stack([np.round(v), q[:, 3]]).astype(t).tobytes()
    raise ValueError(f"unknown Meshopt filter {kind}")


def leb(data, at):
    v = shift = 0
    while True:
        b = data[at]
        at += 1
        v |= (b & 127) << shift
        shift += 7
        if b < 128:
            return v, at


def meshopt_indices(src, count, stride):
    if src[0] & 0xF0 != 0xD0:
        raise ValueError("unknown Meshopt index stream")
    last, at, out = [0, 0], 1, []
    for _ in range(count):
        v, at = leb(src, at)
        k = v & 1
        v >>= 1
        last[k] = (last[k] + ((v >> 1) ^ -(v & 1))) & 0xFFFFFFFF
        out.append(last[k])
    return np.array(out, np.uint16 if stride == 2 else np.uint32).tobytes()


def meshopt_triangles(src, count, stride):
    if src[0] & 0xF0 != 0xE0:
        raise ValueError("unknown Meshopt triangle stream")
    edges, verts, e, v, nxt, last = [(0, 0)] * 16, [0] * 16, 0, 0, 0, 0
    fecmax = 13 if src[0] & 15 >= 1 else 15
    code, at, table, out = 1, 1 + count // 3, src[-16:], []

    def edge(a, b):
        nonlocal e
        edges[e & 15] = (a, b)
        e += 1

    def vert(a, keep=True):
        nonlocal v
        verts[v & 15] = a
        v += keep

    def explicit():
        nonlocal at, last
        d, at = leb(src, at)
        last = (last + ((d >> 1) ^ -(d & 1))) & 0xFFFFFFFF
        return last
    for _ in range(count // 3):
        c = src[code]
        code += 1
        if c < 0xF0:
            a, b = edges[(e - 1 - (c >> 4)) & 15]
            fec = c & 15
            if fec < fecmax:
                x = nxt if fec == 0 else verts[(v - 1 - fec) & 15]
                nxt += fec == 0
                vert(x, fec == 0)
            else:
                if fec != 15:
                    last = x = (last + (fec - (fec ^ 3))) & 0xFFFFFFFF
                else:
                    x = explicit()
                vert(x)
            edge(x, b)
            edge(a, x)
            out += (a, b, x)
            continue
        if c < 0xFE:
            aux = table[c & 15]
            a, nxt = nxt, nxt + 1
            fb, fc = aux >> 4, aux & 15
            b = nxt if fb == 0 else verts[(v - fb) & 15]
            nxt += fb == 0
            x = nxt if fc == 0 else verts[(v - fc) & 15]
            nxt += fc == 0
            vert(a), vert(b, fb == 0), vert(x, fc == 0)
        else:
            aux = src[at]
            at += 1
            fa, fb, fc = (0 if c == 0xFE else 15), aux >> 4, aux & 15
            if aux == 0:
                nxt = 0
            a = nxt if fa == 0 else 0
            nxt += fa == 0
            b = nxt if fb == 0 else verts[(v - fb) & 15]
            nxt += fb == 0
            x = nxt if fc == 0 else verts[(v - fc) & 15]
            nxt += fc == 0
            a = explicit() if fa == 15 else a
            b = explicit() if fb == 15 else b
            x = explicit() if fc == 15 else x
            vert(a), vert(b, fb in (0, 15)), vert(x, fc in (0, 15))
        edge(b, a), edge(x, b), edge(a, x)
        out += (a, b, x)
    return np.array(out, np.uint16 if stride == 2 else np.uint32).tobytes()
