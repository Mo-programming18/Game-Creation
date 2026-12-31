"""Turn raw takes (generated, recorded or synthesized) into game-ready sounds. Needs numpy and scipy.

python sfx_master.py split takes.wav --out raw [--gap 0.15]     cut one file into takes at the silences
python sfx_master.py steps run.wav --out raw [--length 0.3]     cut footsteps, heel and toe together
python sfx_master.py build recipe.json --src raw --out audio    layer, equalize, saturate, level
python sfx_master.py spaces --out audio/spaces                  impulse responses for rooms and outdoors

A recipe is a list. Each entry writes <out>_1.wav, <out>_2.wav ...:
{"out": "rifle_fire", "count": 4, "length": 0.5, "peak": -1.0, "drive": 1.4,
 "layers": [{"files": "rifle_shot_*.wav", "gain": 0, "hp": 120, "fade": 0.35},
            {"files": "thump_*.wav", "gain": -4, "lp": 160, "at": 0.002, "pitch": -3}],
 "eq": [["low", 90, 3], ["bell", 3200, -4, 1.2], ["high", 8000, 2]]}

Every layer starts at its own onset, so shots line up to the sample. "strike": true starts at the blow itself
and skips clicks or handling before it; use it for shots and impacts. Layers with several files take
turns; "vary" (default 0.4) changes pitch by that many semitones per variation. "at" is in seconds,
"gain" in dB, "pitch" in semitones, "take" picks fixed files by index, "reverse" and "smear" (seconds)
make risers and far versions. "loop": true cross-fades the ends. "stereo": true keeps two channels.
"""
import argparse
import fnmatch
import json
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

warnings.filterwarnings("ignore", category=wavfile.WavFileWarning)

RATE = 44100


