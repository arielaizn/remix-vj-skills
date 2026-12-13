"""I/O, export budgets and full-file checks."""

import re
import contextlib, json, math, os, shutil, subprocess as sp, tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

BASE = Path(__file__).resolve().parent
ASSETS = BASE.parent / "assets"
SR = 44100


def need(ok, message):
    if not ok:
        raise ValueError(message)


def run(*args, **kw):
    return sp.run(list(map(str, args)), check=True, **kw)


def ff(*args, **kw):
    return run(
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror", "-y", *args, **kw
    )


def probe(path):
    return json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]
        )
    )


def load(file):
    return Path(file).read_text(encoding="utf8")


def save(path, data):
    Path(path).write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf8"
    )


@contextlib.contextmanager
def output(path):
    path = Path(path).resolve()
    need(not path.exists(), f"Choose a new output path. Already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".render-", dir=path.parent) as d:
        tmp = Path(d) / path.name
        yield tmp
        need(tmp.stat().st_size > 0, "Empty export")
        need(not path.exists(), f"Destination appeared while rendering: {path}")
        tmp.rename(path)


def prepare(src, dest):
    with output(dest) as target:
        if str(src).startswith(("https://", "http://")):
            run(
                "yt-dlp",
                "--ignore-config",
                "--no-playlist",
                "-f",
                "bestaudio/best",
                "--no-progress",
                "-o",
                target.parent / "source.%(ext)s",
                "--",
                src,
            )
            src = next(target.parent.glob("source.*"))
        else:
            src = Path(src).resolve(strict=True)
        ff(
            "-i",
            src,
            "-map",
            "0:a:0",
            "-map_metadata",
            "-1",
            "-ac",
            "2",
            "-ar",
            SR,
            "-c:a",
            "pcm_f32le",
            target,
        )


def stats(path):
    """Measure decoded audio. Lossy codecs can overshoot the WAV peak."""
    z = run(
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-nostats",
        "-v",
        "info",
        "-i",
        path,
        "-vn",
        "-map",
        "0:a:0",
        "-af",
        "ebur128=peak=true:framelog=verbose",
        "-f",
        "null",
        "-",
        stderr=sp.PIPE,
        text=True,
    )
    peak = re.findall(r"Peak:\s*([+-]?[0-9.]+) dBFS", z.stderr)
    loud = re.findall(r"I:\s*([+-]?[0-9.]+) LUFS", z.stderr)
    need(
        peak and loud, "Unable to measure decoded audio. Check for silence and the ebur128 filter."
    )
    return {"true_peak_dbtp": float(peak[-1]), "integrated_lufs": float(loud[-1])}


def headroom(encoded, source, rate):
    """Only retry audio from the source. Preserve encoded video frames."""
    attenuation = 0.0
    for _ in range(2):
        peak = stats(encoded)["true_peak_dbtp"]
        if peak < 0:
            return
        attenuation += peak + 1.2
        alt = encoded.parent / ("level-" + encoded.name)
        audio_options = ["-af", f"volume=-{attenuation:.2f}dB", "-ac", "2", "-b:a", f"{rate}k"]
        if encoded.suffix.lower() == ".mp3":
            ff(
                "-i",
                source,
                "-i",
                encoded,
                "-map",
                "0:a:0",
                "-map_metadata",
                "1",
                "-ar",
                SR,
                "-c:a",
                "libmp3lame",
                *audio_options,
                alt,
            )
        else:
            ff(
                "-i",
                encoded,
                "-i",
                source,
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                *audio_options,
                "-movflags",
                "+faststart",
                alt,
            )
        alt.replace(encoded)
    need(stats(encoded)["true_peak_dbtp"] < 0, "Reduce master gain before exporting again")


def check(path, reference=None, mb=None, video=False):
    path = Path(path)
    info = probe(path)
    dur = float(info["format"]["duration"])
    tracks = info["streams"]
    a = next((x for x in tracks if x["codec_type"] == "audio"), None)
    v = next(
        (
            x
            for x in tracks
            if x["codec_type"] == "video" and not x.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    size = path.stat().st_size
    need(a is not None and dur > 0, "Missing or empty audio")
    if video:
        need(v is not None, "No video")
    if mb is not None:
        need(0 < size < int(mb * 1_000_000), f"Over {mb} decimal MB")
    report = dict(bytes=size, seconds=dur, codec=a["codec_name"], channels=a["channels"])
    if v:
        report.update(
            video=v["codec_name"], width=v["width"], height=v["height"], fps=v["avg_frame_rate"]
        )
        if "duration" in a and "duration" in v:
            need(abs(float(v["duration"]) - float(a["duration"])) < 0.128, "A/V duration mismatch")
        if "start_time" in v and "start_time" in a:
            need(abs(float(v["start_time"]) - float(a["start_time"])) < 0.08, "A/V start mismatch")
    ff("-i", path, "-map", "0:a:0", "-map", "0:v:0?", "-f", "null", "-")
    if reference:
        length = float(probe(reference)["format"]["duration"])
        need(abs(length - dur) < 0.13, "Duration changed")

        def decode(f):
            y = ff(
                "-i",
                f,
                "-map",
                "0:a:0",
                "-ac",
                "1",
                "-ar",
                12000,
                "-f",
                "f32le",
                "-",
                stdout=sp.PIPE,
            )
            return np.frombuffer(y.stdout, "<f4")

        # Decode the AAC edit list once. Input seeking can discard the priming packet.
        original, encoded = decode(reference), decode(path)
        offsets = []
        for t in np.linspace(0, max(0, length - 2.02), 4):
            i = round(12000 * t)
            x, y = original[i : i + 24000], encoded[i : i + 24000]
            n = min(len(x), len(y))
            if n < 100 or np.std(x[:n]) < 0.0002:
                continue
            cc = signal.correlate(y[:n], x[:n], method="fft")
            delta = int(np.argmax(cc)) - n + 1
            similarity = float(cc.max() / max(1e-9, np.linalg.norm(x[:n]) * np.linalg.norm(y[:n])))
            need(
                abs(delta) <= 240 and similarity > 0.75,
                f"Check audio at {t:.2f}s, lag {delta/12:.1f} ms, similarity {similarity:.2f}",
            )
            offsets.append(round(delta / 12, 2))
        need(offsets, "No audible reference samples")
        report["offset_ms"] = offsets
    report.update(stats(path))
    return report


def mp3(src, out, k=128, title=None):
    need(32 <= k <= 320, "MP3 bitrate must be 32–320 kbps")
    with output(out) as target:
        tags = ["-metadata", "title=" + title] if title else []
        ff(
            "-i",
            src,
            "-map",
            "0:a:0",
            "-map_metadata",
            "-1",
            "-c:a",
            "libmp3lame",
            "-ac",
            "2",
            "-ar",
            SR,
            "-b:a",
            str(k) + "k",
            "-id3v2_version",
            "3",
            *tags,
            "-f",
            "mp3",
            target,
        )
        headroom(target, src, k)
        return check(target, src)


def compact(video, out, mb=30.0, audio=None, height=720, fps=30):
    """Two-pass H.264, decimal MB. Retry a bounded number of times on actual file size."""
    need(
        mb > 0 and math.isfinite(mb) and height >= 144 and 1 <= fps <= 120,
        "Invalid cap, height or frame rate",
    )
    meta = probe(video)
    v = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
    need(v, "Source has no video")
    dur = float(v.get("duration", meta["format"]["duration"]))
    need(dur > 0, "Zero duration")
    target = int(mb * 1_000_000)
    reserve = max(32000, math.ceil(1100 * dur * max(1, fps / 30)))
    kbps = (target * 0.988 - reserve) * 8 / (1000 * dur)
    ak = 128 if kbps > 670 else 96 if kbps > 360 else 64
    vk = int(kbps - ak)
    need(vk >= 95, "Cap too small for this duration. Increase --mb or shorten the edit.")
    if audio:
        need(
            abs(float(probe(audio)["format"]["duration"]) - dur) < 0.12,
            "External audio has a different length",
        )
    height = min(height, v["height"], 360 if vk < 430 else 540 if vk < 900 else height) // 2 * 2
    rate = v.get("avg_frame_rate", "0/1").split("/")
    orig = float(rate[0]) / max(1, float(rate[1]))
    fps = min(float(fps), orig or fps)
    with output(out) as tmp:
        for attempt in range(3):
            codec = [
                "-map",
                "0:v:0",
                "-vf",
                f"fps={fps:.8f},scale=-2:{height}:flags=lanczos,format=yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-profile:v",
                "high",
                "-b:v",
                f"{vk}k",
                "-g",
                round(3 * fps),
                "-passlogfile",
                tmp.parent / "rate",
            ]
            print(f"Pass pair {attempt+1} • {vk}k video • {ak}k audio", flush=True)
            ff("-i", video, *codec, "-pass", "1", "-an", "-f", "null", os.devnull)
            aux = ["-i", audio] if audio else []
            ff(
                "-i",
                video,
                *aux,
                *codec,
                "-pass",
                "2",
                "-map",
                "1:a:0" if audio else "0:a:0",
                "-map_metadata",
                "-1",
                "-c:a",
                "aac",
                "-ac",
                "2",
                "-b:a",
                f"{ak}k",
                "-movflags",
                "+faststart",
                "-f",
                "mp4",
                tmp,
            )
            headroom(tmp, audio or video, ak)
            size = tmp.stat().st_size
            if size < target:
                return check(tmp, audio or video, mb, True)
            vk = int(vk * target / size * 0.95)
            need(vk >= 80, "Budget exhausted")
        raise ValueError("Size still above cap after three attempts")
