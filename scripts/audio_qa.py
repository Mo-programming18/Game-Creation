"""Check WAV files for problems a listener would notice. Needs numpy.

python audio_qa.py <files-or-folders> [--json report.json] [--spectrogram outdir]
python audio_qa.py <files-or-folders> --fix outdir [--peak -1.5]    # trim, fade, level

Loops are recognized by "loop", "ambien" or "_bed" in the file name.
It measures; it cannot judge whether a sound is convincing. Exit code 1 on errors.
"""
import argparse
import json
import re
import struct
import sys
import zlib
from collections import defaultdict
from pathlib import Path

try:
    import numpy as np
except ImportError:
    sys.exit("numpy is missing. Use Blender's bundled Python, or install numpy with permission.")

LOOP = re.compile(r"loop|ambien|_bed", re.I)


def load(path):
    b = path.read_bytes()
    if b[:4] != b"RIFF" or b[8:12] != b"WAVE":
        raise ValueError("not a WAV file")
    pos, fmt, data = 12, None, None
    while pos + 8 <= len(b):
        tag, size = b[pos:pos + 4], struct.unpack("<I", b[pos + 4:pos + 8])[0]
        body = b[pos + 8:pos + 8 + size]
        if tag == b"fmt ":
            fmt = struct.unpack("<HHIIHH", body[:16])
            if fmt[0] == 0xFFFE:
                fmt = (struct.unpack("<H", body[24:26])[0],) + fmt[1:]
        elif tag == b"data":
            data = body
        pos += 8 + size + size % 2
    if not fmt or data is None:
        raise ValueError("missing audio data")
    kind, ch, sr, _, align, bits = fmt
    data = data[:len(data) // align * align]
    if kind == 3:
        x = np.frombuffer(data, "<f8" if bits == 64 else "<f4").astype(float)
    elif bits == 16:
        x = np.frombuffer(data, "<i2") / 32768
    elif bits == 24:
        raw = np.frombuffer(data, np.uint8).reshape(-1, 3).astype(np.int32)
        v = raw[:, 0] | raw[:, 1] << 8 | raw[:, 2] << 16
        x = (v - ((v & 0x800000) << 1)) / 8388608
    elif bits == 32:
        x = np.frombuffer(data, "<i4") / 2147483648
    elif bits == 8:
        x = np.frombuffer(data, np.uint8) / 128 - 1
    else:
        raise ValueError(f"unsupported format {kind}/{bits} bit")
    return x.reshape(-1, ch), sr


def save(path, x, sr):
    path.parent.mkdir(parents=True, exist_ok=True)
    d = np.round(np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    ch = x.shape[1]
    path.write_bytes(b"RIFF" + struct.pack("<I", 36 + len(d)) + b"WAVEfmt " +
                     struct.pack("<IHHIIHH", 16, 1, ch, sr, sr * ch * 2, ch * 2, 16) +
                     b"data" + struct.pack("<I", len(d)) + d)


def db(v):
    return float(20 * np.log10(max(float(v), 1e-9)))


def octaves(m, sr):
    """Energy share per octave from 63 Hz to 16 kHz."""
    p = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / sr)
    e = np.array([p[(f >= c / 1.414) & (f < c * 1.414)].sum() for c in 62.5 * 2.0 ** np.arange(9)])
    return e / (e.sum() + 1e-20)


def longest_run(mask):
    edges = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(int), [0]])))
    return int((edges[1::2] - edges[::2]).max()) if len(edges) else 0