def read(path):
    rate, x = wavfile.read(path)
    x = x.astype(np.float64) / (np.iinfo(x.dtype).max if np.issubdtype(x.dtype, np.integer) else 1)
    x = x[:, None] if x.ndim == 1 else x
    if rate != RATE:
        g = np.gcd(rate, RATE)
        x = signal.resample_poly(x, RATE // g, rate // g, axis=0)
    return x


def write(path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    x = x[:, 0] if x.shape[1] == 1 else x
    dither = np.random.default_rng(0).triangular(-1, 0, 1, x.shape) / 32768
    wavfile.write(path, RATE, (np.clip(x + dither, -1, 1) * 32767).astype(np.int16))


def onset(x, drop=26):
    """First sample within `drop` dB of the peak, minus 1 ms so that the attack keeps its front."""
    a = np.abs(x).max(axis=1)
    k = np.argmax(a > a.max() * 10 ** (-drop / 20))
    return max(0, int(k) - RATE // 1000)


def strike(x):
    """Start of a blow or a shot: where the loudness over 4 ms first comes within 6 dB of its highest.
    Clicks, handling and hiss before it are left out, so the sound lands together with the picture."""
    w = max(1, RATE // 250)
    e = np.sqrt(np.convolve((x ** 2).max(axis=1), np.ones(w) / w)[:len(x)])
    return max(0, int(np.argmax(e > e.max() * .5)) - w - RATE // 1000)


def db(v):
    return 10 ** (v / 20)


def cut(x, kind, freq, order=2):
    return signal.sosfilt(signal.butter(order, min(freq, RATE * .45), kind, fs=RATE, output="sos"), x, axis=0)


def eq(x, kind, f, gain, q=.8):
    """Audio EQ cookbook filters: low and high shelf, bell."""
    A, w = 10 ** (gain / 40), 2 * np.pi * f / RATE
    al, c = np.sin(w) / (2 * q), np.cos(w)
    if kind == "bell":
        b, a = [1 + al * A, -2 * c, 1 - al * A], [1 + al / A, -2 * c, 1 - al / A]
    else:
        s, r = (1 if kind == "low" else -1), 2 * np.sqrt(A) * al
        b = [A * (A + 1 - s * (A - 1) * c + r), s * 2 * A * (A - 1 - s * (A + 1) * c), A * (A + 1 - s * (A - 1) * c - r)]
        a = [A + 1 + s * (A - 1) * c + r, -s * 2 * (A - 1 + s * (A + 1) * c), A + 1 + s * (A - 1) * c - r]
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0)


def pitch(x, semis):
    """Speed and pitch together, like tape: right for size changes of short sounds."""
    if abs(semis) < .01:
        return x
    n = int(len(x) / 2 ** (semis / 12))
    t = np.linspace(0, len(x) - 1, n)
    return np.stack([np.interp(t, np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], 1)


def split(path, out, gap):
    x = read(path)
    env = np.sqrt(signal.fftconvolve((x ** 2).mean(axis=1), np.ones(RATE // 100) / (RATE // 100), "same").clip(0))
    on = env > max(env.max() * db(-42), 1e-5)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    takes = []
    for a, b in zip(edges[::2], edges[1::2]):
        if takes and a - takes[-1][1] < gap * RATE:
            takes[-1][1] = b
        else:
            takes.append([a, b])
    takes = [t for t in takes if t[1] - t[0] > .01 * RATE]
    for i, (a, b) in enumerate(takes, 1):
        write(out / f"{Path(path).stem}_{i}.wav", x[max(0, a - 200):b + int(.03 * RATE)])
    print(f"{Path(path).name}: {len(takes)} takes")


def steps(path, out, length, most=6):
    """Footsteps come as heel and toe pairs that silence cannot separate, so cut at the strong attacks instead."""
    x = read(path)
    e = np.sqrt(signal.fftconvolve((x ** 2).mean(axis=1), np.ones(RATE // 200) / (RATE // 200), "same").clip(0))
    rise = np.maximum(0, e[RATE // 50:] - e[:-(RATE // 50)])
    peaks, _ = signal.find_peaks(rise, height=rise.max() * .16, distance=int(.045 * RATE))
    first, last = [], -RATE
    for k in peaks:
        if k - last > .26 * RATE:
            first.append(k)
            last = k
    first = [k for k in first if k + length * RATE < len(x)]
    first = sorted(sorted(first, key=lambda k: -rise[k])[:most])
    for i, k in enumerate(first, 1):
        y = x[max(0, k - int(.012 * RATE)):k + int(length * RATE)].copy()
        m = int(.06 * RATE)
        y[-m:] *= np.cos(np.linspace(0, np.pi / 2, m))[:, None]
        write(out / f"{Path(path).stem}_{i}.wav", y)
    print(f"{Path(path).name}: {len(first)} steps")


def build(job, src, out):
    files = sorted(p for p in src.rglob("*.wav"))
    channels = 2 if job.get("stereo") else 1
    n = int(job["length"] * RATE)
    made = []
    for v in range(job.get("count", 1)):
        rng = np.random.default_rng([sum(job["out"].encode()), v])
        mix = np.zeros((n, channels))
        for L in job["layers"]:
            pat = L["files"]
            hits = [p for p in files if fnmatch.fnmatch(p.relative_to(src).as_posix(), pat) or fnmatch.fnmatch(p.name, pat)]
            if "take" in L:
                hits = [hits[i] for i in np.atleast_1d(L["take"])]
            if not hits:
                sys.exit(f"{job['out']}: nothing matches {pat}")
            x = read(hits[v % len(hits)])
            if channels == 1:  # first, because parts of a stereo take can cancel out in mono
                x = x.mean(axis=1, keepdims=True)
            x = x[0 if L.get("whole") else strike(x) if L.get("strike") else onset(x, L.get("drop", 26)):]
            x = x / max(1e-9, np.abs(x).max())
            if L.get("reverse"):
                x = x[::-1]
            x = pitch(x, L.get("pitch", 0) + rng.uniform(-1, 1) * L.get("vary", .4))
            if "hp" in L:
                x = cut(x, "highpass", L["hp"])
            if "lp" in L:
                x = cut(x, "lowpass", L["lp"])
            if "smear" in L:
                k = int(L["smear"] * RATE)
                h = rng.standard_normal((k, 1)) * np.exp(-np.linspace(0, 5, k))[:, None]
                x = signal.fftconvolve(np.pad(x, ((0, k), (0, 0))), h / np.sqrt((h ** 2).sum()), axes=0)[: len(x) + k]
            if "keep" in L:
                x = x[: int(L["keep"] * RATE)]
            f = min(len(x), int(L.get("fade", .02) * RATE))
            x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None] ** 2
            x = np.repeat(x, 2, 1) if channels == 2 and x.shape[1] == 1 else x
            a = int(L.get("at", 0) * RATE)
            m = min(len(x), n - a)
            if m > 0:
                mix[a:a + m] += x[:m] * db(L.get("gain", 0) + rng.uniform(-.7, .7))
        for e in job.get("eq", []):
            mix = eq(mix, *e)
        mix = cut(mix, "highpass", job.get("rumble", 28))
        d = job.get("drive", 0)
        if d:
            m = np.abs(mix).max()
            mix = np.tanh(mix / m * d) / np.tanh(d)
        if job.get("loop"):
            f = int(min(1.0, job["length"] / 4) * RATE)
            w = np.sqrt(np.linspace(0, 1, f))[:, None]
            mix[:f] = mix[:f] * w + mix[-f:] * w[::-1]
            mix = mix[:-f]
        else:
            f = min(n, int(job.get("fade", .06) * RATE))
            mix[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None] ** 2
        mix = mix - mix.mean(axis=0) * (1 if job.get("loop") else 0)
        mix *= db(job.get("peak", -1)) / max(1e-9, np.abs(mix).max())
        name = f"{job['out']}_{v + 1}.wav" if job.get("count", 1) > 1 else f"{job['out']}.wav"
        write(out / name, mix)
        made.append(name)
    print(f"{job['out']}: {len(made)}")


# early reflections (ms, gain), start of the diffuse part (ms), decay to -60 dB at low, mid and high (s), diffuse gain
SPACES = {
    "room":   ([(4, .8), (7, .7), (11, .62), (16, .5), (22, .4), (29, .3)], 8, (.45, .36, .22), .55),
    "hall":   ([(14, .5), (23, .5), (37, .42), (52, .36), (71, .3), (95, .22)], 25, (2.3, 1.7, .85), .42),
    "tunnel": ([(9, .7), (19, .6), (31, .55), (48, .5), (66, .42), (90, .36)], 12, (3.4, 2.4, 1.1), .6),
    "street": ([(38, .34), (61, .3), (97, .26), (142, .2), (188, .15), (260, .1)], 60, (1.5, 1.1, .55), .15),
    "field":  ([(6, .22), (310, .05), (540, .035)], 120, (1.6, 1.0, .35), .035),
}


def spaces(out):
    for name, (taps, start, decay, gain) in SPACES.items():
        rng = np.random.default_rng(len(name))
        n = int((max(decay) * 1.05 + start / 1000) * RATE)
        t = np.arange(n) / RATE
        ir = np.zeros((n, 2))
        for lo, hi, rt in ((40, 400, decay[0]), (400, 2800, decay[1]), (2800, 15000, decay[2])):
            z = signal.sosfilt(signal.butter(2, (lo, hi), "bandpass", fs=RATE, output="sos"), rng.standard_normal((n, 2)), axis=0)
            z /= np.sqrt((z ** 2).mean())
            ir += z * np.exp(-6.9 * t / rt)[:, None]
        s = int(start / 1000 * RATE)
        ramp = np.clip(t * RATE / max(1, s), 0, 1)[:, None] ** 2
        ir *= ramp * gain * .06
        for ms, g in taps:
            for c in range(2):
                k = int((ms + rng.uniform(-1.2, 1.2) * (1 + ms / 40)) / 1000 * RATE)
                w = signal.windows.hann(2 * int(4 + ms / 6) + 1)
                ir[k:k + len(w), c] += g * w / np.sqrt((w ** 2).sum()) * rng.choice([1, 1, -1])
        ir = cut(ir, "highpass", 90)
        write(out / f"{name}.wav", ir / np.abs(ir).max() * .9)
        print(f"{name}: {n / RATE:.2f} s")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["split", "steps", "build", "spaces"])
    p.add_argument("files", nargs="*")
    p.add_argument("--src", default=".")
    p.add_argument("--out", required=True)
    p.add_argument("--gap", type=float, default=.15)
    p.add_argument("--length", type=float, default=.3, help="seconds per footstep")
    p.add_argument("--only", help="build only outputs that match this pattern")
    a = p.parse_args()
    if a.command == "split":
        for f in a.files:
            split(f, Path(a.out), a.gap)
    elif a.command == "steps":
        for f in a.files:
            steps(f, Path(a.out), a.length)
    elif a.command == "spaces":
        spaces(Path(a.out))
    else:
        for f in a.files:
            for job in json.loads(Path(f).read_text(encoding="utf-8")):
                if not a.only or fnmatch.fnmatch(job["out"], a.only):
                    build(job, Path(a.src), Path(a.out))
