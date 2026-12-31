"""Prove that an exported GLB or glTF carries what the game needs. No Blender, no engine, no packages.

python glb_check.py model.glb [more.glb ...] [--need-nodes a,b] [--need-clips walk,run] [--need-textures]
                    [--max-tris N] [--max-texture N] [--size X,Y,Z --tolerance 0.05] [--json]

Reads the file the engine will read, so it catches what a Blender-side check cannot: textures that were
never written, clips or sockets that were dropped, clips that start late, wrong scale, one material per object, huge maps.
Names may use * at the end. Exit code is 1 when something required is missing.
"""
import argparse
import json
import math
import struct
import sys
from fnmatch import fnmatch
from pathlib import Path
from urllib.parse import unquote


def load(path):
    raw = path.read_bytes()
    if raw[:4] != b"glTF":
        return json.loads(raw), b""
    doc, blob, at = None, b"", 12
    while at + 8 <= len(raw):
        n, kind = struct.unpack_from("<II", raw, at)
        part = raw[at + 8:at + 8 + n]
        if kind == 0x4E4F534A:
            doc = json.loads(part)
        elif kind == 0x004E4942:
            blob = part
        at += 8 + n
    if struct.unpack_from("<I", raw, 8)[0] != len(raw):
        raise ValueError("file is cut short")
    return doc, blob


