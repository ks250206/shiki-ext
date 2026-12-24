"""Run guide samples with only the packages their imports require."""
from pathlib import Path
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
seen = set()
pages = sorted((root / "docs/src/content/docs").glob("**/guide/*.md")) + sorted((root / "docs/src/content/docs").glob("**/reference/*.md"))
for guide in pages:
    is_ref = guide.parent.name == "reference"
    text = guide.read_text()
    for source, output in re.findall(
        r"```shiki[^\n]*\n(.*?)```(?:\s*```sh\n.*?```)?(?:\s*```text[^\n]*\n(.*?)```)?",
        text, re.S
    ):
        if is_ref and "fn main(" not in source:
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
                manifest += f'{package} = {{ path = "../{package}" }}\n'
            (app / "shiki.toml").write_text(manifest)
            result = subprocess.check_output(["shiki", "run"], cwd=app, text=True)
            print(guide.name, packages, result[:36])
            if output and result.strip() != output.strip():
                raise ValueError(f"{guide}: expected {output!r}, got {result!r}")
            if "view.render_crystal_structure_svg(" in source:
                if (root / "docs/public/ellipsoid.svg").read_text().strip() != result.strip():
                    raise ValueError(f"{guide}: update ellipsoid.svg from the thermal ellipsoid example")
            if "plots.render_rsm_svg(" in source:
                if (root / "docs/public/rsm.svg").read_text().strip() != result.strip():
                    raise ValueError(f"{guide}: update rsm.svg from the RSM example")
            if "surface.render_afm_svg(" in source:
                expected_image = root / "docs/public/surface.svg"
                if expected_image.read_text().strip() != result.strip():
                    raise ValueError(f"{guide}: update {expected_image.name} from the AFM example")
