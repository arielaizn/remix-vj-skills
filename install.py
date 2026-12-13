#!/usr/bin/env python3
"""Install all seven skills together. Use --upgrade to back up a previous installation."""

import argparse
import os
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def install(dest, upgrade=False):
    src = ROOT / "skills"
    names = sorted(p.parent.name for p in src.glob("*/SKILL.md"))
    scripts = src / "remix-vj-studio/scripts"
    if len(names) != 7 or not all((scripts / f).is_file() for f in ["studio.py", "sequence.py"]):
        raise SystemExit("Incomplete distribution. Extract the whole archive first.")
    dest = dest.resolve()
    if dest.is_relative_to(src) or src.is_relative_to(dest):
        raise SystemExit("Use a destination outside the package skills folder.")
    existing = [
        dest / name for name in names if (dest / name).exists() or (dest / name).is_symlink()
    ]
    if existing and not upgrade:
        raise SystemExit(
            "Destination already contains these skills. Use --upgrade for a backup or a fresh --dest.\n"
            + "\n".join(map(str, existing))
        )
    for path in existing:
        if path.is_symlink() or not (path / "SKILL.md").is_file():
            raise SystemExit(f"Cannot safely upgrade {path}. Select a fresh --dest.")
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest, prefix=".remix-stage-") as td:
        stage = Path(td)
        for name in names:
            shutil.copytree(
                src / name,
                stage / name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
            )
        if existing:
            backup = Path(tempfile.mkdtemp(dir=dest.parent, prefix="remix-vj-backup-"))
            print("Backup:", backup)
        moved, installed = [], []
        try:
            for path in existing:
                path.rename(backup / path.name)
                moved.append(path)
            for name in names:
                target = dest / name
                (stage / name).rename(target)
                installed.append(target)
        except OSError:
            for path in installed:
                path.rename(stage / path.name)
            for path in moved:
                (backup / path.name).rename(path)
            raise
    print(*installed, sep="\n")
    print("Start a new Codex session to load the skills.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    p.add_argument("--dest", type=Path, default=home / "skills")
    p.add_argument(
        "--upgrade",
        action="store_true",
        help="back up existing skill folders before replacing them",
    )
    args = p.parse_args()
    install(args.dest.expanduser(), args.upgrade)
