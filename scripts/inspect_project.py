"""Read-only summary of a game project: engine, version, assets, likely systems.

python inspect_project.py <project-root> [--json] [--all] [--skip name]

Backups, release output and bundled programs are left out, so that the report describes the live project.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SKIP = {".git", "node_modules", "Library", "Temp", "Logs", "obj", "Binaries", "Intermediate",
        "DerivedDataCache", "Saved", ".godot", ".import", "dist", "build", "target",
        ".next", ".venv", "venv", "__pycache__"}
COPIES = re.compile(r"^(backups?|old|archive[sd]?|release|releases|out|site-packages|play-out)$|\b(backup|before|copy)\b", re.I)


LIBRARY = re.compile(r"^(three|babylon|phaser|pixi|howler|cannon|ammo|rapier|jquery|react)[\w.-]*\.(module|core|min|esm|umd|prod)[\w.]*\.js$|\.min\.js$|^((GLTF|DRACO|KTX2|FBX|OBJ|RGBE)Loader|BufferGeometryUtils|SkeletonUtils)\.js$", re.I)  # copied into the project, not written for it


def foreign(d, names):
    """A folder that holds somebody's program rather than this project: a bundled Blender, Python or engine."""
    n = {x.lower() for x in names}
    return bool(n & {"blender.exe", "blender", "python.exe", "pyvenv.cfg", "unrealeditor.exe", "unity.exe"}) or "blender-launcher.exe" in n


KINDS = {
    "3d models": {".glb", ".gltf", ".fbx", ".obj", ".blend", ".dae", ".usd", ".usdz"},
    "textures": {".png", ".jpg", ".jpeg", ".tga", ".webp", ".ktx2", ".psd", ".exr", ".hdr", ".dds"},
    "audio": {".wav", ".ogg", ".mp3", ".flac", ".m4a"},
    "shaders": {".shader", ".hlsl", ".glsl", ".gdshader", ".usf", ".ush", ".vert", ".frag",
                ".wgsl", ".shadergraph"},
    "scenes": {".unity", ".tscn", ".umap", ".prefab"},
    "unreal assets": {".uasset"},
}
CODE = {".cs", ".cpp", ".h", ".hpp", ".c", ".gd", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".rs",
        ".py", ".lua", ".java", ".kt"}
SYSTEMS = {
    "controller": r"CharacterController|CharacterBody[23]D|CharacterMovement|KinematicCharacter|move_and_slide|PlayerController",
    "camera": r"Cinemachine|SpringArm|PerspectiveCamera|OrbitControls|CameraShake|Camera3D|CameraComponent",
    "animation": r"AnimationMixer|AnimationTree|AnimInstance|\bAnimator\b|useAnimations|AnimationPlayer",
    "ik": r"TwoBoneIK|SkeletonIK3D|ControlRig|\bIK\b|FABRIK",
    "physics": r"Rigidbody|RigidBody|rapier|cannon-es|ammo\.js|Chaos|\bJolt\b|PhysicsServer",
    "particles": r"ParticleSystem|GPUParticles|Niagara|VisualEffect|THREE\.Points",
    "instancing": r"InstancedMesh|MultiMesh|RenderMeshInstanced|HierarchicalInstanced|BatchedMesh",
    "audio": r"AudioSource|AudioStreamPlayer|PositionalAudio|new Audio\(|AudioContext|MetaSound|howler|PlaySound",
    "input": r"InputAction|EnhancedInput|Input\.Get|Input\.is_action|addEventListener\(\s*['\"]key|Gamepad",
    "post": r"EffectComposer|PostProcess|WorldEnvironment|VolumeProfile|toneMapping",
    "weapons": r"\breload\w*\(|muzzle|fireRate|\brpm\b|\brecoil\b|\bshoot\w*\(",
    "ai": r"NavMesh|NavigationAgent|BehaviorTree|AIController|['\"](patrol|investigate|chase)['\"]",
}

NAMES = {  # small projects reveal a system by file name rather than by engine classes
    "controller": r"player|controller|movement", "ai": r"enem|npc|monster|\bai\b|bot$", "audio": r"audio|sound|sfx",
    "camera": r"camera", "weapons": r"weapon|gun|shoot|projectile|bullet"}


