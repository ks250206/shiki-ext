"""Optional print workflow test. Needs Inkscape, Pillow, Poppler and the Shiki CLI."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from PIL import Image

root = Path(__file__).resolve().parents[1]
helper = root / "plot/export.py"


def output(*args):
    return subprocess.check_output(args, text=True, env={**os.environ, "LC_ALL": "C"})


def check_figure(folder, name, width, height):
    src = root / f"docs/public/{name}.svg"
    for kind in ("pdf", "eps", "png", "tiff", "jpeg", "bmp"):
        dst = folder / f"{name}.{kind}"
        dpi = 600 if kind not in ("jpeg", "bmp") else 150
        subprocess.run([sys.executable, helper, src, dst, "--dpi", str(dpi)], check=True)
        if kind == "pdf":
            info = output("pdfinfo", dst)
            size = re.search(r"Page size:\s+([.\d]+) x ([.\d]+) pts", info)
            assert size, info
            for value, mm in zip(size.groups(), (width, height)):
                assert abs(float(value) * 25.4 / 72 - mm) < 0.01
            fonts = output("pdffonts", dst).splitlines()[2:]
            assert fonts and all(line.split()[-5] == "yes" for line in fonts), fonts
            assert len(output("pdfimages", "-list", dst).strip().splitlines()) == 2
            assert ("Sr" if name == "ellipsoid" else "Observed") in output("pdftotext", dst, "-")
        elif kind == "eps":
            assert b"%%BoundingBox:" in dst.read_bytes()[:1024]
        else:
            with Image.open(dst) as bitmap:
                bitmap.load()
                assert bitmap.mode == "RGB"
                for px, mm in zip(bitmap.size, (width, height)):
                    assert abs(px - mm * dpi / 25.4) <= 1
                for density in bitmap.info["dpi"]:
                    assert abs(density - dpi) < 0.1
        print(name, kind, "OK")


def check_shiki(folder):
    app = folder / "sample"
    (app / "src").mkdir(parents=True)
    (app / "shiki.toml").write_text('[package]\nname = "printcheck"\nversion = "0.1.0"\nedition = "2026"\n[dependencies]\nplot = { path = "../../plot" }\n')
    policy = {"spawns": [{"argv": [sys.executable, str(helper), "-", "pdf", "--dpi", "600", "--base64"], "stdin": True}],
              "timeout_ms": 20000, "receive_limit": 524288}
    (app / "host.json").write_text(json.dumps(policy))
    (app / "src/main.shiki").write_text('''import plot
import plot.export as ex
async fn main() -> Result[Unit, String] effects { Async, Process } {
  let renderer = ex.Renderer { python: PYTHON_PATH, helper: SCRIPT_PATH }
  let p = plot.curve("x", "y", "signal", [1.0, 2.0], [1.0, 4.0])?
  let data = await ex.export_pdf(renderer, plot.paper(plot.JournalPreset.AcsSingle, [p])?)?
  assert data.slice(0, 4).unwrap_or([]) == [37, 80, 68, 70]
  Ok(())
}
'''.replace("PYTHON_PATH", json.dumps(sys.executable)).replace("SCRIPT_PATH", json.dumps(str(helper))))
    subprocess.run(["shiki", "run", "--policy", "host.json"], cwd=app, check=True)
    print("plot.export.export_pdf OK")


with tempfile.TemporaryDirectory(dir=root) as tmp:
    folder = Path(tmp)
    check_figure(folder, "wh", 89, 72)
    check_figure(folder, "ellipsoid", 89, 72)
    check_figure(folder, "raman", 177.8, 86)
    check_shiki(folder)