def analyze(path):
    x, sr = load(path)
    err, warn = [], []
    info = {"file": str(path), "errors": err, "warnings": warn}
    if not len(x) or np.max(np.abs(x)) < 1e-4:
        err.append("silent or empty")
        return info, None, sr
    m, loop = x.mean(axis=1), bool(LOOP.search(path.name))
    peak = np.max(np.abs(x))
    hop = max(1, sr // 1000)
    env = np.abs(x).max(axis=1)[:len(x) // hop * hop].reshape(-1, hop).max(axis=1)
    onset = int(np.argmax(env > peak * 0.01))
    info.update(seconds=round(len(x) / sr, 3), rate=sr, channels=x.shape[1], loop=loop,
                peak_db=round(db(peak), 1), rms_db=round(db(np.sqrt(np.mean(x ** 2))), 1),
                onset_ms=onset, bands=[round(float(v), 3) for v in octaves(m, sr)])
    run = max(longest_run(np.abs(x[:, c]) >= max(.999, peak * .9999)) for c in range(x.shape[1]))
    if run >= 4 and peak > .98:
        err.append(f"clipped: {run} samples in a row at full scale")
    elif peak > .995:
        warn.append("no headroom, peaks at full scale")
    if db(peak) < -20:
        warn.append(f"quiet, peak {db(peak):.0f} dBFS")
    if abs(m.mean()) > .01:
        warn.append(f"DC offset {m.mean():+.3f}")
    if sr < 44100:
        warn.append(f"sample rate {sr}")
    if loop:
        # Compare the jump over the seam with the largest ordinary jumps nearby.
        d = np.abs(np.diff(x, axis=0)).max(axis=1)
        seam = np.abs(x[0] - x[-1]).max()
        if seam > max(.005, 1.5 * np.percentile(d, 99.9)):
            err.append("loop seam clicks")
        n = min(len(m) // 4, sr // 4)
        a, b = (db(np.sqrt(np.mean(s ** 2))) for s in (m[:n], m[-n:]))
        if abs(a - b) > 6:
            warn.append(f"loop level jumps {abs(a - b):.0f} dB from end to start")
    else:
        if onset > 10:
            warn.append(f"{onset} ms of silence before the sound")
        if np.max(np.abs(x[-max(1, sr // 500):])) > max(.01, peak * .03):
            warn.append("ends abruptly, needs a fade")
        if x.shape[1] == 2:
            side = np.sqrt(np.mean((x[:, 0] - x[:, 1]) ** 2))
            warn.append("stereo with identical sides, make it mono" if side < 1e-4
                        else "stereo one-shot: engines cannot place it well in 3D")
    return info, m, sr


def likeness(a, b):
    """Peak normalized cross-correlation, 1.0 = same waveform."""
    n = len(a) + len(b)
    c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    return float(np.max(np.abs(c)) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


def compare(items):
    """Repeated variations inside a set, and one sound posing as several events."""
    notes, sets = [], defaultdict(list)
    for path, m, sr in items:
        sets[(str(path.parent), re.sub(r"[_-]?\d+$", "", path.stem))].append((path, m[:sr * 3]))
    for (_, base), group in sets.items():
        for i, (p, a) in enumerate(group):
            for q, b in group[i + 1:]:
                s = likeness(a, b)
                if s > .97:
                    notes.append(f"{p.name} and {q.name} are practically the same ({s:.2f})")
        if len(group) == 1 and re.search(r"foot|step|gun|shot|fire|impact|hit", base, re.I) and "dry" not in base:
            notes.append(f"{base}: one variation only, will sound repetitive")
    firsts = [(base, g[0][1]) for (_, base), g in sets.items()]
    for i, (n1, a) in enumerate(firsts):
        for n2, b in firsts[i + 1:]:
            if likeness(a, b) > .97:
                notes.append(f"{n1} and {n2} use the same sound for different events")
    return notes


def spectrogram(path, m, sr):
    """Grayscale PNG, 30 Hz (bottom) to 20 kHz (top) on a log scale."""
    h, w, size = 256, 640, 2048
    pad = np.concatenate([np.zeros(size // 2), m, np.zeros(size)])
    win, cols = np.hanning(size), []
    rows = np.geomspace(30, min(20000, sr / 2 - 1), h) * size / sr
    for i in np.linspace(0, len(m) - 1, w).astype(int):
        s = np.abs(np.fft.rfft(pad[i:i + size] * win))
        cols.append(np.interp(rows, np.arange(len(s)), s))
    g = 20 * np.log10(np.array(cols).T[::-1] + 1e-9)
    g = np.clip((g - g.max() + 80) / 80 * 255, 0, 255).astype(np.uint8)
    raw = b"".join(b"\0" + r.tobytes() for r in g)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) +
                     chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def fix(x, sr, loop, peak_db):
    x = x - x.mean(axis=0)
    if not loop:
        env = np.abs(x).max(axis=1)
        top = env.max()
        start = max(0, int(np.argmax(env > top * .02)) - sr // 1000)
        end = len(env) - int(np.argmax(env[::-1] > top * .001))
        x = x[start:end].copy()
        a, z = min(len(x) // 8, sr // 2000), min(len(x) // 4, sr // 70)
        x[:a] *= np.linspace(0, 1, a)[:, None]
        x[len(x) - z:] *= np.linspace(1, 0, z)[:, None] ** 2
        if x.shape[1] > 1:
            x = x.mean(axis=1, keepdims=True)
    return x / np.max(np.abs(x)) * 10 ** (peak_db / 20)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("paths", nargs="+")
    p.add_argument("--json")
    p.add_argument("--spectrogram", metavar="DIR", help="write a PNG per file to look at")
    p.add_argument("--fix", metavar="DIR", help="write corrected copies; one-shots become mono")
    p.add_argument("--peak", type=float, default=-1.5)
    a = p.parse_args()
    files = []
    for s in map(Path, a.paths):
        files += sorted(s.rglob("*.wav")) if s.is_dir() else [s]
    if not files:
        sys.exit("No WAV files found. Convert OGG or MP3 first; the check needs samples.")
    if a.fix and any(Path(a.fix).resolve() in f.resolve().parents for f in files):
        sys.exit("--fix must write to a different folder")
    infos, items, bad = [], [], False
    for f in files:
        try:
            info, m, sr = analyze(f)
        except (ValueError, OSError, struct.error) as e:
            info, m = {"file": str(f), "errors": [str(e)], "warnings": []}, None
        infos.append(info)
        bad |= bool(info["errors"])
        if m is not None:
            items.append((f, m, sr))
            if a.spectrogram:
                spectrogram(Path(a.spectrogram) / (f.stem + ".png"), m, sr)
            if a.fix:
                save(Path(a.fix) / f.name, fix(load(f)[0], sr, info["loop"], a.peak), sr)
            print(f"{f.name:46} {info['seconds']:6.2f}s peak {info['peak_db']:6.1f} rms {info['rms_db']:6.1f}")
        for w in info["errors"]:
            print(f"{'' if m is not None else f.name} ERROR {w}")
        for w in info["warnings"]:
            print(f"   warning: {w}")
    notes = compare(items)
    for n in notes:
        print("SET: " + n)
    if a.json:
        Path(a.json).write_text(json.dumps({"files": infos, "sets": notes}, indent=1), encoding="utf-8")
    print(f"{len(files)} files, {sum(bool(i['errors']) for i in infos)} with errors, "
          f"{sum(bool(i['warnings']) for i in infos)} with warnings, {len(notes)} set notes")
    sys.exit(bad)


if __name__ == "__main__":
    main()
