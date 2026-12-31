"""What can this machine really run? Read-only probe for game work.

python capabilities.py [project-root] [--search folder] [--json]

It finds programs that are installed but not on PATH, runs each once to prove that it starts, and
names the route to take when one is missing. Tools connected to the AI session (MCP) cannot be seen
from a script: this prints the servers named in config files, and the session's own tool list decides.
"""
import argparse
import glob
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WIN, MAC = os.name == "nt", sys.platform == "darwin"
PF = [os.environ.get(k, "") for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")] if WIN else []


def places(*patterns):
    """Existing files for glob patterns; {pf} stands for each Windows program folder."""
    out = []
    for p in patterns:
        for q in ([p.replace("{pf}", f) for f in PF if f] if "{pf}" in p else [p]):
            out += glob.glob(os.path.expanduser(q), recursive="**" in q)
    return sorted((x for x in out if os.path.isfile(x)), key=lambda x: [int(n) for n in re.findall(r"\d+", x)], reverse=True)


def find_blender(search=()):
    """Newest Blender: BLENDER variable, PATH, usual folders, then portable copies under `search`."""
    exe = "blender.exe" if WIN else "blender"
    first = [p for p in (os.environ.get("BLENDER"), shutil.which("blender")) if p and os.path.isfile(p)]
    first += places("{pf}/Blender Foundation/Blender */blender.exe", "{pf}/Steam/steamapps/common/Blender/blender.exe") if WIN else \
        places("/Applications/Blender*.app/Contents/MacOS/Blender") if MAC else \
        places("/usr/bin/blender", "/snap/bin/blender", "/opt/blender*/blender", "~/blender*/blender", "~/.steam/steam/steamapps/common/Blender/blender")
    for folder in search:
        for d, dirs, names in os.walk(folder):
            depth = len(Path(d).relative_to(folder).parts)
            dirs[:] = [] if depth >= 5 else [x for x in dirs if x not in (".git", "node_modules", "backups")]
            if exe in names:
                first.append(os.path.join(d, exe))
    return first[0] if first else None


def run(cmd, timeout=25):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="replace")
        return (r.stdout or r.stderr).strip() if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def program(names, extra=(), args=("--version",), start=True):
    """Path and first output line. `start=False` for programs that would open a window."""
    path = next((p for p in map(shutil.which, names) if p), None) or next(iter(places(*extra)), None)
    if not path:
        return None
    if not start:
        return {"path": path, "version": "found, not started"}
    out = run([path, *args])
    return {"path": path, "version": out.splitlines()[0][:80] if out else "found, but it did not run"}


def servers(root):
    """Names of MCP servers in config files from the project upwards. Never prints their settings."""
    found = {}
    for d in [root, *root.parents][:6]:
        f = d / ".mcp.json"
        try:
            for name in json.loads(f.read_text(encoding="utf-8")).get("mcpServers", {}):
                found.setdefault(name, str(f))
        except (OSError, ValueError, AttributeError):
            pass
    return found


def probe(root, search=()):
    def blender():
        b = find_blender(search)
        out = b and run([b, "--version"], 60)
        return b and {"path": b, "version": out.splitlines()[0] if out else "found, but it did not run"}
    browsers = ("{pf}/Google/Chrome/Application/chrome.exe", "{pf}/Microsoft/Edge/Application/msedge.exe", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    jobs = {
        "blender": blender,
        "unreal": lambda: program([], ("{pf}/Epic Games/UE_*/Engine/Binaries/Win64/UnrealEditor-Cmd.exe", "/Users/Shared/Epic Games/UE_*/Engine/Binaries/Mac/UnrealEditor-Cmd"), start=False),
        "unity": lambda: program([], ("{pf}/Unity/Hub/Editor/*/Editor/Unity.exe", "/Applications/Unity/Hub/Editor/*/Unity.app/Contents/MacOS/Unity", "~/Unity/Hub/Editor/*/Editor/Unity"), start=False),
        "godot": lambda: program(["godot", "godot4"], ("/Applications/Godot*.app/Contents/MacOS/Godot",)),
        "node": lambda: program(["node"]), "ffmpeg": lambda: program(["ffmpeg"], args=("-version",)),
        "git": lambda: program(["git"]), "gh": lambda: program(["gh"]),
        "browser": lambda: program(["google-chrome", "chromium", "chromium-browser"], browsers, start=False),
        "gpu": lambda: (lambda o: o and {"path": "nvidia-smi", "version": o.splitlines()[0]})(run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])),
    }
    with ThreadPoolExecutor(len(jobs)) as pool:
        got = dict(zip(jobs, pool.map(lambda f: f(), jobs.values())))
    return {"system": platform.platform(), "python": platform.python_version(), "cores": os.cpu_count(),
            "modules": {m: importlib.util.find_spec(m) is not None for m in ("numpy", "scipy", "PIL")}, "programs": got, "mcp_configured": servers(root)}


ROUTES = {
    "blender": "connected Blender tools, a hosted Blender, or hand over the script (references/blender-automation.md)",
    "browser": "ask the user to play a short test script", "node": "no web build or headless play test here",
    "ffmpeg": "WAV works without it; convert in the engine", "gh": "plain git over HTTPS or SSH; open pull requests in the browser",
    "gpu": "render on the CPU with fewer samples; frame times here say little about the target",
}


def main():
    p = argparse.ArgumentParser(description="Finds and starts the tools that game work needs.")
    p.add_argument("root", nargs="?", default=".")
    p.add_argument("--search", action="append", default=[], help="folder that may hold a portable Blender")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    r = probe(Path(a.root).resolve(), a.search)
    if a.json:
        print(json.dumps(r, indent=2))
        return
    print(f"{r['system']}, Python {r['python']}, {r['cores']} cores, modules: " + ", ".join(k if v else f"{k} MISSING" for k, v in r["modules"].items()))
    for name, x in r["programs"].items():
        print(f"  {name:8} {x['version'] + '  ' + x['path'] if x else 'not found' + ('. Instead: ' + ROUTES[name] if name in ROUTES else '')}")
    print("MCP servers in config files (not proof of a connection): " + (", ".join(f"{k} ({v})" for k, v in r["mcp_configured"].items()) or "none"))
    print("Now compare with the tools this session offers, and call one harmless command on each before planning with it.")


if __name__ == "__main__":
    main()