def read(path, limit=400_000):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def detect(root, files):
    """Return a list, since repositories sometimes hold more than one project."""
    found = []
    for f in files:
        rel = f.relative_to(root).as_posix()
        if f.suffix == ".uproject":
            try:
                d = json.loads(read(f))
            except ValueError:
                d = {}
            found.append({"engine": "Unreal", "project": rel, "version": d.get("EngineAssociation") or "unknown",
                          "details": [p["Name"] for p in d.get("Plugins", []) if p.get("Enabled")],
                          "reference": "references/engines/unreal.md"})
        elif rel.endswith("ProjectSettings/ProjectVersion.txt"):
            v = re.search(r"m_EditorVersion:\s*(\S+)", read(f))
            text = read(f.parent.parent / "Packages" / "manifest.json")
            try:
                deps = json.loads(text).get("dependencies", {}) if text else {}
            except ValueError:
                deps = {}
            pipe = ("HDRP" if "com.unity.render-pipelines.high-definition" in deps else
                    "URP" if "com.unity.render-pipelines.universal" in deps else "Built-in")
            use = [f"{k.removeprefix('com.unity.')} {v}" for k, v in deps.items()
                   if any(w in k for w in ("render-pipelines", "cinemachine", "inputsystem", "animation.rigging",
                                           "visualeffectgraph", "gltf", "addressables", "probuilder"))]
            found.append({"engine": "Unity", "project": rel.removesuffix("ProjectSettings/ProjectVersion.txt") or ".",
                          "version": v[1] if v else "unknown", "pipeline": f"{pipe} (from packages; confirm in Graphics settings)",
                          "details": use, "reference": "references/engines/unity.md"})
        elif f.name == "project.godot":
            t = read(f)
            feats = re.search(r"config/features=PackedStringArray\((.*?)\)", t)
            feats = re.findall(r'"([^"]+)"', feats[1]) if feats else []
            method = re.search(r'renderer/rendering_method="([^"]+)"', t)
            ver = next((x for x in feats if re.match(r"\d+\.\d+", x)), None)
            if not ver:
                ver = "3.x" if "config_version=4" in t else "4.x"
            found.append({"engine": "Godot", "project": rel, "version": ver,
                          "pipeline": method[1] if method else "forward_plus (default)",
                          "details": feats, "reference": "references/engines/godot.md"})
        elif f.name == "package.json":
            try:
                d = json.loads(read(f))
                deps = {**d.get("dependencies", {}), **d.get("devDependencies", {})}
            except (ValueError, TypeError, AttributeError):
                continue
            names = ("three", "@react-three/fiber", "@babylonjs/core", "babylonjs", "playcanvas", "phaser", "pixi.js")
            hit = [n for n in names if n in deps]
            if not hit:
                continue
            main = "@react-three/fiber" if "@react-three/fiber" in deps else hit[0]
            label = {"three": "Three.js", "@react-three/fiber": "React Three Fiber"}.get(main, main)
            key = ("three", "babylon", "playcanvas", "phaser", "pixi", "rapier", "cannon", "postprocessing",
                   "drei", "howler", "zustand", "vite", "react")
            found.append({"engine": label, "project": rel, "version": deps.get("three") or deps[main],
                          "details": [f"{k} {v}" for k, v in deps.items() if any(w in k for w in key)],
                          "scripts": d.get("scripts", {}),
                          "reference": "references/engines/" + ("threejs.md" if "three" in main else "custom.md")})
        elif f.name == "Cargo.toml" and re.search(r"^bevy\b", read(f), re.M):
            found.append({"engine": "Bevy", "project": rel, "version": "see Cargo.toml",
                          "details": [], "reference": "references/engines/custom.md"})
    if not found:
        for f in files:
            if f.suffix == ".html" and re.search(r"three(\.module|\.min)?\.js|[\"']three[\"']|/three@", read(f)):
                found.append({"engine": "Three.js (no package.json)", "project": f.relative_to(root).as_posix(),
                              "version": "see import URL", "details": [],
                              "reference": "references/engines/threejs.md"})
    return found


