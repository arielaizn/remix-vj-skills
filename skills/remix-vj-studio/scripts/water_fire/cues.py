import numpy as np, sys
from scipy.ndimage import gaussian_filter1d as sm

f = 60
N = 9000
t = np.arange(N) / f
b = t * 132 / 60


def rms(n, sig):
    x = np.load(n + ".npy")
    x = np.interp(t, np.arange(len(x)) / 30.0, sm(x, sig))
    return np.minimum(x / np.percentile(x, 97), 1.28)


v = rms("vocal", 1.95)
m = rms("mus", 2.65)
dr = rms("drum", 0.8)
ba = rms("bass", 1.02)
k = np.zeros_like(t)
for i in range(320):
    j = round(i * f / 2.2)
    if dr[j : j + 6].max() > 0.68:
        k = np.maximum(
            k,
            np.exp(-np.maximum((b - i), 0) * 4.75)
            * np.clip((b - i + 0.066) / 0.075, 0, 1)
            * dr[j : j + 6].max(),
        )
# begin, world, grade, starting scale, ending scale, movement
cues = [
    (0, 0, 0, 0.64, 1, 0),
    (16, 0, 1, 1.08, 1.26, 1),
    (32, 2, 1, 0.91, 1.17, 0),
    (48, 0, 2, 1.26, 1.03, 2),
    (64, 4, 2, 0.72, 1.22, 0),
    (80, 1, 3, 0.86, 1.31, 0),
    (96, 3, 1, 0.98, 1.16, 0),
    (112, 2, 3, 1.24, 0.86, 1),
    (128, 1, 1, 1.0, 0.88, 1),
    (136, 3, 2, 1.08, 1.34, 1),
    (144, 4, 3, 1.15, 0.85, 1),
    (152, 1, 2, 0.89, 1.28, 2),
    (160, 0, 0, 0.83, 1.04, 3),
    (168, 2, 4, 0.7, 1.24, 2),
    (176, 5, 0, 0.85, 1.16, 0),
    (192, 1, 0, 0.98, 0.89, 0),
    (208, 0, 3, 0.86, 1.31, 4),
    (216, 2, 2, 1.08, 1.31, 3),
    (224, 3, 3, 1.22, 0.93, 2),
    (232, 1, 4, 1.18, 0.86, 1),
    (240, 4, 2, 1.08, 0.88, 1),
    (248, 5, 1, 1.27, 0.84, 1),
    (256, 3, 0, 1.13, 0.9, 1),
    (264, 0, 4, 1.45, 0.81, 2),
    (272, 1, 3, 1.28, 1.04, 2),
    (280, 3, 1, 1, 1.26, 3),
    (288, 2, 4, 1.1, 1.35, 2),
    (296, 5, 2, 0.84, 1.34, 1),
    (304, 0, 1, 1.18, 1.04, 1),
    (312, 0, 0, 1.02, 0.72, 0),
    (330, 0, 0, 1, 1, 0),
]
k = sm(k, 1.12)
scene, grad, u, zoom, var, accent = np.zeros((6, N))
for j, (st, w, g, z0, z1, r) in enumerate(cues[:-1]):
    en = cues[j + 1][0]
    sel = (b >= st) & (b < en)
    a = (b[sel] - st) / (en - st)
    scene[sel] = w
    grad[sel] = g
    var[sel] = r
    u[sel] = a
    zoom[sel] = z0 + (z1 - z0) * (0.62 * (3 * a**2 - 2 * a**3) + 0.38 * a)
    if st > 0:
        accent[sel] = np.exp(-(b[sel] - st) * 2.5) * (1.1 if st in [96, 128, 216, 272] else 0.42)
drive = np.cumsum(ba * 0.22 + dr * 0.29 + 0.68) / f
amp = np.interp(
    b,
    [
        0,
        2.5,
        12,
        24,
        32,
        64,
        80,
        94,
        96,
        159,
        160,
        168,
        176,
        206,
        209,
        216,
        272,
        303,
        304,
        311,
        320,
        327,
        330,
    ],
    [
        0.54,
        0.92,
        0.91,
        0.97,
        1,
        0.96,
        1,
        1.12,
        1,
        1,
        0.88,
        0.95,
        1,
        1.04,
        0.98,
        1.04,
        1.04,
        1,
        0.94,
        0.9,
        0.88,
        0.07,
        0,
    ],
)
for hit in [96, 160, 216, 272, 304]:
    amp *= np.interp(b - hit, [-0.9, -0.27, -0.09, 0], [1, 0.42, 0.47, 1])
data = np.stack(
    (t, b, k, ba, v, dr, m, scene, u, grad, zoom, var, accent, drive, amp, np.arange(N)), axis=1
).astype("f")
data.tofile("show.bin")
data[
    [int((c[0] + (cues[i + 1][0] - c[0]) * 0.37) * f / 2.2) for i, c in enumerate(cues[:-1])]
].tofile("test.bin")
data[np.arange(2420, 3000, 1)].tofile("motion.bin")
