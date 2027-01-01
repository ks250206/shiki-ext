"""Replay the battery workflow twice and save the report, study, and build provenance."""

import argparse
import hashlib
import html
import json
import os
import platform
import re
import subprocess
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def run(*cmd):
    return subprocess.check_output(cmd, cwd=root)


def digest(data):
    return hashlib.sha256(data).hexdigest()


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path)
out = parser.parse_args().directory
cmd = ["shiki", "run", "autonomous", "--locked"]
start = time.monotonic()
first = run(*cmd)
elapsed = time.monotonic() - start
if first != run(*cmd):
    raise SystemExit("repeated runs produced different reports")
subprocess.run(
    [sys.executable, "scripts/check_report.py"], input=first, cwd=root, check=True
)
study = html.unescape(re.search(r"<pre>(.*?)</pre>", first.decode(), re.S)[1])
manifest = dict(
    command=cmd,
    platform=platform.platform(),
    cli=run("shiki", "--version").decode().strip(),
    frontend=os.environ.get("SHIKI_FRONTEND", "default"),
    seconds=elapsed,
    repo=run("git", "rev-parse", "HEAD").decode().strip(),
    modified=bool(
        run(
            "git",
            "status",
            "--porcelain",
            "--",
            "autonomous",
            "lab",
            "plot",
            "tune",
            "book",
            "flow",
            "observe",
            "state",
        )
    ),
    lock_sha256=digest((root / "autonomous/shiki.lock").read_bytes()),
    report_sha256=digest(first),
    study_sha256=digest(study.encode()),
)
out.mkdir()
(out / "report.html").write_bytes(first)
(out / "study.json").write_text(study)
(out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
