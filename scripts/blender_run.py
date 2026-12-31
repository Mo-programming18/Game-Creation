"""Run one or more Blender scripts headless, with real failure reporting.

python blender_run.py build_a.py [build_b.py ...] [--jobs 2] [--timeout 900] [--logs folder] [-- script arguments]

Finds Blender even when it is not on PATH. Each script gets a clean factory start; arguments after `--`
go to every script. Blender normally exits with 0 after a Python error: this does not.
"""
import argparse
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from capabilities import find_blender


def main():
    argv, rest = sys.argv[1:], []
    if "--" in argv:
        i = argv.index("--")
        argv, rest = argv[:i], argv[i + 1:]
    p = argparse.ArgumentParser(description="Runs Blender scripts headless and reports failures.")
    p.add_argument("scripts", nargs="+")
    p.add_argument("--blender", help="path, when it cannot be found")
    p.add_argument("--open", help=".blend file to open first")
    p.add_argument("--search", action="append", default=[], help="folder that may hold a portable Blender")
    p.add_argument("--jobs", type=int, default=2, help="at once; more than 2 GPU bakes can exhaust video memory")
    p.add_argument("--timeout", type=int, default=900, help="seconds per script")
    p.add_argument("--logs", help="keep full logs here")
    a = p.parse_args(argv)
    exe = a.blender or find_blender(a.search)
    if not exe:
        sys.exit("Blender not found. Pass --blender or --search, or see references/blender-automation.md")

    def one(script):
        t = time.time()
        cmd = [exe, "-b", *([a.open] if a.open else []), "--factory-startup", "--python-exit-code", "1", "--python", str(Path(script).resolve()), "--", *rest]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=a.timeout)
            out, code = r.stdout + r.stderr, r.returncode
        except subprocess.TimeoutExpired as e:
            out, code = str(e.stdout or "") + f"\nstopped after {a.timeout} s", 124
        if a.logs:
            Path(a.logs).mkdir(parents=True, exist_ok=True)
            Path(a.logs, Path(script).stem + ".log").write_text(out, encoding="utf-8")
        return script, code, time.time() - t, out

    failed = 0
    with ThreadPoolExecutor(max(1, a.jobs)) as pool:
        for script, code, sec, out in pool.map(one, a.scripts):
            failed += code != 0
            print(f"{'ok    ' if code == 0 else 'FAILED'} {Path(script).name}  {sec:.0f} s" + (f"  exit {code}" if code else ""))
            keep = [x for x in out.splitlines() if x.strip() and not re.match(r"(Blender \d|Fra:|Saved:|Info: |\d\d:\d\d[.:]\d+ )", x)]
            print("\n".join("    " + x for x in (keep[-25:] if code else keep[-8:])))
    sys.exit(failed > 0)


if __name__ == "__main__":
    main()
