"""Exercise process-backed workers and the sbatch stdin protocol without submitting any job."""

import json
import subprocess
import tempfile
from pathlib import Path

app = Path(__file__).resolve().parents[1] / "tune/examples/workers"
with tempfile.TemporaryDirectory(dir=app.parent) as d:
    work = Path(d)
    policy = work / "policy.json"
    workers = [work / "first", work / "second"]
    for i, worker in enumerate(workers):
        worker.write_text(
            f"#!/usr/bin/python3\nx=float(input())\nprint({i}+(x-0.42)**2)\n"
        )
        worker.chmod(0o700)
    sbatch = work / "sbatch"
    sbatch.write_text("""#!/usr/bin/python3
import sys
assert sys.argv[1:] == ["--parsable"]
text = sys.stdin.read()
assert "#SBATCH --nodes=2" in text and "shiki run tune/examples/workers" in text
print("184;local")
""")
    sbatch.chmod(0o700)
    policy.write_text(
        json.dumps(
            {
                "spawns": [{"argv": [str(w)], "stdin": True} for w in workers]
                + [{"argv": [str(sbatch), "--parsable"], "stdin": True}]
            }
        )
    )
    run = ["shiki", "run", str(app), "--policy", str(policy), "--"]
    result = json.loads(subprocess.check_output(run + workers))
    assert len(result["trials"]) == 12
    assert all(int(t["values"][0]) == i % 2 for i, t in enumerate(result["trials"]))
    assert subprocess.check_output(run + ["--submit", sbatch]).strip() == b"184"
