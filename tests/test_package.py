"""Offline integration and invariants. Run with python -m unittest discover -s tests."""

import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "skills/remix-vj-studio/scripts/studio.py"
sys.path.insert(0, str(S.parent))
from media import check
from visual import cues
import numpy as np


class Package(unittest.TestCase):
    def test_metadata(self):
        items = list((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(len(items), 7)
        for f in items:
            meta = yaml.safe_load(f.read_text(encoding="utf8").split("---", 2)[1])
            self.assertEqual(meta["name"], f.parent.name)
            ui = yaml.safe_load((f.parent / "agents/openai.yaml").read_text(encoding="utf8"))[
                "interface"
            ]
            self.assertIn("$" + meta["name"], ui["default_prompt"])
            self.assertTrue(25 <= len(ui["short_description"]) <= 64)

    def test_cue_contract(self):
        curves = [np.linspace(0.05, 0.6, 360)] * 4
        for fps in (24, 30, 60):
            data = cues(12, curves, 120, fps, [[0, 0, 1, 0.9, 1, 0], [8, 3, 2, 1, 0.9, 0]])
            self.assertEqual(data.shape, (12 * fps, 16))
            self.assertTrue(np.isfinite(data).all())
            self.assertEqual(data[4 * fps - 1, 7], 0)
            self.assertEqual(data[4 * fps, 7], 3)
            self.assertEqual(data[4 * fps, 1], 8)
        with self.assertRaises(ValueError):
            cues(12, curves, 120, 30, [[3, 0, 0, 1, 1, 1]])

    def test_upgrade(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            dest = tmp / "skills"
            install = [sys.executable, ROOT / "install.py", "--dest", dest]
            sp.run(install, check=True)
            old = dest / "remix-arrange/SKILL.md"
            old.write_text("custom notes", encoding="utf8")
            other = dest / "unrelated"
            other.touch()
            sp.run([*install, "--upgrade"], check=True)
            (backup,) = tmp.glob("remix-vj-backup-*")
            self.assertEqual((backup / "remix-arrange/SKILL.md").read_text(), "custom notes")
            self.assertEqual(
                old.read_bytes(), (ROOT / "skills/remix-arrange/SKILL.md").read_bytes()
            )
            self.assertTrue(other.exists())
            self.assertEqual(len(list(backup.glob("*/SKILL.md"))), 7)

    def test_installed_demo(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            install = [sys.executable, str(ROOT / "install.py"), "--dest", str(tmp / "installed")]
            sp.run(install, check=True)
            self.assertNotEqual(sp.run(install, capture_output=True).returncode, 0)
            cli = tmp / "installed" / S.relative_to(ROOT / "skills")
            out = tmp / "מוזיקה בדיקה"
            sp.run(
                [
                    sys.executable,
                    str(cli),
                    "demo",
                    str(out),
                    "--height",
                    "270",
                    "--fps",
                    "15",
                    "--mb",
                    ".6",
                    "--backend",
                    "cpu",
                    "--title",
                    "בדיקה <clip>",
                ],
                check=True,
                cwd=tmp,
            )
            report = json.loads((out / "exports/qa.json").read_text())
            self.assertLess(report["compact"]["bytes"], 600000)
            self.assertEqual(report["full"]["height"], 270)
            self.assertLess(abs(report["full"]["seconds"] - 8), 0.07)
            for k in ["compact", "full", "128", "320"]:
                self.assertTrue(max(map(abs, report[k]["offset_ms"])) <= 20)
            page = (out / "exports/listen.html").read_text(encoding="utf8")
            self.assertIn("data:audio/mpeg;base64,", page)
            self.assertIn("data:image/jpeg;base64,", page)
            self.assertIn("&lt;clip&gt;", page)
            self.assertNotIn("@@", page)
            stats = json.loads((out / "project/a.analysis.json").read_text())
            self.assertAlmostEqual(stats["bpm"], 120, delta=1)
            with self.assertRaises(ValueError):
                check(out / "exports/share.mp4", mb=0.01)


if __name__ == "__main__":
    unittest.main()