def main():
    p = argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("--json", action="store_true")
    p.add_argument("--all", action="store_true", help="include backups, releases and bundled programs")
    p.add_argument("--skip", action="append", default=[], help="another folder name to leave out")
    a = p.parse_args()
    root = Path(a.root).resolve()
    if not root.is_dir():
        sys.exit(f"Not a folder: {root}")

    files, left_out = [], []
    for d, dirs, names in os.walk(root):
        if not a.all and Path(d) != root and foreign(d, names):
            left_out.append(Path(d).relative_to(root).as_posix())
            dirs[:] = []
            continue
        drop = [x for x in dirs if x in a.skip or (not a.all and COPIES.search(x))]
        left_out += [Path(d, x).relative_to(root).as_posix() for x in drop]
        dirs[:] = [x for x in dirs if x not in SKIP and x not in drop]
        files += [Path(d, n) for n in names]
    assets, sizes, langs, systems = Counter(), Counter(), Counter(), defaultdict(list)
    big, libraries = [], 0
    for f in files:
        ext = f.suffix.lower()
        try:
            size = f.stat().st_size
        except OSError:
            continue
        for kind, exts in KINDS.items():
            if ext in exts:
                assets[kind] += 1
                sizes[kind] += size
                if size > 20_000_000:
                    big.append((size, f.relative_to(root).as_posix()))
        if ext in CODE:
            langs[ext] += 1
            if LIBRARY.search(f.name) or {"vendor", "third_party", "jsm"} & {x.lower() for x in f.relative_to(root).parts[:-1]} and ext in {".js", ".mjs"}:
                libraries += 1
                continue
            text = read(f)
            for name, pat in SYSTEMS.items():
                if re.search(pat, text) or (name in NAMES and re.search(NAMES[name], f.stem, re.I)):
                    systems[name].append(f.relative_to(root).as_posix())
    out = {
        "root": str(root), "file_count": len(files), "engines": detect(root, files),
        "code_files": dict(langs.most_common()), "library_files": libraries,
        "assets": {k: {"count": n, "mb": round(sizes[k] / 1e6, 1)} for k, n in assets.items()},
        "likely_systems": {k: systems.get(k, [])[:8] for k in SYSTEMS},
        "files_over_20mb": [f"{n} ({s / 1e6:.0f} MB)" for s, n in sorted(big, reverse=True)[:10]],
        "has_git": (root / ".git").exists(), "left_out": left_out,
    }
    if a.json:
        print(json.dumps(out, indent=2))
        return
    print(f"Project: {out['root']}  ({out['file_count']} files, git: {'yes' if out['has_git'] else 'no'})")
    if not out["engines"]:
        print("Engine: none recognized. New or custom project: see references/engines/custom.md")
    for e in out["engines"]:
        print(f"Engine: {e['engine']}  version: {e['version']}  at: {e['project']}")
        if e.get("pipeline"):
            print(f"  pipeline: {e['pipeline']}")
        if e["details"]:
            print("  uses: " + ", ".join(e["details"][:20]))
        if e.get("scripts"):
            print("  scripts: " + ", ".join(e["scripts"]))
        print(f"  load: {e['reference']}")
    print("Code: " + (", ".join(f"{k} x{v}" for k, v in out["code_files"].items()) or "none") + (f" ({libraries} are copied libraries, not searched)" if libraries else ""))
    print("Assets: " + (", ".join(f"{k} {v['count']} ({v['mb']} MB)" for k, v in out["assets"].items()) or "none"))
    print("Likely systems (keyword matches; open the files to confirm):")
    for k, v in out["likely_systems"].items():
        print(f"  {k:11} " + (", ".join(v) if v else "no match"))
    for b in out["files_over_20mb"]:
        print(f"Large file: {b}")
    if left_out:
        print("Left out as copies or bundled programs (--all includes them): " + ", ".join(left_out[:12]))
    if len(out["engines"]) > 1:
        print("More than one project was found. Decide which one is live before reading further.")


main()
