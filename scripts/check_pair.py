"""Compare the locked battery report to the same program with a local Zairyo checkout."""

from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
source = root / "autonomous"
zairyo = Path(sys.argv[1]).resolve()
if not (zairyo / "shiki.toml").is_file():
    raise SystemExit(f"Missing package {zairyo}")
with tempfile.TemporaryDirectory(dir=root) as directory:
    candidate = Path(directory)
    shutil.copytree(source / "src", candidate / "src")
    manifest = (source / "shiki.toml").read_text()
    (candidate / "shiki.toml").write_text(
        manifest + f"zairyo = {{ path = {json.dumps(str(zairyo))} }}\n"
    )
    subprocess.run(["shiki", "lock", str(candidate)], check=True)
    locked = subprocess.check_output(["shiki", "run", str(source), "--locked"])
    local = subprocess.check_output(["shiki", "run", str(candidate), "--locked"])
    if local != locked:
        raise SystemExit("Local Zairyo and locked version produced different reports")
    print("Identical HTML with locked and local Zairyo")