def pixels(data):
    """Width and height of a PNG, JPEG, WebP or KTX2 header."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        k = data[12:16]
        if k == b"VP8X":
            return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
        if k == b"VP8L":
            b = int.from_bytes(data[21:25], "little")
            return (b & 0x3FFF) + 1, (b >> 14 & 0x3FFF) + 1
        return struct.unpack("<HH", data[26:30])
    if data[1:7] == b"KTX 20":
        return struct.unpack("<II", data[20:28])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            m, n = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + n
    return 0, 0


def mul(a, b):
    return [sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4)) for c in range(4) for r in range(4)]


def local(n):
    if "matrix" in n:
        return n["matrix"]
    x, y, z, w = n.get("rotation", (0, 0, 0, 1))
    s, t = n.get("scale", (1, 1, 1)), n.get("translation", (0, 0, 0))
    r = [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)]
    return [r[0] * s[0], r[1] * s[0], r[2] * s[0], 0, r[3] * s[1], r[4] * s[1], r[5] * s[1], 0, r[6] * s[2], r[7] * s[2], r[8] * s[2], 0, *t, 1]


def check(path, a):
    bad, warn = [], []
    d, blob = load(path)
    acc, nodes, meshes = d.get("accessors", []), d.get("nodes", []), d.get("meshes", [])
    names = [n.get("name", "") for n in nodes]
    clips = {c.get("name", "?"): max((acc[s["input"]].get("max", [0])[0] for s in c["samplers"]), default=0) for c in d.get("animations", [])}
    for c in d.get("animations", []):
        t0 = min((acc[s["input"]].get("min", [0])[0] for s in c["samplers"]), default=0)
        if t0 > .001:
            warn.append(f"{c.get('name', '?')} starts at {t0:.3f} s: players that loop from 0 freeze that long every cycle; key from frame 0")
    lo, hi, tris, draws = [math.inf] * 3, [-math.inf] * 3, {}, 0
    kids = {c for n in nodes for c in n.get("children", [])}
    stack = [(i, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]) for i in range(len(nodes)) if i not in kids]
    skinned = False
    while stack:
        i, up = stack.pop()
        n = nodes[i]
        m = mul(up, local(n))
        stack += [(c, m) for c in n.get("children", [])]
        if "mesh" not in n:
            continue
        skinned |= "skin" in n
        count = 0
        for p in meshes[n["mesh"]]["primitives"]:
            q = acc[p["attributes"]["POSITION"]]
            if p.get("mode", 4) == 4:
                count += (acc[p["indices"]]["count"] if "indices" in p else q["count"]) // 3
            draws += 1
            if "NORMAL" not in p["attributes"]:
                warn.append(f"{names[i]}: no normals")
            mat = d["materials"][p["material"]] if "material" in p else None
            if mat is None and not names[i].startswith(("COL_", "UCX_")):
                warn.append(f"{names[i]}: no material")
            elif mat and "Texture" in json.dumps(mat) and "TEXCOORD_0" not in p["attributes"]:
                bad.append(f"{names[i]}: textured material but no UVs")
            if "min" in q and not names[i].startswith(("COL_", "UCX_")):
                for k in range(8):
                    v = [q["max" if k >> j & 1 else "min"][j] for j in range(3)]
                    for j in range(3):
                        w = m[j] * v[0] + m[4 + j] * v[1] + m[8 + j] * v[2] + m[12 + j]
                        lo[j], hi[j] = min(lo[j], w), max(hi[j], w)
        tris[names[i] or f"node {i}"] = count
    images, weight = [], 0
    for k, im in enumerate(d.get("images", [])):
        if "bufferView" in im:
            v = d["bufferViews"][im["bufferView"]]
            data = blob[v.get("byteOffset", 0):][:v["byteLength"]]
        elif im.get("uri", "").startswith("data:"):
            continue
        else:
            f = path.parent / unquote(im.get("uri", ""))
            if not f.is_file():
                bad.append(f"image file is missing: {im.get('uri')}")
                continue
            data = f.read_bytes()
        w, h = pixels(data)
        weight += w * h * 4 * 4 / 3
        images.append(f"{im.get('name', k)} {w}x{h}")
        if a.max_texture and max(w, h) > a.max_texture:
            bad.append(f"{im.get('name', k)}: {w}x{h} is over {a.max_texture}")
        if w and (w & w - 1 or h & h - 1):
            warn.append(f"{im.get('name', k)}: {w}x{h} is not a power of two")
    size = [round(hi[j] - lo[j], 3) if hi[j] > -math.inf else 0 for j in range(3)]
    total = sum(v for k, v in tris.items() if "_LOD" not in k.replace("_LOD0", "") and not k.startswith(("COL_", "UCX_")))
    for want in filter(None, a.need_nodes.split(",")):
        if not any(fnmatch(n, want) for n in names):
            bad.append(f"node missing: {want}")
    for want in filter(None, a.need_clips.split(",")):
        if not any(fnmatch(c, want) for c in clips):
            bad.append(f"clip missing: {want}")
    if a.need_textures and not images:
        bad.append("no textures in the file: procedural shaders do not export, bake them")
    if a.max_tris and total > a.max_tris:
        bad.append(f"{total} triangles, over {a.max_tris}")
    if a.size:
        for j, w in enumerate(float(x) for x in a.size.split(",")):
            if abs(size[j] - w) > a.tolerance * max(w, .01):
                bad.append(f"size on {'XYZ'[j]} is {size[j]} m, expected {w}")
    if len(d.get("materials", [])) > 8:
        warn.append(f"{len(d['materials'])} materials, each is at least one draw call")
    bad += [f"clip has no length: {c}" for c, t in clips.items() if t <= 0]
    return {"file": str(path), "mb": round(path.stat().st_size / 1e6, 2), "size_m": size, "triangles": total, "per_node": tris, "draws": draws, "materials": [m.get("name") for m in d.get("materials", [])],
            "images": images, "texture_mb_uncompressed": round(weight / 1e6, 1), "clips": {k: round(v, 2) for k, v in clips.items()}, "skinned": skinned, "empties": [names[i] for i, n in enumerate(nodes) if "mesh" not in n and "children" not in n],
            "extensions": d.get("extensionsRequired", []), "errors": bad, "warnings": warn}


def main():
    p = argparse.ArgumentParser(description="Checks exported glTF files for what the game needs.")
    p.add_argument("files", nargs="+")
    p.add_argument("--need-nodes", default="")
    p.add_argument("--need-clips", default="")
    p.add_argument("--need-textures", action="store_true")
    p.add_argument("--max-tris", type=int, default=0)
    p.add_argument("--max-texture", type=int, default=0)
    p.add_argument("--size", help="expected meters along X,Y,Z")
    p.add_argument("--tolerance", type=float, default=.05)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    out = []
    for f in a.files:
        try:
            out.append(check(Path(f), a))
        except (OSError, ValueError, KeyError, IndexError, TypeError, struct.error) as e:
            out.append({"file": f, "errors": [f"cannot be read: {type(e).__name__} {e}"], "warnings": []})
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        for r in out:
            print(f"{'FAILED' if r['errors'] else 'ok'}  {r['file']}")
            if "mb" in r:
                print(f"  {r['mb']} MB, {' x '.join(map(str, r['size_m']))} m, {r['triangles']} triangles, {r['draws']} draws, {len(r['materials'])} materials, textures {r['texture_mb_uncompressed']} MB in memory" + (", skinned" if r["skinned"] else ""))
                print("  images: " + (", ".join(r["images"][:12]) or "none") + ("\n  clips: " + ", ".join(f"{k} {v}s" for k, v in r["clips"].items()) if r["clips"] else "") + ("\n  sockets: " + ", ".join(r["empties"][:20]) if r["empties"] else ""))
            for k in ("errors", "warnings"):
                for x in r[k][:20]:
                    print(f"  {k[:-1]}: {x}")
    sys.exit(any(r["errors"] for r in out))


if __name__ == "__main__":
    main()
