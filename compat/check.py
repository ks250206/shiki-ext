"""Execute the public compatibility package under an exact process policy."""

import json
from pathlib import Path
import subprocess
import tempfile

folder = Path(__file__).resolve().parent
kernel = folder / "kernel/_build/native/debug/build/shiki_ext_kernel.exe"
assert kernel.is_file(), "Build the native kernel first"
policy = {
    "spawns": [{"argv": [str(kernel)], "stdin": True}],
    "timeout_ms": 20000,
    "receive_limit": 524288,
}
with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
    app = Path(tmp)
    (app / "src").mkdir()
    (app / "shiki.toml").write_text(
        '[package]\nname = "integration"\nversion = "0.1.0"\nedition = "2026"\n[dependencies]\ncompat = { path = "../compat" }\n'
    )
    (app / "src/main.shiki").write_text(
        (folder / "integration.shiki")
        .read_text()
        .replace('"KERNEL_PATH"', json.dumps(str(kernel)))
    )
    (app / "policy.json").write_text(json.dumps(policy))
    subprocess.run(["shiki", "run", "--policy", "policy.json"], cwd=app, check=True)
