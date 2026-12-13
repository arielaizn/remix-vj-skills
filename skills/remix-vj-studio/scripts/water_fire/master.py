import numpy as np, soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
import sys

x, s = sf.read("premaster.wav", dtype="float32")
g = float(sys.argv[1]) if len(sys.argv) > 1 else 1.19
x = np.tanh(x * g * 0.89) / 0.89
ceiling = 10 ** (-1.15 / 20)
peak = np.max(abs(x), axis=1)
gain = np.minimum(1, ceiling / np.maximum(0.01, maximum_filter1d(peak, size=1541, origin=460)))
gain = uniform_filter1d(gain, size=529)
x = np.clip(x * gain[:, None], -ceiling, ceiling) * 0.883
sf.write("remix.wav", x, s, subtype="PCM_24")
for i in range(0, 82, 2):
    y = slice(round(i * s * 240 / 132), round((i + 2) * s * 240 / 132))
    print(
        i,
        round(20 * np.log10(np.mean(x[y] ** 2) ** 0.5), 1),
        round(20 * np.log10(gain[y].min()), 1),
    )
