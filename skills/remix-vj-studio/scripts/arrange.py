"""Beat-grid project format, optional stem separation and editable clip mixer."""

from media import *
from analyze import analyze, rms
import sys
import engine as synth
from scipy.ndimage import maximum_filter1d, uniform_filter1d


def separate(job):
    # Pass a separate interpreter when the audio model needs a different Python.
    py = os.environ.get("DEMUCS_PYTHON", sys.executable)
    run(
        py,
        "-m",
        "demucs",
        "-n",
        "htdemucs",
        "--float32",
        "--shifts",
        "1",
        "--overlap",
        "0.3",
        "-d",
        os.getenv("DEMUCS_DEVICE", "cpu"),
        "-o",
        job / "separated",
        job / "a.wav",
        job / "b.wav",
    )


def init(
    job,
    sources,
    bpm=128,
    source_bpms=None,
    offsets=None,
    shift=(0, 0),
    stems=False,
    profile="custom",
):
    need(50 <= bpm <= 240, "Target tempo outside 50–240 BPM")
    job.mkdir(parents=True, exist_ok=False)
    settings = {}
    if profile == "water-fire":
        bpm = 132
        source_bpms = (118, 140)
        offsets = (0.176, 0.003)
        shift = (-2, 2)
        stems = True
    for i, n in enumerate("ab"):
        path = job / (n + ".wav")
        prepare(sources[i], path)
        r = analyze(path)
        save(job / (n + ".analysis.json"), r)
        if profile == "water-fire":
            need(
                abs(r["seconds"] - (192.377 if i == 0 else 160.206)) < 0.55,
                "This preset needs the matching recordings in A, B order",
            )
        tempo = source_bpms[i] if source_bpms else round(r["bpm"])
        off = offsets[i] if offsets else r["phase_seconds"]
        need(30 <= tempo <= 300 and 0 <= off < r["seconds"], "Invalid source grid")
        settings[n] = dict(
            bpm=tempo,
            offset=off,
            shift=shift[i],
            usable=math.floor((r["seconds"] - off) * tempo / 60),
        )
    if stems:
        separate(job)
    block = min(16, 4 * (min(x["usable"] for x in settings.values()) // 16))
    need(block >= 4 or profile == "water-fire", "Starter needs 16 usable beats per source")
    plan = dict(
        profile=profile,
        bpm=bpm,
        sources=settings,
        beats=block * 4,
        clips=[],
        drums=[],
        bass=[],
        chapters=[],
    )
    if profile == "water-fire":
        plan.update(
            beats=330,
            chapters=[
                dict(beat=i, title=t)
                for i, t in [
                    (0, "מים ואש"),
                    (32, "המים והאש"),
                    (64, "הפזמון מטפס"),
                    (96, "הדרופ הראשון"),
                    (128, "הסולו"),
                    (160, "בוטן, בוטן"),
                    (176, "חצי מהירות"),
                    (216, "הדרופ המלודי"),
                    (272, "שני הקולות"),
                    (304, "הסיום"),
                ]
            ],
        )
    else:
        for i, n in enumerate("abab"):
            at = i * block
            other = "b" if n == "a" else "a"
            if stems:
                for track, role, db in [
                    (n + ".vocals", "vocal", -16),
                    (other + ".other", "music", -20),
                    (other + ".bass", "bass", -19),
                ]:
                    plan["clips"].append(
                        dict(source=track, role=role, start=at, at=at, beats=block, db=db)
                    )
            else:
                plan["clips"].append(
                    dict(source=n, role="music", start=at, at=at, beats=block, db=-17)
                )
            plan["chapters"].append(dict(beat=at, title=f"Section {i+1} · {n.upper()}"))
        plan["drums"] = [dict(at=block, beats=block * 3, db=-7)]
    save(job / "plan.json", plan)
    print(job / "plan.json")
    return plan


def warp(src, dst, ratio, shift, vocal=False, drums=False):
    if drums:
        shift = 0
    if abs(ratio - 1) < 1e-7 and shift == 0:
        shutil.copyfile(src, dst)
        return
    need(shutil.which("rubberband"), "Install the rubberband CLI to change tempo or pitch")
    cmd = ["rubberband", "-q", "-2" if drums else "-3", "-t", ratio, "-p", shift]
    if not drums:
        cmd.append("--centre-focus")
    if vocal:
        cmd.append("-F")
    run(*cmd, src, dst)


def water(job, render):
    need(not (render / "remix.wav").exists(), "Choose an empty mix directory")
    need(
        not render.exists() or not any(render.iterdir()),
        "Use an empty output directory to preserve previous edits",
    )
    render.mkdir(parents=True, exist_ok=True)
    for n, rate, pitch in [("a", 118, -2), ("b", 140, 2)]:
        for part in ["vocals", "other", "drums"]:
            path = job / "separated" / "htdemucs" / n / (part + ".wav")
            warp(
                path,
                render / (n + part[0] + ".wav"),
                rate / 132,
                pitch,
                part == "vocals",
                part == "drums",
            )
    water_score(render)


def water_score(render):
    for module in ["mix", "master", "cues"]:
        run(sys.executable, BASE / "water_fire" / (module + ".py"), cwd=render)


def envelope(y, n=30):
    steps = math.ceil(len(y) / (SR / n))
    frames = np.pad(y, ((0, steps * (SR // n) - len(y)), (0, 0)))
    return np.sqrt(np.mean(frames.reshape(steps, -1) ** 2, axis=1))


def finish(x):
    x = synth.hp(x, 25)
    x = np.tanh(x * 1.13) / 0.89
    peaks = np.max(abs(x), axis=1)
    gain = 0.86 / np.maximum(0.86, maximum_filter1d(peaks, 1541, origin=460))
    return np.clip(x * uniform_filter1d(gain, 529)[:, None], -0.86, 0.86) * 0.89


def mix(job, render):
    plan = json.loads(load(job / "plan.json"))
    if plan.get("profile") == "water-fire":
        return water(job, render)
    need(
        not render.exists() or not any(render.iterdir()),
        "Use an empty output directory to preserve previous edits",
    )
    render.mkdir(parents=True, exist_ok=True)
    need(not (render / "remix.wav").exists(), "Select a new render directory for a new version")
    bpm = plan["bpm"]
    beats = plan["beats"]
    need(
        50 <= bpm <= 240 and 0 < beats * 60 / bpm <= 900,
        "Use a tempo of 50–240 and up to 15 minutes per bounce",
    )
    q = 60 / bpm

    def idx(beat):
        return round(beat * SR * q)

    buses = {n: np.zeros((idx(beats), 2), np.float32) for n in ["music", "vocal", "bass", "drum"]}

    def place(bus, y, b, vol, pan=0):
        need(b >= 0 and b < beats and -1 <= pan <= 1, "Event position or pan out of bounds")
        i = idx(b)
        n = min(len(y), len(buses[bus]) - i)
        if y.ndim == 1:
            y = y[:, None]
        buses[bus][i : i + n] += y[:n] * synth.db(vol) * np.sqrt([1 - pan, 1 + pan])

    with tempfile.TemporaryDirectory(dir=render) as folder:
        ready = {}
        for c in plan["clips"]:
            key = c["source"]
            n, _, stem = key.partition(".")
            need(
                n in ["a", "b"] and stem in ["", "vocals", "drums", "bass", "other"],
                "Unknown source or stem",
            )
            spec = plan["sources"][n]
            ratio = spec["bpm"] / bpm
            need(
                0 < ratio <= 4 and abs(spec["shift"]) <= 24 and spec["offset"] >= 0,
                "Invalid grid or transpose",
            )
            if key not in ready:
                src = (
                    job / "separated" / "htdemucs" / n / (stem + ".wav")
                    if stem
                    else job / (n + ".wav")
                )
                dst = Path(folder) / (key + ".wav")
                warp(src, dst, ratio, spec["shift"], stem == "vocals", stem == "drums")
                ready[key] = dst
            start = round((c["start"] * q + spec["offset"] * ratio) * SR)
            length = idx(c["beats"])
            need(
                start >= 0 and length > 0 and c["at"] + c["beats"] <= beats + 1e-5,
                "Clip outside plan",
            )
            x, s = sf.read(ready[key], start=start, frames=length, dtype="float32", always_2d=True)
            need(
                s == SR and x.shape[1] == 2 and len(x) >= length - 4 and len(x) > 0,
                f"Check duration and sample rate of {key}",
            )
            if c.get("reverse"):
                x = x[::-1]
            if c.get("hp"):
                x = synth.hp(x, c["hp"])
            if c.get("lp"):
                x = synth.lp(x, c["lp"])
            x = synth.env(x, c.get("fade_in", 0.009), c.get("fade_out", 0.034)) / max(0.01, rms(x))
            role = c.get("role", "music")
            place(role, x, c["at"], c["db"], c.get("pan", 0))
            if "echo_db" in c:
                for k in range(1, 4):
                    b = c["at"] + 0.75 * k
                    if b < beats:
                        place(
                            "music",
                            synth.hp(x, 400),
                            b,
                            c["db"] + c["echo_db"] - 6 * (k - 1),
                            0.47 * (-1) ** k,
                        )
    duck = np.ones(idx(beats), dtype="f")
    for part in plan.get("drums", []):
        for j in range(int(part["beats"])):
            b = part["at"] + j
            g = part.get("db", -7)
            place("drum", synth.kick, b, g)
            if j % 2:
                place("drum", synth.clap, b, g - 5)
            if b + 0.5 < beats:
                place("drum", synth.oh, b + 0.5, g - 10, 0.23)
            a = idx(b)
            z = duck[a : a + idx(0.81)]
            z[:] = np.minimum(z, 1 - 0.89 * np.exp(-((np.arange(len(z)) / (0.14 * SR)) ** 2)))
    for event in plan.get("bass", []):
        need(18 <= event["midi"] <= 60 and 0 < event["beats"] <= beats, "Bass note outside bounds")
        y = synth.bass(event["midi"], event["beats"] * q / synth.Q, 1)
        place("bass", y, event["at"], event.get("db", -10))
    for key, depth in [("bass", 1), ("music", 0.47), ("vocal", 0.09)]:
        buses[key] *= 1 - depth + depth * duck[:, None]
    for k, y in buses.items():
        np.save(render / ("mus" if k == "music" else k), envelope(y))
    master = finish(synth.env(sum(buses.values()), 0.008, 0.1))
    need(rms(master) > 0.001 and np.isfinite(master).all(), "Silent or invalid mix")
    sf.write(render / "remix.wav", master, SR, subtype="PCM_24")
    save(render / "plan.json", plan)
