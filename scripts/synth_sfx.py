"""Make layered game sound effects offline. Needs numpy only (Blender's Python has it).

python synth_sfx.py --list
python synth_sfx.py gunshot --preset rifle --variations 5 --out audio/weapons
python synth_sfx.py gunshot --preset rifle --distance 250 --space outdoor --out audio/weapons
python synth_sfx.py footstep --preset gravel --variations 6 --intensity 0.7 --out audio/steps
python synth_sfx.py creature --preset roar --size 4 --variations 4 --out audio/beast
python synth_sfx.py footstep --preset dirt --size 4 --variations 6 --out audio/beast      # a giant's step
python synth_sfx.py --batch sounds.json --out audio      # list of {"sound","preset",...}

48 kHz 16-bit WAV. One-shots are mono; loops are seamless stereo beds.
Design: independent layers (transient, body, resonance, mechanism, tail), each varied
per file, then optional distance and room. Adjust the presets to give a sound identity.
"""
import argparse
import json
import sys
import wave
import zlib
from pathlib import Path

try:
    import numpy as np
except ImportError:
    sys.exit("numpy is missing. Use Blender's bundled Python, or install numpy with permission.")

SR = 48000
SIZE = 1.0      # body size against a human; creature and footstep use it


# ---------- building blocks ----------
def t_axis(sec):
    return np.arange(max(1, int(sec * SR))) / SR


def noise(r, sec):
    return r.standard_normal(max(1, int(sec * SR)))


def decay(sec, tau, attack=0.0005):
    t = t_axis(sec)
    return np.minimum(1, t / max(attack, 1e-5)) * np.exp(-t / tau)


def biquad(x, kind, f, q=0.707, wrap=False):
    """Causal second-order filter applied through its exact frequency response."""
    f = min(max(f, 10), SR * 0.47)
    w = 2 * np.pi * f / SR
    al, c = np.sin(w) / (2 * q), np.cos(w)
    b = {"lp": ((1 - c) / 2, 1 - c, (1 - c) / 2), "hp": ((1 + c) / 2, -(1 + c), (1 + c) / 2),
         "bp": (al, 0, -al)}[kind]
    n = len(x) if wrap else len(x) + int(min(2.0, 12 * q / f + 0.02) * SR)
    z = np.exp(-2j * np.pi * np.arange(n // 2 + 1) / n)
    h = (b[0] + b[1] * z + b[2] * z * z) / ((1 + al) - 2 * c * z + (1 - al) * z * z)
    return np.fft.irfft(np.fft.rfft(x, n) * h, n)[:len(x)]


def band(x, lo, hi, wrap=False):
    return biquad(biquad(x, "hp", lo, wrap=wrap), "lp", hi, wrap=wrap)


def mix(*layers):
    """Each layer is (signal, gain, start seconds)."""
    n = max(int(s * SR) + len(x) for x, _, s in layers)
    out = np.zeros(n)
    for x, g, s in layers:
        i = int(s * SR)
        out[i:i + len(x)] += g * x
    return out


def unit(x):
    return x / (np.max(np.abs(x)) + 1e-12)


def modal(r, sec, freqs, taus, amps, jitter=0.02):
    """Struck object: a sum of decaying resonances."""
    t, out = t_axis(sec), 0
    for f, tau, a in zip(freqs, taus, amps):
        f *= 1 + r.uniform(-jitter, jitter)
        out = out + a * r.uniform(0.7, 1.2) * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-t / tau)
    return out * np.minimum(1, t / 0.0004)


def sweep(sec, f0, f1, tau_f, tau_a):
    t = t_axis(sec)
    f = f1 + (f0 - f1) * np.exp(-t / tau_f)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / tau_a) * np.minimum(1, t / 0.001)


