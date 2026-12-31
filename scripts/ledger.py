"""Traceable task list for a game project: requirement, task, files, test, evidence.

python ledger.py new  project.json "Project name"
python ledger.py check project.json [--root folder]     exit 1 when the ledger claims more than it proves
python ledger.py next  project.json                     tasks that can start now, grouped so that no two share files
python ledger.py report project.json                    Markdown for the final report

The file holds requirements {id, text, priority} and tasks {id, for, role, title, files, needs, test, status,
evidence}. Priority: critical, high, secondary, optional. Status: planned, doing, implemented, verified,
partial, blocked, dropped. `verified` needs a test and evidence; `partial`, `blocked` and `dropped` need a `why`.
"""
import json
import sys
from pathlib import Path

ORDER = ["critical", "high", "secondary", "optional"]
STATUS = ["planned", "doing", "implemented", "verified", "partial", "blocked", "dropped"]
ROLES = {"director", "designer", "architect", "gameplay", "artist", "blender", "animation", "audio", "environment", "ai", "qa", "performance"}


def problems(d, root):
    bad, reqs, tasks = [], {r["id"]: r for r in d["requirements"]}, {t["id"]: t for t in d["tasks"]}
    if len(reqs) != len(d["requirements"]) or len(tasks) != len(d["tasks"]):
        bad.append("an id is used twice")
    bad += [f"{r['id']}: priority must be one of {', '.join(ORDER)}" for r in reqs.values() if r.get("priority") not in ORDER]
    bad += [f"{r}: no task covers it" for r in reqs if not any(r in t.get("for", []) for t in tasks.values())]
    for i, t in tasks.items():
        s = t.get("status")
        if s not in STATUS:
            bad.append(f"{i}: unknown status {s}")
        if t.get("role") not in ROLES:
            bad.append(f"{i}: unknown role {t.get('role')}")
        bad += [f"{i}: unknown requirement {r}" for r in t.get("for", []) if r not in reqs]
        bad += [f"{i}: unknown dependency {n}" for n in t.get("needs", []) if n not in tasks]
        if s == "verified" and not (t.get("test") and t.get("evidence")):
            bad.append(f"{i}: says verified without a test and evidence")
        if s in ("partial", "blocked", "dropped") and not t.get("why"):
            bad.append(f"{i}: {s} without a reason")
        if s in ("implemented", "verified"):
            bad += [f"{i}: file does not exist: {f}" for f in t.get("files", []) if not list(root.glob(f))]
            bad += [f"{i}: {s}, but it needs {n}, which is {tasks[n]['status']}" for n in t.get("needs", []) if n in tasks and tasks[n]["status"] in ("planned", "doing", "blocked")]
    seen, path = set(), []

    def walk(i):
        if i in path:
            bad.append("tasks wait for each other: " + " > ".join(path[path.index(i):] + [i]))
        elif i in tasks and i not in seen:
            path.append(i)
            for n in tasks[i].get("needs", []):
                walk(n)
            path.pop()
            seen.add(i)
    for i in tasks:
        walk(i)
    return bad


def ready(d):
    """Startable tasks by priority, split into waves in which no two touch the same file."""
    done = {t["id"] for t in d["tasks"] if t["status"] in ("implemented", "verified", "partial", "dropped")}
    rank = {r["id"]: ORDER.index(r["priority"]) for r in d["requirements"]}
    todo = sorted((t for t in d["tasks"] if t["status"] == "planned" and set(t.get("needs", [])) <= done), key=lambda t: min((rank[r] for r in t["for"]), default=9))
    waves = []
    for t in todo:
        for w in waves:
            if not any(set(t.get("files", [])) & set(o.get("files", [])) for o in w):
                w.append(t)
                break
        else:
            waves.append([t])
    return waves


def report(d):
    out = [f"# {d['name']}: requirements and proof", ""]
    n = {s: sum(t["status"] == s for t in d["tasks"]) for s in STATUS}
    out += [", ".join(f"{v} {k}" for k, v in n.items() if v), "", "| Requirement | Priority | Task | Role | Status | Test and evidence |", "|---|---|---|---|---|---|"]
    for r in sorted(d["requirements"], key=lambda r: ORDER.index(r["priority"])):
        for t in (t for t in d["tasks"] if r["id"] in t["for"]):
            proof = " ".join(filter(None, [t.get("test"), "→ " + t["evidence"] if t.get("evidence") else "", "Why: " + t["why"] if t.get("why") else ""]))
            out.append("| " + " | ".join(str(x).replace("|", "/") for x in (f"{r['id']} {r['text']}", r["priority"], f"{t['id']} {t['title']}", t["role"], t["status"], proof)) + " |")
    return "\n".join(out)


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("new", "check", "next", "report"):
        sys.exit(__doc__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cmd, path = sys.argv[1], Path(sys.argv[2])
    if cmd == "new":
        if path.exists():
            sys.exit(f"{path} exists already")
        path.write_text(json.dumps({"name": sys.argv[3] if len(sys.argv) > 3 else path.stem, "requirements": [], "tasks": []}, indent=1), encoding="utf-8")
        return
    d = json.loads(path.read_text(encoding="utf-8"))
    root = Path(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else path.resolve().parent
    if cmd == "check":
        bad = problems(d, root)
        print("\n".join(bad) or f"OK: {len(d['requirements'])} requirements, {len(d['tasks'])} tasks")
        sys.exit(bool(bad))
    if cmd == "report":
        print(report(d))
        return
    for i, w in enumerate(ready(d), 1):
        print(f"Wave {i}, can run side by side:")
        for t in w:
            print(f"  {t['id']} [{t['role']}] {t['title']}  files: {', '.join(t.get('files', [])) or '-'}")


if __name__ == "__main__":
    main()
