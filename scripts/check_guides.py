"""Run guide samples with only the packages their imports require."""
from pathlib import Path
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
# Libraries outside this repository, at the revision that our own package uses.
external = {"michi": re.search(r"^michi = .*$", (root / "observe_michi/shiki.toml").read_text(), re.M)[0]}
seen = set()
pages = sorted((root / "docs/src/content/docs").glob("**/guide/*.md")) + sorted((root / "docs/src/content/docs").glob("**/reference/**/*.md"))
for guide in pages:
    text = guide.read_text()
    for source, output in re.findall(
        r"```shiki[^\n]*\n(.*?)```(?:\s*```sh\n.*?```)?(?:\s*```text[^\n]*\n(.*?)```)?",
        text, re.S
    ):
        if "fn main(" not in source:
            continue
        if (source, output) in seen:
            continue
        seen.add((source, output))
        packages = sorted(set(re.findall(r"^import (\w+)", source, re.M)) - {"std"})
        with tempfile.TemporaryDirectory(dir=root) as folder:
            app = Path(folder)
            (app / "src").mkdir()
            (app / "src/main.shiki").write_text(source)
            manifest = '[package]\nname = "sample"\nversion = "0.1.0"\nedition = "2026"\n\n[dependencies]\n'
            for package in packages:
                manifest += external.get(package, f'{package} = {{ path = "../{package}" }}') + "\n"
            (app / "shiki.toml").write_text(manifest)
            if external.keys() & set(packages):
                subprocess.check_output(["shiki", "lock"], cwd=app)
            result = subprocess.check_output(["shiki", "run"], cwd=app, text=True)
            print(guide.name, packages, result[:36])
            if output and result.strip() != output.strip():
                raise ValueError(f"{guide}: expected {output!r}, got {result!r}")
