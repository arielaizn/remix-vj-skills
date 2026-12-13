"""Render custom cues with Metal or a portable reduced-resolution NumPy fallback."""

from media import *
from arrange import envelope
from scipy.ndimage import gaussian_filter1d
import sys, base64


def tracks(audio, work, buses=None):
    wav = work / "monitor.wav"
    prepare(audio, wav)
    x, s = sf.read(wav, dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    curves = []
    for name, lo, hi in [
        ("drum", 2000, 10500),
        ("bass", 37, 148),
        ("vocal", 240, 2900),
        ("mus", 130, 8800),
    ]:
        src = Path(buses) / (name + ".npy") if buses else None
        if src and src.exists():
            y = np.load(src, allow_pickle=False)
            need(
                y.ndim == 1 and abs(len(y) / 30 - len(x) / s) < 0.09 and np.isfinite(y).all(),
                "Wrong envelope length or values",
            )
        else:
            sig = signal.sosfilt(
                signal.butter(3, (lo, hi), fs=s, btype="bandpass", output="sos"), x
            )
            y = envelope(sig[:, None])
        curves.append(y)
    return len(x) / s, curves


def cues(duration, curves, bpm, fps, sequence=None, offset=0):
    need(30 <= bpm <= 300 and 0 <= offset < duration, "Invalid visual grid")
    t = np.arange(math.ceil(duration * fps - 1e-6)) / fps
    b = (t - offset) * bpm / 60
    dr, bs, v, m = [
        np.minimum(1.3, np.interp(t, np.arange(len(x)) / 30, x / max(1e-6, np.percentile(x, 97))))
        for x in curves
    ]
    dr, bs, v, m = [
        gaussian_filter1d(x, s * fps / 30) for x, s in zip([dr, bs, v, m], [0.75, 0.97, 1.85, 2.18])
    ]
    beat = np.maximum(0, b)
    k = np.where(b >= 0, np.exp(-4.5 * np.mod(beat, 1)) * (0.1 + 0.49 * dr + 0.46 * bs), 0)
    k = gaussian_filter1d(k, 0.018 * fps)
    span = (duration - offset) * bpm / 60
    step = 4 if span < 32 else 8 if span < 90 else 16
    if sequence is None:
        sequence = [
            (
                i * step,
                [0, 2, 4, 1, 3, 5][i % 6],
                [0, 1, 3, 2, 4][i % 5],
                0.84 if i % 2 == 0 else 1.24,
                1.2 if i % 2 == 0 else 0.93,
                i % 3,
            )
            for i in range(math.ceil(span / step))
        ]
    need(sequence and sequence[0][0] == 0, "First scene must start on beat zero")
    scene, grad, u, zoom, var, hit = np.zeros((6, len(t)))
    for i, (start, w, g, za, zb, r) in enumerate(sequence):
        end = sequence[i + 1][0] if i + 1 < len(sequence) else span
        need(
            0 <= start < end <= span and w in range(6) and g in range(5) and min(za, zb) > 0,
            "Invalid scene or order",
        )
        sel = (beat >= start) & (beat < end)
        h = (beat[sel] - start) / (end - start)
        scene[sel] = w
        grad[sel] = g
        var[sel] = r
        u[sel] = h
        zoom[sel] = za + (zb - za) * h * h * (3 - 2 * h)
        if i:
            hit[sel] = np.exp(-2.4 * (beat[sel] - start)) * 0.76
    drive = np.cumsum(0.68 + 0.22 * bs + 0.29 * dr) / fps
    amp = np.minimum(1, np.clip(duration - t, 0, 1)) * (0.68 + 0.32 * np.minimum(t * 2, 1))
    return np.stack(
        [t, b, k, bs, v, dr, m, scene, u, grad, zoom, var, hit, drive, amp, np.arange(len(t))],
        axis=1,
    ).astype("<f4")


def portable(data, stream):
    # Intentionally inexpensive for CPU-only machines.
    x, y = np.meshgrid(
        np.linspace(-0.89, 0.89, 480, dtype="f"), np.linspace(-0.5, 0.5, 270, dtype="f")
    )
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    for t, b, k, bs, v, dr, m, scene, u, grade, z, mode, hit, d, amp, frame in data:
        radius = r / (z * (1 + 0.067 * k))
        swirl = np.sin((scene + 3) * a + d * 1.53 + 0.72 * np.cos(5 * a - d))
        x = radius - 0.27 - 0.052 * swirl - 0.02 * v
        halos = 1 / (1 + np.square((x + 0.065 * np.sin(6 * radius - 3 * d)) / 0.012))
        w = 1 / (1 + np.square(np.sin((12 + 2 * scene) * x - t * 1.3) / 0.09))
        sparks = np.power(0.5 + 0.5 * np.cos(12 * a + 4 * d + 4 * radius), 8)
        tone = 0.52 + 0.48 * np.sin(3 * a + grade + d * 0.26)
        rgb = np.stack([0.13 + tone, 0.34 + 0.4 * swirl, 0.11 + 1 - tone], axis=-1)
        luma = (
            0.024
            + halos * (0.6 + 0.45 * v)
            + w * (0.26 + sparks * 0.54)
            + 0.073 * np.exp(-np.abs(x) * 7)
            + 0.08 * hit
        ) / (1.1 + 1.7 * r * r)
        stream.write(
            (np.sqrt(np.clip(luma[:, :, None] * rgb, 0, 1)) * amp * 255).astype("u1").tobytes()
        )


def render(
    audio,
    out,
    bpm,
    backend="auto",
    height=720,
    fps=30,
    buses=None,
    sequence=None,
    score=None,
    offset=0,
):
    need(
        fps in range(1, 121) and height % 2 == 0 and 144 <= height <= 2160,
        "Choose an even height between 144 and 2160 and 1–120 fps",
    )
    w = 2 * round(height * 8 / 9)
    if backend == "auto":
        backend = "metal" if sys.platform == "darwin" and shutil.which("swiftc") else "cpu"
    with output(out) as tmp:
        root = tmp.parent
        sec, curves = tracks(audio, root, buses)
        if score:
            need(fps == 60 and abs(sec - 150) < 0.02, "Water & Fire score needs 150 s and 60 fps")
            data = np.fromfile(score, "<f4").reshape(-1, 16)
            need(len(data) == 9000, "Expected 9000 cue records")
        else:
            data = cues(sec, curves, bpm, fps, sequence, offset)
        print("Render", backend, len(data), "frames", flush=True)
        gpu = backend == "metal"
        if gpu:
            data.tofile(root / "show.bin")
            shutil.copyfile(ASSETS / "world.metal", root / "world.metal")
            run("swiftc", "-O", ASSETS / "screen.swift", "-o", root / "screen")
        encoder = (
            ["-c:v", "h264_videotoolbox", "-b:v", "18M" if height >= 1080 else "8M"]
            if gpu
            else ["-c:v", "libx264", "-preset", "fast", "-crf", "17"]
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgra" if gpu else "rgb24",
            "-s",
            f"{w}x{height}" if gpu else "480x270",
            "-r",
            str(fps),
            "-i",
            "-",
            "-i",
            str(audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            f"scale={w}:{height}:out_color_matrix=bt709:out_range=tv,format="
            + ("nv12" if gpu else "yuv420p"),
            *encoder,
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-g",
            str(fps * 2),
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-movflags",
            "+faststart",
            "-f",
            "mp4",
            str(tmp),
        ]
        with sp.Popen(cmd, stdin=sp.PIPE) as enc:
            try:
                if gpu:
                    run(root / "screen", w, height, "show.bin", stdout=enc.stdin, cwd=root)
                else:
                    portable(data, enc.stdin)
            finally:
                enc.stdin.close()
            need(enc.wait() == 0, "Video encode failed")
        headroom(tmp, audio, 256)
        return check(tmp, audio, video=True)


def listening(audio, video, out, plan, title):
    """Embed the listening copy and cue thumbnails. All text is local and escaped."""
    import html

    with output(out) as tmp:
        root = tmp.parent
        sec, curves = tracks(audio, root)
        x, s = sf.read(root / "monitor.wav", dtype="float32")
        wave = np.sqrt(np.mean(x[: len(x) // 360 * 360].reshape(360, -1) ** 2, axis=1))
        wave = np.minimum(1, wave / max(1e-8, np.percentile(wave, 99)))
        mp3(audio, root / "listen.mp3")
        bpm = plan["bpm"]
        chapters = []
        for ch in plan["chapters"]:
            t = ch["beat"] * 60 / bpm
            need(
                0 <= t < sec and (not chapters or t > chapters[-1]["t"]),
                "Check chapter order and duration",
            )
            jpeg = ff(
                "-ss",
                max(0, min(sec - 0.16, t + 0.45)),
                "-i",
                video,
                "-frames:v",
                "1",
                "-vf",
                "scale=640:-2",
                "-c:v",
                "mjpeg",
                "-q:v",
                "3",
                "-f",
                "image2pipe",
                "-",
                stdout=sp.PIPE,
            ).stdout
            need(jpeg, "Could not extract preview")
            chapters.append(
                dict(
                    t=t,
                    dt=f"{int(t)//60}:{int(t)%60:02d}",
                    title=ch["title"],
                    body=ch.get("body", ""),
                    pic="data:image/jpeg;base64," + base64.b64encode(jpeg).decode(),
                )
            )
        need(chapters and chapters[0]["t"] == 0, "Add a chapter at beat 0")
        page = load(ASSETS / "map.html")
        page = page.replace(
            "@@AUDIO@@", base64.b64encode((root / "listen.mp3").read_bytes()).decode()
        ).replace("@@WAVE@@", json.dumps(np.rint(wave * 88 + 3).astype(int).tolist()))
        page = (
            page.replace("@@DURATION@@", str(sec))
            .replace("@@TIME@@", f"{int(sec)//60}:{int(sec)%60:02d}")
            .replace("@@BPM@@", str(float(bpm)))
            .replace("@@TITLE@@", html.escape(title))
        )
        page = page.replace(
            "@@CHAPTERS@@", json.dumps(chapters, ensure_ascii=True).replace("<", r"\u003c")
        )
        tmp.write_text(page, encoding="utf8")
