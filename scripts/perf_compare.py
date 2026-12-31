"""Compare frame times before and after a change, and say when the difference is only noise.

python perf_compare.py before.json after.json [--budget 16.7] [--spike 33]

Each file is a list of frame times in milliseconds, or an object with such a list under "frames", or a
list of several runs. Two or more runs per side are needed to call a small difference real. Judge by median and p95: with a few
hundred frames per run, p99 and worst are rare frames, so they only prove large changes.
"""
import argparse
import json
import sys
from pathlib import Path
from statistics import mean, median


def runs(path):
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"{path}: cannot be read ({e.__class__.__name__})")
    d = d.get("frames", d.get("runs")) if isinstance(d, dict) else d
    if not d:
        sys.exit(f"{path}: no frame times")
    many = d if isinstance(d[0], (list, dict)) else [d]
    return [sorted(float(x) for x in (r["frames"] if isinstance(r, dict) else r)) for r in many]


def at(s, p):
    return s[min(len(s) - 1, int(len(s) * p))]


def main():
    p = argparse.ArgumentParser(description="Compares frame times before and after a change.")
    p.add_argument("before")
    p.add_argument("after")
    p.add_argument("--budget", type=float, default=16.7, help="ms per frame")
    p.add_argument("--spike", type=float, default=33, help="ms that a player feels as a hitch")
    a = p.parse_args()
    A, B = runs(a.before), runs(a.after)
    rows = {"median": lambda s: at(s, .5), "p95": lambda s: at(s, .95), "p99": lambda s: at(s, .99), "worst": lambda s: s[-1],
            "over budget %": lambda s: 100 * sum(x > a.budget for x in s) / len(s), "spikes per 1000": lambda s: 1000 * sum(x > a.spike for x in s) / len(s)}
    print(f"{'':16}{'before':>9}{'after':>9}{'change':>9}   {len(A)} and {len(B)} runs, {sum(map(len, A))} and {sum(map(len, B))} frames")
    worse = False
    for name, f in rows.items():
        x, y = [f(s) for s in A], [f(s) for s in B]
        d = median(y) - median(x)
        # Tails rest on few frames, so they need a larger step. All runs of one side must also beat all of the other.
        noise = max(max(x) - min(x) + max(y) - min(y), (.03 if name == "median" else .08) * abs(mean(x)))
        real = abs(d) > noise and (min(y) > max(x) or max(y) < min(x)) and len(A) > 1 and len(B) > 1
        note = "" if abs(d) < 1e-9 else ("better" if d < 0 else "WORSE") if real else "within noise" if min(len(A), len(B)) > 1 else "one run only, not proven"
        worse |= real and d > 0 and name in ("median", "p95", "p99")
        print(f"{name:16}{median(x):9.1f}{median(y):9.1f}{d:+9.1f}   {note}")
    if abs(median(at(s, .5) for s in A) - 1000 / 60) < .4 and abs(median(at(s, .5) for s in B) - 1000 / 60) < .4:
        print("Both medians sit at 60 Hz: the display limits them. Compare p95 and spikes, or turn vsync off to see the headroom.")
    sys.exit(worse)


if __name__ == "__main__":
    main()
