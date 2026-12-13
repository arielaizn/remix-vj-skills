"""Offline checks for intake order, stems and the rendered waveform."""

import json
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills/remix-vj-studio/scripts/studio.py"
sys.path.insert(0, str(CLI.parent))
from arrange import init, mix, separate
from media import SR, save
from sequence import entries, ordered_sketch, entry_scenes, sync_chapters, track_id


def sketch(count, stems=False):
    plan = dict(
        bpm=120, sources={track_id(i): dict(usable=20) for i in range(count)}, clips=[], chapters=[]
    )
    ordered_sketch(plan, stems)
    return plan


class OrderedRemix(unittest.TestCase):
    def test_ids_and_long_sets(self):
        plan = sketch(28)
        timeline = entries(plan)
        self.assertEqual([e["source"] for e in timeline[-4:]], ["y", "z", "aa", "ab"])
        self.assertEqual(len(set(plan["source_order"])), 28)
        long = sketch(150)
        self.assertLessEqual(long["beats"] * 60 / long["bpm"], 900)
        self.assertEqual(len(entries(long)), 150)

    def test_invalid_inputs_before_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid"
            for kw in (
                {"shift": [1, 2]},
                {"offsets": [0] * 4},
                {"source_bpms": [110, 120]},
                {"profile": "water-fire"},
            ):
                with self.subTest(options=kw), self.assertRaises(ValueError):
                    init(path, ["one", "two", "three"], **kw)
            with self.assertRaises(ValueError):
                init(path, ["one"])
            self.assertFalse(path.exists())

    def test_preserve_order_after_edit(self):
        plan = sketch(3, True)
        # A return of the first hook after C and a pickup of B are both legitimate.
        plan["clips"].append(dict(source="a.vocals", at=35))
        plan["clips"].reverse()
        plan["sources"] = dict(reversed(plan["sources"].items()))
        plan["clips"].append(dict(source="b.vocals", at=15.5))
        timeline = entries(plan)
        self.assertEqual([e["seconds"] for e in timeline], [0, 7.75, 16])
        sync_chapters(plan, timeline)
        self.assertEqual([c["beat"] for c in plan["chapters"]], [0, 15.5, 32])
        self.assertEqual([s[0] for s in entry_scenes(timeline)], [0, 15.5, 32])
        for key, at in [("c.other", 1), ("c", 15.5), ("d", 2), ("a.bad", 4), ("../x", 3)]:
            with self.subTest(key=key, at=at), self.assertRaises(ValueError):
                entries(dict(plan, clips=plan["clips"] + [dict(source=key, at=at)]))
        with self.assertRaises(ValueError):
            entries(dict(plan, source_order=["a", "b", "b"]))
        with self.assertRaises(ValueError):
            entries(
                dict(plan, clips=[c for c in plan["clips"] if not c["source"].startswith("b.")])
            )
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp)
            plan["clips"].append(dict(source="c.bass", at=0))
            save(job / "plan.json", plan)
            with self.assertRaisesRegex(ValueError, "source order"):
                mix(job, job / "rejected")
            self.assertFalse((job / "rejected").exists())

    def test_stem_separation_list(self):
        with tempfile.TemporaryDirectory() as tmp, patch("arrange.run") as run:
            job = Path(tmp)
            plan = sketch(5, True)
            paths = [job / f"{n}.wav" for n in "abcde"]
            for p in paths:
                p.touch()
            separate(job)
            self.assertEqual(list(run.call_args.args[-5:]), paths)
            run.reset_mock()
            save(job / "plan.json", plan)
            separate(job)
            self.assertEqual(list(run.call_args.args[-5:]), paths)
            self.assertEqual([e["source"] for e in entries(plan)], list("abcde"))
            self.assertTrue(any(c["source"] == "e.vocals" for c in plan["clips"]))

    def test_cli_preserves_input_in_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job, dest = root / "project", root / "bounce"
            # Deliberately non-alphabetical, Unicode and a repeated path.
            paths = [root / n for n in ("z.wav", "ראשון שני.wav", "a.wav")]
            freqs = [660, 330, 550, 660]
            t = np.arange(SR * 7) / SR
            for path, freq in zip(paths, freqs):
                sf.write(path, 0.25 * np.sin(2 * np.pi * freq * t) * (1 - 0.6 * (2 * t % 1)), SR)
            sp.run(
                [
                    sys.executable,
                    CLI,
                    "init",
                    *paths,
                    paths[0],
                    job,
                    "--bpm",
                    "120",
                    "--source-bpms",
                    *["120"] * 4,
                    "--offsets",
                    "0",
                    "0.01",
                    "0.02",
                    "0.03",
                    "--shift",
                    *["0"] * 4,
                ],
                check=True,
                cwd=root,
            )
            plan = json.loads((job / "plan.json").read_text())
            self.assertEqual(plan["source_order"], list("abcd"))
            self.assertEqual([v["offset"] for v in plan["sources"].values()], [0, 0.01, 0.02, 0.03])
            self.assertEqual(len(list(job.glob("*.analysis.json"))), 4)
            sp.run([sys.executable, CLI, "mix", job, dest], check=True, cwd=root)
            timeline = json.loads((dest / "entries.json").read_text())
            self.assertEqual(len(timeline), len(freqs))
            y, rate = sf.read(dest / "remix.wav")
            for cue, expected in zip(timeline, freqs):
                start = int((cue["seconds"] + 2.5) * rate)
                section = y[start : start + rate, 0]
                dominant = np.argmax(abs(np.fft.rfft(section * np.hanning(len(section)))))
                self.assertEqual(dominant, expected)

    def test_demo_three_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "demo"
            sp.run(
                [
                    sys.executable,
                    CLI,
                    "demo",
                    project,
                    "--tracks",
                    "3",
                    "--backend",
                    "cpu",
                    "--height",
                    "144",
                    "--fps",
                    "10",
                    "--mb",
                    "1.3",
                ],
                check=True,
            )
            exports = project / "exports"
            qa = json.loads((exports / "qa.json").read_text())
            self.assertEqual([x["seconds"] for x in qa["entries"]], [0, 8, 16])
            self.assertLess(qa["compact"]["bytes"], 1_300_000)
            self.assertEqual(qa["full"]["seconds"], 24)
            self.assertEqual(
                [r[0] for r in json.loads((exports / "scenes.json").read_text())], [0, 16, 32]
            )
            page = (exports / "listen.html").read_text(encoding="utf8")
            chapters, _ = json.JSONDecoder().raw_decode(page.split("const C=", 1)[1])
            self.assertEqual([ch["t"] for ch in chapters], [0, 8, 16])


if __name__ == "__main__":
    unittest.main()
