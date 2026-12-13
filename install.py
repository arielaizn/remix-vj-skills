#!/usr/bin/env python3
"""Install the seven sibling skills together. Existing skills are left intact."""

import argparse
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def install(dest):
    sources = sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))
    if len(sources) != 7 or not (ROOT / "skills/remix-vj-studio/scripts/studio.py").is_file():
        raise SystemExit("Incomplete distribution. Extract the whole archive first.")
    targets = [dest / src.name for src in sources]
    conflicts = [str(p) for p in targets if p.exists() or p.is_symlink()]
    if conflicts:
        raise SystemExit(
            "Destination already contains these skills. Use a fresh --dest or back up the existing copies.\n"
            + "\n".join(conflicts)
        )
    dest.mkdir(parents=True, exist_ok=True)
    if dest.resolve().is_relative_to((ROOT / "skills").resolve()):
        raise SystemExit("Use a destination outside the package skills folder.")
    for src, path in zip(sources, targets):
        shutil.copytree(
            src, path, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
        )
        print(path)
    print("Start a new Codex session to load the skills.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    p.add_argument("--dest", type=Path, default=home / "skills")
    install(p.parse_args().dest.expanduser())
