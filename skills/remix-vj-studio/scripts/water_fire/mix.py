import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import *


def layer():
    return np.zeros((round(S * Q * 330), 2), "f")


drums, low, music, lead, vox, fx, delay, verb = [layer() for _ in range(8)]
# The beat numbers refer to the downbeat maps for each performance.
cache = {}


def raw(n, start, d):
    if n not in cache:
        cache[n] = sf.read(n + ".wav", dtype="float32")[0]
    o = (0.176 * 118 if n[0] == "a" else 0.003 * 140) / 132
    a = round(S * (start * Q + o))
    return cache[n][max(0, a) : a + round(d * Q * S)]


def band(x, high=0, cut=0):
    if high:
        x = hp(x, high)
    if cut:
        x = lp(x, cut)
    return x


def level(x, target):
    n = 4410
    y = x[: (len(x) // n) * n]
    ref = (
        np.percentile(np.sqrt(1e-10 + np.mean(y.reshape(-1, n * 2) ** 2, axis=1)), 79)
        if len(y)
        else rms(x)
    )
    return x * (db(target) / max(0.006, ref))


def clip(
    n,
    start,
    d,
    b,
    vol=-14,
    a=0.008,
    r=0.04,
    pan=0,
    echo=-99,
    room=-21,
    dst=None,
    h=0,
    l=0,
    rev=False,
    rate=1,
    wide=1,
):
    x = raw(n, start, d)
    if dst is None:
        dst = vox if n[1] == "v" else music
    if rev:
        x = x[::-1]
    if rate != 1:
        x = sig.resample(x, int(round(len(x) / rate)), axis=0)
    x = band(x, h or (105 if n[1] == "v" else 145), l)
    if wide != 1:
        x = x * wide + x.mean(axis=1, keepdims=True) * (1 - wide)
    if n[1] == "v" and dst is vox:
        x = x + hp(x, 4200) * 0.085
        x = level(x, vol)
        x = np.tanh(x * 1.36) / 1.245
    else:
        x = level(x, vol)
    x = env(x, a, r)
    add(dst, x, b, 0, pan)
    if room > -80:
        add(verb, x, b, room, pan)
    if echo > -80:
        add(delay, x, b, echo, pan)


def throw(n, start, d, b, vol=-14):
    clip(n, start, d, b, vol, a=0.02, dst=delay, h=340, l=6100, room=-80)


def voice(n, start, d, b, vol=-14, **kw):
    clip(n + "v", start, d, b, vol, **kw)


def back(n, start, d, b, vol=-20, **kw):
    clip(n + "o", start, d, b, vol, **kw)


D = 26
G = 31
A = 33
C = 36
F = 29
B = 34
chords = {
    D: [50, 57, 62, 65, 69],
    G: [43, 55, 58, 62, 69],
    A: [45, 52, 57, 60, 67],
    B: [46, 53, 57, 62, 65],
    C: [48, 55, 60, 64, 67],
    F: [41, 53, 57, 60, 65],
}


def pad(b, n, d=4, vol=-29, wide=False):
    for j, m in enumerate(chords[n]):
        x = synth(m, d + 0.37 if not wide else d + 0.03, "wide" if wide else "pad")
        add(lead if wide else music, x, b, vol - 1 * (j == 0), [0, -0.21, 0.2, -0.36, 0.31][j])
        add(verb, x, b, vol - 18)


def pluck(b, n, vol=-19, kind="pluck", pan=0):
    x = synth(n, 0.96 if kind == "pluck" else 0.37, kind)
    add(lead, x, b, vol, pan)
    add(delay, x, b, vol - 11, -pan)
    add(verb, x, b, vol - 14)


def riser(b, d, vol=-12, which=0):
    t = tvec(d * Q)
    u = t / (d * Q)

    def whoosh(side):
        z = noise(t)
        x = (lp(hp(z, 380), 2100) * (1 - u) + hp(lp(z, 11000), 2300) * u) * (
            0.7 + 0.3 * sn(2 * u + side * 0.131)
        )
        return x

    a = np.column_stack((whoosh(0), whoosh(1)))
    phase = hz(50) * (1 + 0.004 * which) * d * Q * (4**u - 1) / np.log(4)
    a += (0.11 * sn(phase) + 0.046 * sn(phase * 1.5) + 0.05 * sn(phase * 2))[:, None]
    a *= ((u**1.85) * (0.88 + 0.12 * sn(t / Q * 2)))[:, None]
    add(fx, pk(env(a, 0.1, 0.036)), b, vol)


def impact(b, v=-9, drop=False):
    add(fx, crash, b, v, -0.25)
    add(fx, crash, b + 0.028, v - 3, 0.5)
    add(verb, crash, b, v - 3)
    if drop:
        t = tvec(2.8)
        x = env(sn(chirp(t, 34, 60, 0.28)) * np.exp(-t * 1.7), 0.013, 0.3)
        add(fx, x, b, v - 1)


def roll(b, d, vol=-9):
    s = 0
    while s < d - 0.01:
        rem = d - s
        step = 0.5 if rem > 4 else 0.25 if rem > 1 else 0.125
        v = vol - 12 * (1 - s / d) - 2 * (s % 1 > 0.01)
        add(
            drums,
            env(snare[: round(0.96 * S * Q * step)], 0.001, 0.008),
            b + s,
            v,
            np.sin(s * 4) * 0.26,
        )
        s += step


def fill(b, mode=0, v=-9):
    seq = [
        [(0, 0), (0.5, 2), (0.76, 1), (1, 0), (1.25, 1), (1.5, 3), (1.75, 2)],
        [(0, 2), (0.25, 1), (0.5, 3), (0.75, 1), (1, 0), (1.5, 0)],
        [(0, 3), (0.33, 2), (0.66, 1), (1, 0), (1.33, 1), (1.66, 0)],
    ][mode]
    for i, (o, num) in enumerate(seq):
        add(drums, toms[num], b + o, v - 2 * (i % 2), np.sin(i * 2) * 0.5)
        add(verb, toms[num], b + o, v - 12)


pump = np.zeros(len(low), "f")


def kickat(b, v=-4.2):
    add(drums, kick, b, v)
    a = round(b * S * Q)
    t = tvec(0.396)
    p = (1 - np.exp(-np.maximum(0.32 - t, 0) * 30)) * np.exp(-((t / 0.157) ** 1.85))
    pump[a : a + len(t)] = np.maximum(pump[a : a + len(t)], p * min(1, db(v + 4.2)))


def beat(bar, n, mode=1, cut=4):
    b = bar * 4
    for j in range(cut):
        pos = b + j
        note = D if (bar == 31 and j >= 2) else n
        if mode == 0:
            if j in [0, 3] or j == 2 and bar % 2:
                kickat(pos, -6.6)
            if j == 2:
                add(drums, snare, pos, -10)
                add(drums, clap, pos + 0.021, -10)
            if j in [0, 2]:
                add(low, bass(note, 1.87, 0), pos, -10)
        else:
            kickat(pos, -5.65 if mode == 1 else -4.2)
            if j % 2:
                add(drums, clap, pos + 0.016, -10.7 if mode == 1 else -8.4, -0.055)
                add(drums, snare, pos, -15 if mode == 1 else -13)
                add(verb, clap, pos + 0.021, -22)
            if mode == 1:
                add(low, bass(note, 0.49, 0), pos + 0.485, -9.2)
                if j in [0, 2]:
                    add(low, bass(note, 0.24, 0), pos + 0.243, -13.5)
            if mode == 2:
                if j % 2 == 0 or bar % 2 == 1:
                    add(low, bass(note, 0.234, 1), pos + 0.25, -11)
                add(low, bass(note, 0.26 if j != 1 else 0.46, 1), pos + 0.50, -7.7)
                if j != 1:
                    add(
                        low,
                        bass(note + 12 if j == 3 and bar % 2 else note, 0.23, 1),
                        pos + 0.765,
                        -9.9,
                    )
            if mode == 3:
                for z, v in [(0.25, -10), (0.50, -7.45), (0.75, -8.9)]:
                    add(
                        low,
                        bass(note + 12 * (z == 0.75 and j == 3 and bar % 2 == 1), 0.241, 2),
                        pos + z,
                        v,
                    )
            if mode == 4:
                add(low, bass(note, 0.70, 0), pos + 0.27, -8.3)
                add(low, bass(note + 12, 0.45, 1), pos + 0.5, -15.5)
        add(drums, oh, pos + 0.5, -13 if mode >= 2 else -16, 0.22)
        add(drums, hh, pos, -19, -0.09)
        for z in [0.267, 0.768]:
            if mode >= 2 or j % 2:
                add(
                    drums,
                    sh,
                    pos + z + R.uniform(-0.009, 0.009),
                    R.uniform(-22, -17),
                    -0.39 if z < 0.5 else 0.37,
                )
        if mode != 0:
            if j % 2 == 0:
                add(drums, toms[1], pos + 0.75, -17 + R.random() * 2, -0.32)
            if j == 1:
                add(drums, toms[2], pos + 0.52, -15, 0.45)
            if j == 3:
                add(drums, toms[0], pos + 0.25, -14, -0.25)
            if j == 2:
                add(drums, toms[3], pos + 0.27, -18, 0.26)


def walk(b, seq, vol=-21, kind="pluck"):
    for i, m in enumerate(seq):
        if m:
            add(
                lead,
                synth(m, 0.84 if kind == "pluck" else 0.37, kind),
                b + i * 0.5,
                vol - (i % 2) * 2,
                np.sin(i) * 0.32,
            )
        if m:
            add(delay, synth(m, 0.84 if kind == "pluck" else 0.37, kind), b + i * 0.5, vol - 14)


def echoes():
    global verb, delay
    dl = band(delay, 365, 5750)
    for i in range(1, 6):
        e = dl if i % 2 else dl[:, ::-1]
        add(fx, e, 0.75 * i, -2.1 - 5.8 * (i - 1), (-0.58 if i % 2 else 0.58))
        if i == 1:
            add(verb, e, 0.75 * i, -9)
    irT = tvec(2.87)
    for i in [0, 1]:
        ir = hp(lp(noise(irT), 7900), 330) * np.exp(-irT * 3.22) * np.minimum(1, irT * 33)
        ir[:1170] = 0
        ir /= np.sqrt((ir**2).sum())
        fx[:, i] += sig.oaconvolve(verb[:, i], ir, mode="full")[: len(fx)]


# First question, first answer
back("b", 2.95, 16.8, 0, -20, r=0.47, room=-12, wide=1.2)
voice("b", 4.12, 15.25, 1.17, -15.7, r=0.16, room=-15)
throw("bv", 17.63, 1.6, 14.68, -26)
back("a", 1, 3.92, 0, -23, r=0.31, room=-9, l=6200)
back("a", 9, 3.8, 8, -25, room=-13)
voice("a", 88.84, 15.34, 15.84, -15.8, room=-14)
back("a", 89, 15.94, 16, -21.5, room=-13)
back("b", 76, 8.05, 16, -25, room=-12, l=4200)
for i, n in enumerate([D, D, A, G]):
    pad(16 + i * 4, n, vol=-31)
impact(16, -15, True)
for i in range(8):
    add(drums, env(lp(kick, 510)), 24 + i, -10.8 + i * 0.44)
    add(drums, hh, 24.5 + i, -19 + i * 0.32)
riser(23, 9, -15)
back("a", 85, 3.92, 28, -19.5, r=0.15, echo=-16)
# Water and fire
voice("b", 128.42, 32.47, 32.42, -14.3, room=-19)
back("b", 128, 32, 32, -22, wide=1.3)
for i, n in enumerate([C, B, G, D, C, B, G, D]):
    beat(8 + i, n, 1, 3 if i == 7 else 4)
    if i % 2 == 0:
        back("a", 1 if n == D else 9, 1.85, 32 + i * 4, -24.5, room=-18, pan=-0.18)
    if i == 3:
        back("a", 85, 3.97, 44, -21.3, echo=-19)
    if i >= 4:
        pad(32 + 4 * i, n, vol=-32)
impact(32, -11)
fill(62, 1, -11)
# Gates opening
voice("b", 64.67, 30.91, 64.67, -13.35, r=0.10, room=-17)
back("b", 64, 31.92, 64, -19.7, wide=1.18)
throw("bv", 93.5, 1.75, 93.5, -24)
for i, n in enumerate([D, B, G, D, C, B, G, D]):
    b = 64 + 4 * i
    pad(b, n, vol=-29)
    if i < 6:
        beat(16 + i, n, 1)
    else:
        add(low, bass(n, 3.7 if i == 6 else 1.8, 0), b, -13)
    if i >= 4:
        walk(
            b,
            [
                chords[n][1],
                chords[n][3],
                chords[n][2],
                chords[n][4],
                chords[n][1],
                chords[n][2],
                chords[n][3],
                chords[n][4],
            ],
            -25 + i * 0.48,
        )
back("a", 85, 3.71, 76.64, -18.4, echo=-14)
back("a", 197, 2.71, 92.15, -19.4, echo=-13)
riser(79, 16, -9)
roll(84, 10.88, -8)
impact(64, -13)
# First drop
voice("a", 200.722, 32.15, 95.722, -13.35, room=-17)
throw("av", 230.4, 2.25, 125.4, -21)
back("a", 201, 31.92, 96, -22.2, wide=1.23)
back("b", 76, 4, 96, -21)
back("b", 92, 4, 100, -22)
back("b", 72, 4, 108, -21)
back("b", 72, 4, 116, -21)
back("b", 68, 4, 120, -21)
impact(96, -8)
for i, n in enumerate([D, D, A, G, F, G, B, C]):
    b = 96 + 4 * i
    beat(24 + i, n, 2, 4 if i != 7 else 3)
    pad(b, n, vol=-31)
    if i in [0, 1, 3, 5, 6]:
        m = chords[n]
        walk(b, [0, m[2], 0, m[3], m[2], 0, m[4], m[3]], -23)
    if i == 3:
        fill(b + 2, 0, -12)
    if i == 6:
        riser(b, 7.6, -13)
    if i == 7:
        fill(126, 2, -10)
# A brass solo, punctuated by Ben Tzur
impact(128, -10)
back("a", 232.979, 15.96, 127.979, -14.8, dst=lead, echo=-17, room=-16)
for i, n in enumerate([D, D, D, D, G, B, C, D]):
    b = 128 + i * 4
    beat(32 + i, n, 3, 3 if i == 7 else 4)
    if i in [0, 1, 2, 3]:
        pluck(b + 0.25, 62, -18, "acid", 0.24)
        pluck(b + 2.75, 69, -19, "acid", -0.26)
    if i < 7:
        add(drums, hh, b + 3.75, -17, -0.21)
    if i % 4 == 3:
        fill(b + 2, 0, -11)
voice("b", 159.22, 1.69, 130.35, -16.8, echo=-8, pan=-0.21)
voice("b", 159.22, 1.69, 134.35, -16.8, echo=-8, pan=0.21)
voice("b", 74.73, 5.44, 138.73, -14.8, echo=-11)
for n, v in [("ao", -16.65), ("av", -18)]:
    clip(n, 249, 15.84, 144, v, dst=lead, room=-13, echo=-19)
back("b", 72, 4, 144, -22)
back("b", 68, 4, 148, -22)
back("b", 76, 4, 156, -22)
clip("ad", 249, 15.76, 144, -23, h=750, dst=drums)
riser(152, 7.55, -11)
# Cut to half time and turn the spoken rhythm into a fill
impact(160, -12, True)
voice("a", 264.67, 7.05, 159.67, -14, room=-13)
back("b", 76, 8.25, 160, -20, room=-12)
pad(160, D, 8, -29)
for i, (o, d, rate) in enumerate(
    [
        (0, 1.77, 1),
        (1.81, 1.78, 1),
        (3.49, 1.78, 1.12246),
        (4.69, 1.58, 1.3348),
        (5.8, 0.57, 1.498),
        (6.25, 0.6, 1.498),
        (6.67, 0.69, 2),
        (7, 0.69, 2),
    ]
):
    clip(
        "av",
        269.045,
        d,
        168 + o,
        -16 - 0.48 * i,
        pan=np.sin(i * 3.6) * 0.52,
        rate=rate,
        echo=-14,
        room=-16,
    )
back("a", 85, 4, 172, -19.5, echo=-16)
for j in [168, 170.75, 172, 173.5]:
    kickat(j, -6)
roll(172, 3.75, -12)
riser(167, 9, -14)
# Second build and double chorus
voice("b", 160.91, 31.99, 176.91, -14.1, room=-20)
back("b", 160, 32, 176, -20.6)
impact(176, -11)
for i, n in enumerate([C, B, G, D, C, B, G, D]):
    b = 176 + i * 4
    beat(44 + i, n, 0 if i < 4 else 1, 4 if i < 7 else 2)
    if i == 3:
        back("a", 85, 3.85, 188, -21, echo=-13)
    if i >= 4:
        pad(b, n, vol=-29.7)
fill(190, 2, -12)
roll(199, 8, -9.5)
riser(191, 16.6, -9.6)
voice("b", 192.90, 63.51, 208.90, -13.1, room=-17)
back("b", 192, 64, 208, -20.7, wide=1.18)
impact(208, -11)
for i, n in enumerate([C, B, G, D] * 4):
    b = 208 + i * 4
    if i < 2:
        pad(b, n, vol=-27)
        add(low, bass(n, 3.6, 0), b, -12)
        for j in range(4):
            if i == 0 or j < 2:
                kickat(b + j, -7)
    else:
        beat(52 + i, n, 4 if i < 10 else 3, 4 if i not in [9, 15] else 3)
        pad(b, n, vol=-28.8 if i < 10 else -31.1, wide=True)
        m = chords[n]
        walk(b, [m[1], 0, m[2], m[3], 0, m[2], m[4], 0], -23.5)
    if i in [3, 7, 11]:
        back("a", 85 if i != 7 else 197, 3.96, b + 0.48, -16, echo=-15, dst=lead)
    if i in [5, 9, 13]:
        back("a", 253, 3.98, b, -22, echo=-14)
    if i in [6, 10, 14]:
        back("a", 249, 3.98, b, -22)
    if i in [5, 9, 13]:
        fill(b + 2, 1, -12)
impact(216, -8)
impact(248, -10)
roll(212, 3.55, -9.6)
riser(208, 7.65, -11)
riser(239, 8.9, -12)
riser(262, 9, -9)
roll(266, 5, -11)
throw("bv", 251.1, 4.74, 267.1, -20)
# Finale, answered by the lead instruments
impact(272, -8)
for i, n in enumerate([D, D, D, D, G, B, C, D]):
    b = 272 + i * 4
    beat(68 + i, n, 3, 4 if i != 7 else 3)
    if i < 4:
        walk(b, [50, 62, 65, 64, 0, 62, 69, 67], -23, "acid")
    else:
        pad(b, n, vol=-32, wide=True)
        walk(
            b, [0, chords[n][2], chords[n][3], 0, chords[n][4], 0, chords[n][3], chords[n][2]], -21
        )
back("a", 121, 7.43, 272, -15, echo=-14, dst=lead)
back("a", 241, 7.76, 280, -15, echo=-14, dst=lead)
voice("a", 200.65, 7.44, 279.65, -14.3, echo=-14)
voice("b", 200.405, 7.53, 288.405, -13.35, echo=-15)
back("a", 249, 15.66, 288, -18.3, dst=lead, echo=-16)
clip("av", 249, 15.66, 288, -20, dst=lead, echo=-16)
back("b", 72, 4, 288, -22)
back("b", 68, 4, 292, -22)
back("b", 76, 4, 300, -22)
voice("a", 359.04, 7.49, 296.04, -13.9, room=-17, echo=-16)
fill(286, 0, -10)
fill(302, 2, -9)
riser(296, 7.6, -11)
# Return to the opening piano
impact(304, -12, True)
voice("a", 334.76, 7.46, 303.76, -15.3, room=-15)
back("b", 76, 8, 304, -20, room=-13)
back("a", 1, 7.96, 304, -22.4, room=-14)
voice("b", 120.5, 7.3, 312.5, -14.55, room=-13, echo=-17)
back("b", 120.0, 7.95, 312, -19.8, room=-11)
pad(312, G, 4, -31)
pad(316, D, 5, -28)
back("a", 1, 1.86, 320, -20.3, r=0.41, room=-7)
pluck(320, 62, -19)
pluck(320.07, 69, -21)
pluck(320.12, 74, -24)
# Transient accents and a moving backbeat
for b, d in [(96, 31), (128, 31), (216, 55), (272, 31)]:
    for j in range(d):
        if j % 2 == 1:
            add(drums, clap, b + j + 0.038, -14, 0.22)
            add(verb, snare, b + j, -23, -0.21)
        add(drums, hh, b + j + 0.507, -15, -0.38)
        if j % 4 in [0, 3]:
            add(drums, sh, b + j + 0.736, -18, 0.44)
    add(fx, crash[::-1], b - len(crash) / S / Q, -11)
# The two voices give way to a short breath before the downbeats
for b, lng in [(96, 0.584), (160, 0.365), (216, 0.475), (272, 0.54), (304, 0.375)]:
    m0 = round((b - lng - 0.31) * S * Q)
    m1 = round((b + 0.025) * S * Q)
    m = np.linspace(-lng - 0.31, 0.025, m1 - m0)
    g = 1 - np.interp(m, [-lng - 0.31, -lng, -0.064, -0.016], [0, 0.996, 0.996, 0])
    for stem in [drums, low, music, lead, fx]:
        stem[m0:m1] *= g[:, None]
    if b == 96:
        a0 = round((b - 0.66) * S * Q)
        gg = np.interp(
            np.linspace(-0.66, 0.02, round((b + 0.02) * S * Q) - a0),
            [-0.66, -0.485, -0.30, -0.218],
            [1, 0, 0, 1],
        )
        vox[a0 : a0 + len(gg)] *= gg[:, None]
print("built", flush=True)
echoes()
for x, depth in [(low, 0.99), (music, 0.49), (lead, 0.53), (fx, 0.36), (vox, 0.118)]:
    x *= 1 - pump[:, None] * depth
for n, x in zip(
    ["kit", "bass", "instruments", "lead", "vocals", "fx"], [drums, low, music, lead, vox, fx]
):
    print(n, round(mdb(x), 2), round(float(np.max(abs(x))), 3), flush=True)
mus = music + lead
for n, x in [("vocal", vox), ("drum", drums), ("mus", mus), ("bass", low)]:
    np.save(n + ".npy", np.sqrt(np.mean(x.reshape(4500, -1) ** 2, axis=1)))
mix = hp(vox + drums + low + mus + fx, 26)
# mild color into a linked stereo look-ahead limiter
from scipy.ndimage import maximum_filter1d, uniform_filter1d

mix += hp(mix, 7400) * 0.058
mix = env(mix, 0.034, 2.25)
sf.write("premaster.wav", mix, S, subtype="FLOAT")