def moving_band(x, centers, q):
    """Band-pass whose center follows an array, by overlap-add."""
    size, hop = 1024, 256
    win = np.hanning(size + 1)[:-1]
    pad = np.concatenate([np.zeros(size), x, np.zeros(size)])
    out, fr = np.zeros(len(pad)), np.fft.rfftfreq(size, 1 / SR) + 1e-6
    for i in range(0, len(pad) - size, hop):
        c = centers[min(max(i + size // 2 - size, 0), len(centers) - 1)]
        g = 1 / np.sqrt(1 + (q * (fr / c - c / fr)) ** 2)
        out[i:i + size] += np.fft.irfft(np.fft.rfft(pad[i:i + size] * win) * g, size) * win / 1.5
    return out[size:size + len(x)]


def grains(r, sec, count, make, spread=None, wrap=False):
    n = int(sec * SR)
    out = np.zeros(n)
    for _ in range(int(count)):
        g = make()
        at = int((spread() if spread else r.uniform(0, sec)) * SR)
        if wrap:
            np.add.at(out, (at + np.arange(len(g))) % n, g)
        elif 0 <= at < n:
            g = g[:n - at]
            out[at:at + len(g)] += g
    return out


# ---------- space ----------
SPACES = {  # decay low band, decay high band, pre-delay, wet, first reflections (s)
    "small_room": (0.35, 0.18, 0.003, 0.50, (0.004, 0.007, 0.011, 0.016, 0.022)),
    "corridor": (0.9, 0.45, 0.006, 0.55, (0.008, 0.017, 0.025, 0.034, 0.05)),
    "hall": (2.2, 1.0, 0.020, 0.45, (0.022, 0.035, 0.051, 0.07)),
    "outdoor": (1.1, 0.25, 0.060, 0.22, (0.09, 0.17, 0.31)),
    "street": (1.4, 0.5, 0.030, 0.35, (0.035, 0.06, 0.11, 0.19)),
    "forest": (0.9, 0.2, 0.040, 0.20, (0.05, 0.08, 0.13, 0.2)),
}


def add_space(x, r, name):
    lo, hi, pre, wet, taps = SPACES[name]
    n = int((lo * 1.1 + pre) * SR)
    t = np.arange(n) / SR
    ir = band(r.standard_normal(n), 80, 900) * 10 ** (-3 * t / lo)
    ir += band(r.standard_normal(n), 900, 9000) * 10 ** (-3 * t / hi)
    ir[:int(pre * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    for k, d in enumerate(taps):
        ir[int(d * SR)] += 0.5 * 0.75 ** k * r.choice([-1, 1])
    m = len(x) + n
    f = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)
    f *= np.sqrt(np.sum(x ** 2) / (np.sum(f ** 2) + 1e-12))
    return np.concatenate([x, np.zeros(n)]) + wet * 1.6 * f


def at_distance(x, r, meters):
    """Air absorption and loss of the sharp onset. Level is left to the engine."""
    if meters <= 5:
        return x
    x = biquad(x, "lp", max(350, 16000 / (1 + meters / 45)))
    if meters > 60:  # scattering smears the arrival
        s = min(0.05, meters / 12000)
        ir = np.abs(noise(r, s)) * np.exp(-t_axis(s) / (s / 3))
        m = len(x) + len(ir)
        x = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)
    return x


# ---------- one-shots ----------
DRY = False                                          # set by --dry
GUNS = {  # crack Hz, body lo-hi, body decay, thump Hz, thump decay, tail decay, tail gain, mech gain, drive
    "pistol": (4200, 350, 5200, .030, 150, .045, .16, .20, .30, 3.0),
    "smg": (4800, 450, 6000, .022, 165, .035, .11, .16, .38, 2.8),
    "rifle": (3600, 260, 6500, .040, 115, .070, .26, .30, .24, 4.0),
    "sniper": (2900, 160, 5500, .065, 78, .130, .60, .42, .18, 5.0),
    "shotgun": (2300, 130, 3800, .075, 68, .140, .38, .40, .22, 5.0),
    "suppressed": (1500, 300, 2200, .028, 135, .030, .07, .06, .80, 1.3),
}


def gunshot(r, preset, k):
    crack, lo, hi, bd, th, td, tl, tg, mech, drive = GUNS[preset]
    v = lambda a=.06: r.uniform(1 - a, 1 + a)
    snap = biquad(noise(r, .012), "hp", crack * v()) * decay(.012, .0016, .00008)
    body = band(noise(r, bd * 9), lo * v(), hi * v()) * decay(bd * 9, bd * v(.12), .0003)
    ring = modal(r, .12, [crack * .23, crack * .37, crack * .61], [.02, .013, .008], [.5, .35, .25], .05)
    # Mostly low noise: a bare sine sweep here is what makes synthetic guns sound like drums.
    thump = unit(band(noise(r, td * 7), th * .5, th * 2.6) * decay(td * 7, td * v(.1), .001))
    thump = thump + .35 * sweep(td * 7, th * 1.5 * v(), th * .6, .03, td * .8)
    mid = band(noise(r, bd * 7), 250, 1400 * v(.15)) * decay(bd * 7, bd * 1.2, .0006)
    tail = band(noise(r, tl * 6), 90, 1500 * v(.2)) * decay(tl * 6, tl * v(.15), .012)
    blast = np.tanh(drive * mix((unit(snap), .9, 0), (unit(body), 1.1, .0004), (unit(ring), .2, .0006),
                                (unit(mid), .9, .0005), (unit(thump), .55, .0005)))
    action = mechanism(r, "bolt", k)
    if DRY:                                          # for automatic fire: add one shared "guntail"
        return mix((blast, 1, 0), (action, mech, r.uniform(.035, .05)))
    return mix((blast, 1, 0), (unit(tail), tg, .004), (action, mech, r.uniform(.035, .05)))


def guntail(r, preset, k):
    tl = GUNS[preset][7]
    hiss = band(noise(r, tl * 7), 90, 1500) * decay(tl * 7, tl * 1.2, .015)
    rumble = band(noise(r, tl * 7), 45, 260) * decay(tl * 7, tl * 1.5, .03)
    return mix((unit(hiss), .8, 0), (unit(rumble), .6, .01))


def tick(r, f, tau, bright=1.0):
    ring = modal(r, tau * 8, [f, f * 1.51, f * 2.37, f * 3.6], [tau, tau * .7, tau * .45, tau * .3],
                 [1, .7, .5 * bright, .35 * bright], .04)
    return unit(mix((unit(ring), .7, 0), (biquad(noise(r, .006), "hp", f) * decay(.006, .0012), .35, 0)))


def scrape(r, sec, lo, hi):
    e = np.sin(np.pi * np.linspace(0, 1, int(sec * SR))) ** 1.5
    rough = 1 + .7 * biquad(noise(r, sec), "lp", 60) * 12
    return unit(band(noise(r, sec), lo, hi) * e * np.clip(rough, .1, 3))


def mechanism(r, preset, k):
    u = r.uniform
    if preset == "dry_fire":
        return mix((tick(r, u(2300, 2700), .006), .9, 0), (tick(r, u(900, 1100), .010), .45, .004))
    if preset == "mag_out":
        return mix((tick(r, u(1700, 2000), .008), .7, 0), (scrape(r, .13, 700, 4500), .35, .02),
                   (tick(r, u(600, 750), .014), .5, .15))
    if preset == "mag_in":
        return mix((scrape(r, .10, 600, 4000), .3, 0), (tick(r, u(480, 580), .018), 1, .10),
                   (tick(r, u(1900, 2300), .008), .7, .112))
    if preset == "bolt":
        return mix((tick(r, u(1300, 1600), .010), .8, 0), (scrape(r, .05, 1200, 6000), .25, .008),
                   (tick(r, u(850, 1000), .016), 1, u(.055, .07)))
    if preset == "pump":                             # back stroke, then forward and lock
        return mix((tick(r, u(620, 720), .016), .8, 0), (scrape(r, .11, 500, 4200), .4, .01),
                   (tick(r, u(520, 600), .020), .9, .13), (scrape(r, .10, 600, 4800), .4, .20),
                   (tick(r, u(780, 900), .016), 1, .31))
    if preset == "draw":
        return mix((cloth(r, "heavy", k), .5, 0), (tick(r, u(1100, 1400), .010), .5, u(.12, .16)))
    return None


def shell(r, preset, k):
    base = {"concrete": (3100, .05), "metal": (2700, .11), "wood": (2100, .025), "dirt": (900, .008)}[preset]
    layers, at, gap, g = [], 0.0, r.uniform(.11, .16), 1.0
    for _ in range(int(r.integers(3, 6)) if preset != "dirt" else 2):
        layers.append((tick(r, base[0] * r.uniform(.93, 1.08), base[1] * r.uniform(.7, 1.1)), g, at))
        at, gap, g = at + gap, gap * r.uniform(.5, .7), g * r.uniform(.45, .65)
    return mix(*layers)


def nearmiss(r, preset, k):
    sec = .32
    x = np.linspace(-1, 1, int(sec * SR))
    c = 1500 + 2300 / (1 + np.exp(9 * (x + .05)))
    whiz = moving_band(noise(r, sec), c * r.uniform(.9, 1.1), 5) * np.exp(-(x / .22) ** 2)
    if preset == "subsonic":
        return unit(whiz)
    snap = biquad(noise(r, .01), "hp", 2500) * decay(.01, .0011, .00005)
    return mix((unit(snap), 1, .0), (unit(whiz[int(.13 * SR):]), .35, .002))


STEPS = {  # heel lo-hi, heel decay, thump Hz, grit count, grit lo-hi, grit length, grit gain
    "concrete": (300, 3200, .012, 95, 14, 2500, 9000, .004, .25),
    "wood": (180, 1500, .020, 120, 5, 900, 4000, .006, .15),
    "metal": (400, 5000, .012, 140, 6, 2500, 9000, .004, .20),
    "gravel": (250, 2500, .018, 80, 90, 1300, 7500, .009, .95),
    "dirt": (120, 1100, .024, 70, 26, 700, 3800, .008, .35),
    "grass": (200, 1500, .026, 62, 60, 2200, 9000, .012, .50),
    "snow": (180, 900, .030, 55, 150, 900, 5000, .010, .90),
    "water": (150, 1600, .045, 65, 45, 500, 3500, .022, .85),
}


def footstep(r, preset, k):
    lo, hi, d, th, n, glo, ghi, gl, gg = STEPS[preset]
    contact = .075 - .035 * k           # heel to toe closes up when running

    def strike(level):
        body = band(noise(r, .15), lo, hi * (.7 + .6 * k)) * decay(.15, d * r.uniform(.8, 1.2), .0015)
        low = band(noise(r, .16), th * .6, th * 2.5) * decay(.16, .022, .002)
        x = mix((unit(body), .8, 0), (unit(low), .2 + .4 * k, 0))
        if preset == "wood":
            x = mix((x, 1, 0), (unit(modal(r, .15, [185, 340, 610], [.03, .02, .01], [1, .5, .3], .06)), .5, 0))
        if preset == "metal":
            x = mix((x, .8, 0), (unit(modal(r, .5, [410, 730, 1290, 2150], [.12, .09, .06, .03], [1, .7, .5, .3], .05)), .4, 0))
        return x * level

    def grit():
        f = r.uniform(glo, ghi)
        if preset == "water":
            return sweep(gl * 4, f * .7, f * 1.3, .01, gl) * r.uniform(.2, 1)
        return unit(biquad(noise(r, gl * 4), "bp", f, 2) * decay(gl * 4, gl * r.uniform(.5, 1.2))) * r.uniform(.1, 1) ** 2

    if SIZE > 1.2:                      # weight: a long low thump, then loose ground falling back
        s, t = SIZE ** .5, .12 * SIZE ** .5
        thump = sweep(t * 6, 75 / s, 32 / s ** .5, .03 * s, t)
        slow = band(noise(r, t * 5), 40, 260 / s) * decay(t * 5, t * .8, .004)
        fall = grains(r, .5 * s, n * s * .6, grit, lambda: r.beta(1.3, 3) * .5 * s)
        return mix((unit(strike(1)), .35, 0), (unit(thump), .8, 0), (unit(slow), .7, 0), (unit(fall), gg * .35, .03))
    span = contact + .09
    crunch = grains(r, span + .12, n * (.7 + .6 * k), grit, lambda: r.beta(1.6, 2.4) * span)
    return mix((strike(1), .8, 0), (strike(.5 + .2 * r.uniform()), .7, contact), (unit(crunch), gg, .002))


IMPACTS = {  # modes, decays, noise lo-hi, noise decay, debris count, debris Hz, thump
    "metal": ((620, 1130, 1790, 2710, 4100), (.20, .15, .10, .07, .04), 1500, 9000, .006, 2, 4500, .35),
    "wood": ((240, 430, 790, 1300), (.028, .02, .012, .008), 300, 4500, .014, 10, 2400, .6),
    "concrete": ((310, 700), (.010, .007), 500, 7000, .018, 26, 3600, .6),
    "glass": ((2300, 3700, 5200, 7100), (.05, .04, .03, .02), 3000, 14000, .008, 55, 6500, .15),
    "dirt": ((110,), (.02,), 120, 2200, .030, 24, 1500, .9),
    "flesh": ((95, 170), (.03, .02), 150, 1500, .022, 5, 1100, .9),
}


def impact(r, preset, k):
    fr, ta, lo, hi, nd, n, df, th = IMPACTS[preset]
    a = [1 / (i + 1) ** .6 for i in range(len(fr))]
    ring = modal(r, max(ta) * 7, fr, ta, a, .06)
    hit = band(noise(r, nd * 8), lo, hi) * decay(nd * 8, nd)
    low = band(noise(r, .2), 45, 190) * decay(.2, .03, .001)
    glassy = preset == "glass"

    def chip():
        f = df * r.uniform(.6, 1.6)
        if glassy:
            return tick(r, f * .6, r.uniform(.006, .02)) * r.uniform(.05, 1) ** 2
        return unit(biquad(noise(r, .03), "bp", f, 3) * decay(.03, .004)) * r.uniform(.05, 1) ** 2

    chips = grains(r, .8 if glassy else .5, n * (.5 + k), chip, lambda: .015 + r.exponential(.18 if glassy else .10))
    return mix((unit(hit), .8, 0), (unit(ring), .7 if preset in ("metal", "glass") else .4, 0),
               (unit(low), th * (.5 + .5 * k), 0), (unit(chips), .4, .004))


def explosion(r, preset, k):
    s = {"grenade": .7, "large": 1.4}[preset]
    snap = biquad(noise(r, .03), "hp", 900) * decay(.03, .005, .0001)
    body = band(noise(r, 1.6 * s), 60, 2600 / s) * decay(1.6 * s, .16 * s, .002)
    low = unit(band(noise(r, 1.8 * s), 30, 170) * decay(1.8 * s, .3 * s, .002))
    low = low + .4 * sweep(1.8 * s, 80 / s, 30, .09 * s, .3 * s)
    rumble = band(noise(r, 4 * s), 28, 260) * decay(4 * s, .85 * s, .05)
    rumble *= 1 + .6 * np.clip(biquad(noise(r, 4 * s), "lp", 7) * 40, -1, 1.5)
    chip = lambda: unit(biquad(noise(r, .06), "bp", r.uniform(500, 4200), 2) * decay(.06, .009)) * r.uniform(.05, 1) ** 2
    debris = grains(r, 3 * s, 90 * s, chip, lambda: .25 + r.gamma(2, .35 * s))
    blast = np.tanh(4 * mix((unit(snap), .8, 0), (unit(body), 1.1, .001), (unit(low), .8, .001)))
    return mix((blast, 1, 0), (unit(rumble), .55, .01), (unit(debris), .16, 0))


def collapse(r, preset, k):
    df = {"concrete": 700, "wood": 1100}[preset]
    sec = 2.6 + 1.4 * k
    rumble = band(noise(r, sec), 35, 420) * np.interp(t_axis(sec), [0, .15, sec * .4, sec], [0, 1, .5, 0])
    parts = [(impact(r, preset, r.uniform(.3, 1)), r.uniform(.15, .9), float(min(r.gamma(2, sec / 7), sec * .85)))
             for _ in range(22)]
    chip = lambda: unit(biquad(noise(r, .05), "bp", df * r.uniform(.6, 4), 2) * decay(.05, .008)) * r.uniform(.05, 1) ** 2
    small = grains(r, sec, 260, chip, lambda: r.gamma(2.2, sec / 6))
    return mix((impact(r, preset, 1), 1.1, 0), (unit(rumble), .7, 0), (unit(mix(*parts)), .9, .03), (unit(small), .35, .05))


def cloth(r, preset, k):
    sec = {"light": .18, "heavy": .30}[preset] * r.uniform(.85, 1.2)
    e = np.sin(np.pi * np.linspace(0, 1, int(sec * SR)) ** .7) ** 2
    flutter = np.clip(1 + biquad(noise(r, sec), "lp", 35) * 18, .15, 3)
    return unit(band(noise(r, sec), 350, 5200 if preset == "light" else 2800) * e * flutter)


def whoosh(r, preset, k):
    sec = {"light": .24, "heavy": .42}[preset]
    x = np.linspace(-1, 1, int(sec * SR))
    peak = (1500 if preset == "light" else 750) * (.8 + .5 * k)
    e = np.exp(-((x - .1) / .33) ** 2)
    return unit(moving_band(noise(r, sec), 250 + peak * e, 1.6) * e)


def door(r, preset, k):
    if preset == "metal":
        return mix((tick(r, 700, .02), .6, 0), (impact(r, "metal", .8), .8, .35), (sweep(.4, 90, 48, .03, .08), .9, .35))
    sec = .7
    t = t_axis(sec)
    rate = np.interp(t, [0, .3, sec], [55, 95, 40]) * r.uniform(.9, 1.1)
    stick = (np.sin(2 * np.pi * np.cumsum(rate) / SR) > .93) * r.uniform(.5, 1, len(t))
    creak = sum(biquad(stick, "bp", f, 14) * a for f, a in ((430, 1), (910, .8), (1650, .5)))
    creak *= np.sin(np.pi * t / sec) ** .7
    return mix((tick(r, 1500, .008), .5, 0), (unit(creak), .3, .06), (impact(r, "wood", .7), .8, .82))


def thunder(r, preset, k):
    close = preset == "close"
    sec = 6.0
    layers = [(unit(band(noise(r, sec), 25, 320 if close else 160) * decay(sec, 1.7, .08)
               * np.clip(1 + biquad(noise(r, sec), "lp", 3) * 60, .15, 3)), .9, 0)]
    for _ in range(16 if close else 7):
        d = r.uniform(.08, .3)
        crack = band(noise(r, d * 5), 60, 5200 if close else 420) * decay(d * 5, d * .6, .002 if close else .04)
        layers.append((unit(crack), r.uniform(.2, .9), float(r.exponential(.35 if close else .9))))
    return mix(*layers)


#          seconds, pitch start/top/end, rough, breath, formants closed, formants open, attack
VOICES = {
    "roar": (1.9, 95, 190, 80, .75, .55, (320, 800, 2000), (620, 1250, 2600), .12),
    "growl": (1.6, 62, 74, 55, .9, .35, (260, 640, 1700), (330, 760, 1900), .25),
    "hurt": (.55, 210, 300, 120, .6, .5, (420, 1000, 2300), (700, 1400, 2800), .015),
    "attack": (.7, 130, 260, 110, .7, .6, (380, 900, 2100), (680, 1350, 2700), .04),
    "screech": (1.1, 620, 980, 540, .45, .45, (900, 2100, 3900), (1400, 2900, 5200), .03),
    "breath": (1.5, 0, 0, 0, 0, 1, (300, 900, 2200), (420, 1100, 2500), .45),
}


def creature(r, preset, k):
    """Voice: rough pulses of the throat and breath, shaped by a mouth that opens and closes. Bigger is lower and slower."""
    sec, f0, f1, f2, rough, air, shut, wide, att = VOICES[preset]
    sec *= SIZE ** .35 * r.uniform(.88, 1.15)
    drop = SIZE ** -.6 * r.uniform(.94, 1.07)
    n = int(sec * SR)
    t = np.linspace(0, 1, n)
    wander = np.interp(t, np.linspace(0, 1, 14), 1 + .05 * r.standard_normal(14))
    opened = np.clip(np.minimum(t / max(.12, att), (1 - t) / .45), 0, 1) ** .8
    env = np.minimum(t * sec / att, 1) * np.clip((1 - t) / .4, 0, 1) ** 1.3
    flutter = np.interp(np.arange(n), np.arange(0, n + 900, 900), 1 + rough * .35 * r.standard_normal(n // 900 + 2))
    voice = np.zeros(n)
    if f0:
        pitch = np.interp(t, [0, .25, .6, 1], [f0, f1, f1 * .9, f2]) * drop * wander
        jitter = np.interp(np.arange(n), np.arange(0, n + 240, 240), 1 + .05 * rough * r.standard_normal(n // 240 + 2))
        phase = np.cumsum(pitch * jitter) / SR
        pulse = (1 - phase % 1) ** 3 - .25
        half = 1 - rough * .6 * (np.floor(phase) % 2)      # every second pulse weaker: the rattle of large throats
        voice = np.tanh(2.2 * pulse * half * np.clip(flutter, .2, 2))
    breath = noise(r, sec)[:n] * (1 + .8 * rough * np.abs(voice))
    src = (1 - air * .5) * unit(voice) + air * .35 * unit(breath)
    shape = 0
    for a, b, q, g in zip(shut, wide, (2.2, 3, 3.5), (1, .6, .3)):
        shape = shape + g * moving_band(src, (a + (b - a) * opened) * max(drop, .3) ** .75, q)
    x = unit(shape) * env * np.clip(flutter, .5, 1.5)
    if f0 and SIZE > 1.5:
        x = mix((x, 1, 0), (unit(band(voice, 28, 120)) * env, .45, 0))   # felt more than heard
    return np.tanh((1 + 1.6 * k) * unit(x))


def ui(r, preset, k):
    def tone(f, sec, tau):
        t = t_axis(sec)
        return (np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t)) * decay(sec, tau, .002)
    if preset == "click":
        return tick(r, 1900, .004, .4)
    if preset == "hover":
        return tone(1250, .06, .012) * .5
    if preset == "confirm":
        return mix((tone(660, .3, .06), .7, 0), (tone(990, .4, .09), .7, .07))
    return mix((tone(311, .25, .05), .8, 0), (tone(233, .35, .08), .8, .10))


# ---------- seamless loops: everything wraps around the end ----------
def loop_noise(r, sec, lo, hi):
    return band(noise(r, sec), lo, hi, wrap=True)


def slow(r, sec, points, lo, hi):
    """Smooth random curve that ends where it starts."""
    n = int(sec * SR)
    p = r.uniform(lo, hi, points)
    x = np.arange(n) / n * points
    i = x.astype(int)
    f = (1 - np.cos(np.pi * (x - i))) / 2
    return p[i % points] * (1 - f) + p[(i + 1) % points] * f


def rain(r, preset, k, sec):
    heavy = preset == "heavy"
    wash = unit(loop_noise(r, sec, 500, 9500)) * slow(r, sec, max(3, int(sec / 2)), .85, 1.1)
    low = unit(loop_noise(r, sec, 90, 500))

    def drop():
        f = r.uniform(900, 6500)
        return sweep(.03, f, f * 1.25, .008, r.uniform(.001, .005)) * r.uniform(.05, 1) ** 3
    drops = unit(grains(r, sec, sec * (420 if heavy else 170), drop, wrap=True))
    return wash * (.8 if heavy else .3) + low * (.35 if heavy else .06) + drops * (.55 if heavy else .8)


def wind(r, preset, k, sec):
    gust = slow(r, sec, max(4, int(sec / 1.6)), .25, 1) ** (1.6 if preset == "strong" else 1)
    x = unit(loop_noise(r, sec, 60, 420)) * gust
    for f, a in ((520, .5), (840, .35), (1300, .18)):
        whistle = biquad(noise(r, sec), "bp", f * r.uniform(.9, 1.1), 7, wrap=True)
        x = x + unit(whistle) * a * gust ** 2.2 * (1.3 if preset == "strong" else .6)
    return x


def water(r, preset, k, sec):
    def bubble():
        f = r.uniform(350, 1900)
        return sweep(.07, f, f * r.uniform(1.15, 1.7), .02, r.uniform(.006, .02)) * r.uniform(.05, 1) ** 2
    b = unit(grains(r, sec, sec * (110 if preset == "stream" else 45), bubble, wrap=True))
    wash = unit(loop_noise(r, sec, 250, 3500)) * slow(r, sec, max(3, int(sec / 3)), .4 if preset == "shore" else .8, 1)
    if preset == "shore":
        wash = wash * slow(r, sec, max(3, int(sec / 4)), .05, 1) ** 1.8 * 2
    return .6 * b * (.4 if preset == "shore" else 1) + .5 * wash


def engine(r, preset, k, sec):
    rpm, cyl = {"idle": (850, 4), "driving": (2900, 4), "truck": (900, 6)}[preset]
    cycles = max(1, round(rpm / 120 * sec))          # whole cycles, so the loop closes
    fire = cycles * cyl
    n = int(sec * SR)
    x = np.zeros(n)
    level = r.uniform(.85, 1.1, cyl)
    pop = band(noise(r, .03), 60, 1500) * decay(.03, .007, .001)
    for i in range(fire):
        at = int(i * n / fire)
        idx = (at + np.arange(len(pop))) % n
        x[idx] += pop * level[i % cyl] * r.uniform(.93, 1.07)
    x = unit(x) + sum(a * unit(biquad(x, "bp", f, 5, wrap=True)) for f, a in ((95, .8), (210, .5), (480, .3)))
    return np.tanh(1.5 * unit(x)) + .06 * unit(loop_noise(r, sec, 800, 5000))


ONE = {"gunshot": (gunshot, list(GUNS)), "guntail": (guntail, list(GUNS)),
       "weapon": (mechanism, ["dry_fire", "mag_out", "mag_in", "bolt", "pump", "draw"]),
       "shell": (shell, ["concrete", "metal", "wood", "dirt"]),
       "nearmiss": (nearmiss, ["supersonic", "subsonic"]),
       "footstep": (footstep, list(STEPS)), "impact": (impact, list(IMPACTS)),
       "explosion": (explosion, ["grenade", "large"]), "collapse": (collapse, ["concrete", "wood"]),
       "cloth": (cloth, ["light", "heavy"]), "whoosh": (whoosh, ["light", "heavy"]),
       "door": (door, ["wood", "metal"]), "thunder": (thunder, ["close", "far"]),
       "creature": (creature, list(VOICES)),
       "ui": (ui, ["click", "hover", "confirm", "error"])}
LOOPS = {"rain": (rain, ["light", "heavy"]), "wind": (wind, ["breeze", "strong"]),
         "water": (water, ["stream", "shore"]), "engine": (engine, ["idle", "driving", "truck"])}


def finish(x, peak_db):
    x = biquad(x, "hp", 24)
    x = unit(x)
    loud = np.nonzero(np.abs(x) > 10 ** (-60 / 20))[0]
    x = x[:min(len(x), loud[-1] + int(.02 * SR))]
    n = min(len(x) // 4, int(.015 * SR))
    x[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2
    x[-1] = 0
    return x * 10 ** (peak_db / 20)


def save(path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    d = np.round(np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1 if x.ndim == 1 else 2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(d.tobytes())


def render(job, out):
    sound = job["sound"]
    table = ONE.get(sound) or LOOPS.get(sound)
    if not table:
        sys.exit(f"Unknown sound '{sound}'. Use --list.")
    global DRY, SIZE
    DRY, SIZE = bool(job.get("dry")), float(np.clip(job.get("size") or 1, .2, 20))
    fn, presets = table
    preset = job.get("preset") or presets[0]
    if preset not in presets:
        sys.exit(f"Unknown preset '{preset}' for {sound}: {', '.join(presets)}")
    space, meters = job.get("space"), float(job.get("distance") or 0)
    if space and space not in SPACES:
        sys.exit(f"Unknown space '{space}': {', '.join(SPACES)}")
    k = float(np.clip(job.get("intensity", .5), 0, 1))
    name = job.get("name") or "_".join(filter(None, [
        "loop" if sound in LOOPS else "sfx", sound, preset, f"x{SIZE:g}" if SIZE != 1 else "", "dry" if DRY else "", f"{meters:.0f}m" if meters else "", space or ""]))
    made = []
    for i in range(1, int(job.get("variations") or 1) + 1):
        r = np.random.default_rng([int(job.get("seed") or 1), zlib.crc32(f"{sound}/{preset}".encode()), i])
        if sound in LOOPS:
            sec = float(job.get("duration") or 8)
            if not 2 <= sec <= 60:
                sys.exit("Loop --duration must be 2 to 60 seconds")
            if sound == "engine":
                x = fn(r, preset, k, sec)
            else:                                    # decorrelated sides, partly shared
                a, b, c = (fn(r, preset, k, sec) for _ in range(3))
                x = np.stack([a + .6 * c, b + .6 * c], axis=1)
            x = unit(x) * 10 ** (float(job.get("peak", -9)) / 20)
        else:
            x = at_distance(fn(r, preset, k), r, meters)
            if space:
                x = add_space(x, r, space)
            x = finish(x, float(job.get("peak", -1.5)))
        path = Path(out) / f"{name}_{i:02d}.wav"
        save(path, x)
        made.append(path)
        print(f"{path}  {len(x) / SR:.2f}s")
    return made


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sound", nargs="?")
    p.add_argument("--preset")
    p.add_argument("--variations", type=int, default=1)
    p.add_argument("--intensity", type=float, default=.5, help="0 to 1")
    p.add_argument("--size", type=float, default=1, help="creature and footstep: body size against a human, 0.2 to 20")
    p.add_argument("--distance", type=float, default=0, help="meters; filters, does not attenuate")
    p.add_argument("--space", help="bake a room in; prefer engine reverb when available")
    p.add_argument("--dry", action="store_true", help="gunshot without its tail, for automatic fire")
    p.add_argument("--duration", type=float, help="loops only, seconds")
    p.add_argument("--peak", type=float, default=argparse.SUPPRESS, help="dBFS")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--name", help="file base name")
    p.add_argument("--batch", help="JSON list of jobs using these option names")
    p.add_argument("--out", default="audio")
    p.add_argument("--list", action="store_true")
    a = p.parse_args()
    if a.list:
        for title, table in (("One-shots", ONE), ("Loops", LOOPS)):
            print(title)
            for n, (_, pre) in table.items():
                print(f"  {n:10} {', '.join(pre)}")
        print("Spaces\n  " + ", ".join(SPACES))
    elif a.batch:
        for job in json.loads(Path(a.batch).read_text(encoding="utf-8")):
            render(job, Path(a.out) / job.get("folder", ""))
    elif a.sound:
        render(vars(a), a.out)
    else:
        p.error("name a sound, or use --list or --batch")


if __name__ == "__main__":
    main()
