import numpy as np, soundfile as sf, scipy.signal as sig
from functools import lru_cache
from math import pi

S = 44100
Q = 60 / 132
R = np.random.default_rng(78)


def tvec(d):
    return np.arange(round(S * d), dtype="f") / S


def db(x):
    return 10 ** (x / 20)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def hp(x, f, o=2):
    return sig.sosfilt(sig.butter(o, f, fs=S, btype="high", output="sos"), x, axis=0).astype("f")


def lp(x, f, o=2):
    return sig.sosfilt(sig.butter(o, f, fs=S, btype="low", output="sos"), x, axis=0).astype("f")


def pk(x):
    return x / (np.max(abs(x)) + 1e-7)


def rms(x):
    return np.sqrt(np.mean(x**2) + 1e-10)


def mdb(x):
    return 20 * np.log10(rms(x))


def env(x, a=0.004, r=0.015):
    y = x.copy()
    for n, j in [(int(a * S), 0), (int(r * S), 1)]:
        n = min(n, len(x))
        if n:
            f = np.sin(np.linspace(0, pi / 2, n)) ** 2
            if x.ndim == 2:
                f = f[:, None]
            if j:
                y[-n:] *= f[::-1]
            else:
                y[:n] *= f
    return y


def add(dst, x, b, vol=0, pan=0):
    i = round(b * Q * S)
    a, c = max(0, i), min(i + len(x), len(dst))
    if a >= c:
        return
    v = x[a - i : c - i]
    if v.ndim == 1:
        v = v[:, None]
    dst[a:c] += v * (db(vol) * np.sqrt([1 - pan, 1 + pan])).astype("f")


def noise(t):
    return R.standard_normal(len(t), dtype="f")


def sn(phase):
    return np.sin(2 * pi * phase)


def chirp(t, f, a, decay):
    return t * f + a * decay * (1 - np.exp(-t / decay))


t = tvec(0.445)
p = chirp(t, 51, 155, 0.020) + 5.75 * (1 - np.exp(-t / 0.004)) + 0.33 * (1 - np.exp(-t / 0.00055))
thump = (
    (sn(p) + 0.15 * sn(2 * p - 0.04) + 0.085 * sn(3 * p))
    * (np.exp(-t * 4.5))
    * np.minimum(1, np.maximum(0, (0.393 - t) * 7))
)
kick = pk(env(np.tanh(1.52 * thump) + 0.25 * hp(noise(t), 2300) * np.exp(-t * 380), 0.00012, 0.014))
t = tvec(0.32)
clap = pk(
    env(
        hp(lp(noise(t), 10500), 820)
        * sum(
            np.exp(-np.maximum(0, t - u) * r) * (t >= u) * g
            for u, r, g in [
                (0, 247, 0.87),
                (0.009, 214, 0.85),
                (0.019, 240, 0.98),
                (0.03, 32, 0.71),
                (0.03, 11, 0.14),
            ]
        )
        + hp(lp(noise(t), 1950), 1150) * 0.49 * np.exp(-t * 22),
        0.0004,
        0.03,
    )
)
snare = pk(
    env(
        sn(chirp(t, 180, 215, 0.009)) * np.exp(-t * 24) * 0.75
        + hp(noise(t), 1150) * np.exp(-t * 22) * 0.54,
        0.0007,
        0.014,
    )
)


def hat(d):
    t = tvec(d * 5)
    x = noise(t) + 0.4 * sum(np.sign(sn(t * f)) for f in [6381, 7271, 8374, 9468])
    return pk(env(hp(lp(x, 15100), 6800) * np.exp(-t / d), 0.0003, 0.012))


hh = hat(0.017)
oh = hat(0.065)
sh = hat(0.028)


def tom(f, d):
    t = tvec(d * 5)
    p = chirp(t, f, 1.36 * f, 0.007)
    return pk(
        env(
            (sn(p) + 0.25 * sn(1.52 * p) + 0.33 * sn(2.56 * p) * np.exp(-t * 70)) * np.exp(-t / d)
            + 0.24 * noise(t) * np.exp(-t * 220),
            0.0004,
            0.02,
        )
    )


toms = [tom(f, d) for f, d in [(146.83, 0.096), (293.66, 0.056), (440, 0.034), (587, 0.021)]]
t = tvec(2.45)
crash = pk(
    env(
        hp(noise(t), 5400) * np.exp(-t * 2.35) + 0.3 * hp(noise(t), 1220) * np.exp(-t * 4.1),
        0.001,
        0.23,
    )
)


@lru_cache(None)
def bass(m, d, kind):
    t = tvec(d * Q)
    f = hz(m)
    p = chirp(t, f, f * 0.13, 0.018)
    bite = np.exp(-t * 18)
    x = (
        sn(p)
        + (0.29 + 0.14 * bite) * sn(2 * p + 0.03)
        + (0.17 + 0.16 * bite) * sn(p * 3)
        + bite * (0.14 * sn(p * 4) + 0.09 * sn(p * 5) + 0.07 * sn(p * 6))
    )
    if kind == 1:
        x += 0.16 * sn(p * 3 - 0.32) * sn(t * 4.4) + 0.15 * sn(p * 5) + 0.10 * sn(p * 7)
    if kind == 2:
        x += 0.24 * (p * 4 % 1 - 0.5) * np.exp(-t * 4)
    return env(np.tanh(1.32 * x) * (0.73 + 0.27 * np.exp(-t * 9)), 0.003, min(0.033, d * Q * 0.25))


@lru_cache(None)
def synth(m, d, k):
    t = tvec(d * Q)
    f = hz(m)
    ph = t * f

    def saw(p):
        return p % 1 * 2 - 1

    def chside(side):
        if k == "pad" or k == "wide":
            n = 7
            det = 0.007 if k == "wide" else 0.004
            a = sum(
                saw(
                    ph * (1 + det * (v / n * 2 - 1))
                    + v * 0.21
                    + side * (v * 0.131 + 0.09)
                    + 0.016 * sn(t * 0.45 + v)
                )
                for v in range(n)
            ) / np.sqrt(n)
            a += 0.35 * sn(ph) + 0.21 * sn(ph * 2)
            if k == "pad":
                return env(lp(a, 1450) * np.exp(-t * 0.36), 0.145, 0.28)
            return env(lp(a, 4100) * (0.57 + 0.43 * np.exp(-t * 9)), 0.013, 0.075)
        if k == "pluck":
            a = (
                sn(ph + 0.082 * sn(2.001 * ph) * np.exp(-t * 13))
                + 0.45 * sn(2.003 * ph + 0.035 * side)
                + 0.23 * sn(3.002 * ph)
                + 0.12 * sn(5.002 * ph)
                + 0.1 * sn(7 * ph)
            )
            return env(
                a * np.exp(-t * 11) + 0.108 * sn(ph * (1 + side * 0.003)) * np.exp(-t * 3),
                0.0018,
                0.043,
            )
        if k == "acid":
            a = sn(ph + 0.41 * np.exp(-t * 20) * sn(ph * 2)) + 0.4 * sn(2 * ph) + 0.32 * sn(3 * ph)
            return env(lp(np.tanh(a * 1.3), 2700) * np.exp(-t * 12), 0.002, 0.015)

    return np.column_stack([chside(-1), chside(1)]).astype("f")
