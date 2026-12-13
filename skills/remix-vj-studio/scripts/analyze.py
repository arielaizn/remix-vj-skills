"""Estimates for arranging. A pulse phase is not necessarily a downbeat."""

from media import *


def rms(x):
    return float(np.sqrt(np.mean(x * x) + 1e-14))


NOTES = "C C# D Eb E F F# G Ab A Bb B".split()


def musical_key(chroma):
    profiles = np.array(
        [
            [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88],
            [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17],
        ]
    )
    if np.std(chroma) < 1e-8:
        return []
    scores = [
        (round(float(np.corrcoef(chroma, np.roll(p, i))[0, 1]), 3), NOTES[i] + " " + mode)
        for mode, p in zip(["major", "minor"], profiles)
        for i in range(12)
    ]
    return [{"key": k, "score": s} for s, k in sorted(scores, reverse=True)[:3]]


def analyze(path):
    x, s = sf.read(path, dtype="float32", always_2d=True)
    need(
        s == SR and len(x) > 2 * s and rms(x) > 0.0001,
        "Expected audible 44.1 kHz WAV longer than 2 seconds",
    )
    y = signal.resample_poly(x.mean(axis=1), 1, 4)
    sr = s / 4
    hop = 110
    frames = np.lib.stride_tricks.sliding_window_view(y, 1024)[::hop]
    fx = np.abs(np.fft.rfft(frames * np.hanning(1024).astype("f"), axis=1))
    flux = np.maximum(0, np.diff(np.log1p(fx * 2), axis=0)).mean(axis=1)
    flux = np.maximum(0, flux - np.median(flux))
    need(flux.max() > 1e-9, "No rhythmic variation. Choose a track with a clear pulse.")
    ac = signal.correlate(flux, flux, mode="full", method="fft")[len(flux) - 1 :] / np.dot(
        flux, flux
    )
    hz = sr / hop
    tempos = np.arange(70, 181, 0.1)
    lags = 60 * hz / tempos
    score = sum(
        weight * np.interp(lags * n, np.arange(len(ac)), ac, right=0.0)
        for n, weight in [(1, 1), (2, 0.56), (3, 0.32), (4, 0.22)]
    )
    candidates = []
    for k in np.argsort(-score):
        bpm = round(float(tempos[k]), 1)
        if any(abs(bpm - c["bpm"]) < 4 for c in candidates):
            continue
        candidates.append(dict(bpm=bpm, strength=round(float(score[k]), 3)))
        if len(candidates) == 4:
            break
    bpm = candidates[0]["bpm"]
    z = (np.arange(len(flux)) + 0.5) / hz + 512 / sr
    # refine using onset phase coherence near the best pulse rate
    trials = np.arange(bpm - 0.8, bpm + 0.81, 0.025)
    strength = [np.dot(flux, np.exp(2j * np.pi * z * t / 60)) for t in trials]
    j = np.argmax(np.abs(strength))
    bpm = round(float(trials[j]), 2)
    phase = round(float(np.angle(strength[j]) / (2 * np.pi) % 1 * 60 / bpm), 4)
    # A transient on sample zero often measures a few ms early. Wrap it to zero.
    if 60 / bpm - phase < 0.015:
        phase = 0.0
    size = 8192
    freq = np.fft.rfftfreq(size, 1 / sr)
    bins = np.where((freq > 43) & (freq < 2300))[0]
    pitch = np.rint(69 + 12 * np.log2(freq[bins] / 440)).astype(int) % 12
    windows = []
    total = np.zeros(12)
    for start in range(0, len(y), int(sr * 8)):
        sec = y[start : start + int(sr * 8)]
        if len(sec) < size:
            break
        slices = np.lib.stride_tricks.sliding_window_view(sec, size)[::2048]
        p = np.abs(np.fft.rfft(slices * np.hanning(size)))[:, bins]
        chroma = np.bincount(pitch, weights=np.mean(p**1.32, axis=0), minlength=12)
        total += chroma / max(1e-6, np.sum(chroma))
        windows.append(
            dict(
                start=round(start / sr, 2),
                rms_db=round(20 * math.log10(rms(sec)), 1),
                pitches=[NOTES[i] for i in np.argsort(-chroma)[:4]],
            )
        )
    return dict(
        seconds=round(len(x) / s, 5),
        bpm=bpm,
        phase_seconds=phase,
        tempo_options=candidates,
        key_options=musical_key(total),
        peak_db=round(20 * math.log10(np.max(np.abs(x))), 2),
        windows=windows,
    )
