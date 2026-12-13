#!/usr/bin/env python3
"""End-to-end remix production and focused media commands."""

import argparse
from arrange import init, mix, water_score, separate
from visual import *
from analyze import analyze
from engine import synth, kick, clap
from sequence import track_id, entry_scenes


def fixture(path, melody):
    s = SR
    n = 20
    y = np.zeros((s * n // 2, 2), "f")
    for j in range(n):
        start = j * s // 2
        tone = synth(melody[j % len(melody)], 0.97, "pluck") * 0.18
        y[start : start + len(tone)] += tone
        hit = kick if j % 2 == 0 else clap
        y[start : start + len(hit)] += hit[:, None] * 0.38
    sf.write(path, y, s)


def demo(job, tracks=2):
    need(tracks >= 2, "Use at least two demo tracks")
    job.mkdir(parents=True, exist_ok=False)
    if tracks > 2:
        paths = []
        for i in range(tracks):
            paths.append(job / f"song-{track_id(i)}.wav")
            fixture(paths[-1], [57 + i % 12, 62 + i % 12, 65 + i % 12, 69 + i % 12])
        init(job / "project", paths, 120, [120] * tracks, [0] * tracks)
        return
    a, b = job / "keys.wav", job / "reply.wav"
    fixture(a, [62, 65, 69, 72])
    fixture(b, [74, 69, 67, 65])
    plan = init(job / "project", [a, b], 120, [120, 120], [0, 0])
    plan["clips"] += [
        dict(source="a", role="music", start=4, at=4, beats=4, db=-24, echo_db=-14, pan=0.4),
        dict(source="b", role="music", start=8, at=8, beats=4, db=-22, pan=-0.3),
    ]
    plan["bass"] = [dict(at=j + 0.42, midi=38, beats=0.52, db=-11) for j in range(4, 16)]
    for i, c in enumerate(plan["chapters"]):
        c.update(
            title=["פריטות", "התשובה", "שתי מנגינות", "סיום"][i],
            body="קטע הדגמה מקורי שנוצר בסינתזה מקומית.",
        )
    save(job / "project" / "plan.json", plan)


def pipeline(job, dest, backend, mb, height, fps, title):
    plan = json.loads(load(job / "plan.json"))
    special = plan.get("profile") == "water-fire"
    if special:
        fps = 60
        need(
            plan["bpm"] == 132 and plan["beats"] == 330, "Water & Fire uses the fixed 132 BPM score"
        )
    mix(job, dest)
    wav = dest / "remix.wav"
    video = dest / "vj.mp4"
    reports = {"wav": check(wav)}
    scenes = plan.get("scenes")
    if not special:
        plan = json.loads(load(dest / "plan.json"))
        reports["entries"] = json.loads(load(dest / "entries.json"))
        if scenes is None and "source_order" in plan:
            scenes = entry_scenes(reports["entries"])
            save(dest / "scenes.json", scenes)
    for k in [128, 320]:
        reports[str(k)] = mp3(wav, dest / f"remix-{k}.mp3", k, title)
    reports["full"] = render(
        wav,
        video,
        plan["bpm"],
        backend,
        height,
        fps,
        dest,
        scenes,
        dest / "show.bin" if special else None,
    )
    if mb:
        reports["compact"] = compact(video, dest / "share.mp4", mb, wav)
    listening(wav, video, dest / "listen.html", plan, title)
    save(dest / "qa.json", reports)
    print(json.dumps(reports, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="task", required=True)

    def command(name, summary, *params):
        s = sub.add_parser(name, help=summary)
        for param in params:
            s.add_argument(param, type=str if param == "source" else Path)
        return s

    def screen(s):
        s.add_argument("--backend", choices=["auto", "cpu", "metal"], default="auto")
        s.add_argument("--height", default=720, type=int)
        s.add_argument("--fps", default=30, type=int)

    def budget(s, v):
        s.add_argument("--mb", type=float, default=v, help="strict decimal MB ceiling")

    command("doctor", "Show detected tools")
    command("analyze", "Read a file or media URL and write JSON", "source", "out")
    command("ingest", "Convert a file or media URL to stereo WAV", "source", "out")
    s = command("init", "Prepare two or more songs in the supplied order")
    s.add_argument(
        "sources", nargs="+", metavar="SOURCE", help="files or individual URLs, in order"
    )
    s.add_argument("job", type=Path, help="new project directory after the last source")
    s.add_argument("--profile", choices=["custom", "water-fire"], default="custom")
    s.add_argument("--stems", action="store_true")
    s.add_argument("--bpm", type=float, default=128)
    s.add_argument("--source-bpms", nargs="+", type=float)
    s.add_argument("--offsets", nargs="+", type=float)
    s.add_argument("--shift", nargs="+", type=float)
    command("separate", "Separate stems for an initialized job", "job")
    command("mix", "Produce stereo WAV and per-bus envelopes", "job", "out")
    s = command("mp3", "Encode and verify stereo MP3", "audio", "out")
    s.add_argument("--kbps", type=int, default=128)
    s = command("video", "Generate an audio-reactive VJ", "audio", "out")
    s.add_argument("--bpm", required=True, type=float)
    s.add_argument("--offset", default=0.0, type=float)
    s.add_argument("--buses", type=Path)
    s.add_argument("--scenes", type=Path)
    screen(s)
    s = command("compact", "Encode a size-limited MP4", "video", "out")
    budget(s, 30)
    s.add_argument("--audio", type=Path)
    s = command("check", "Full decode, optional budget and synchronization checks", "file")
    s.add_argument("--reference", type=Path)
    budget(s, None)
    s = command("map", "Create an offline Hebrew listening map", "audio", "video", "plan", "out")
    s.add_argument("--title", default="Remix")
    for name in ("run", "demo"):
        s = command(
            name,
            (
                "Mix and export a project"
                if name == "run"
                else "Run offline with synthesized tracks"
            ),
            *(["job", "out"] if name == "run" else ["out"]),
        )
        if name == "demo":
            s.add_argument("--tracks", type=int, default=2)
        screen(s)
        budget(s, 30 if name == "run" else None)
        s.add_argument("--title", default="Remix")
    a = p.parse_args()
    op = a.task
    if op == "doctor":
        print(
            json.dumps(
                {
                    name: shutil.which(name)
                    for name in ["ffmpeg", "ffprobe", "yt-dlp", "rubberband", "swiftc"]
                },
                indent=2,
            )
        )
        print("Demucs interpreter:", os.environ.get("DEMUCS_PYTHON", sys.executable))
        need(all(shutil.which(n) for n in ["ffmpeg", "ffprobe"]), "Install FFmpeg and FFprobe")
    elif op == "analyze":
        with tempfile.TemporaryDirectory() as tmp, output(a.out) as dest:
            path = Path(tmp) / "track.wav"
            prepare(a.source, path)
            save(dest, analyze(path))
    elif op == "ingest":
        prepare(a.source, a.out)
    elif op == "init":
        init(a.job, a.sources, a.bpm, a.source_bpms, a.offsets, a.shift, a.stems, a.profile)
    elif op == "separate":
        need(not (a.job / "separated").exists(), "Stem folder exists. Use a new job.")
        separate(a.job)
    elif op == "mix":
        mix(a.job, a.out)
    elif op == "mp3":
        print(mp3(a.audio, a.out, a.kbps))
    elif op == "video":
        print(
            render(
                a.audio,
                a.out,
                a.bpm,
                a.backend,
                a.height,
                a.fps,
                a.buses,
                json.loads(load(a.scenes)) if a.scenes else None,
                offset=a.offset,
            )
        )
    elif op == "compact":
        print(compact(a.video, a.out, a.mb, a.audio))
    elif op == "check":
        print(check(a.file, a.reference, a.mb))
    elif op == "map":
        listening(a.audio, a.video, a.out, json.loads(load(a.plan)), a.title)
    else:
        if op == "demo":
            demo(a.out, a.tracks)
            if a.mb is None:
                a.mb = 1.5 if a.tracks == 2 else 0.6 * a.tracks
            a.job = a.out / "project"
            a.out = a.out / "exports"
        pipeline(a.job, a.out, a.backend, a.mb, a.height, a.fps, a.title)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sp.CalledProcessError) as exc:
        raise SystemExit(str(exc))
