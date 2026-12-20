#!/usr/bin/env python3
"""Export a trusted, self-contained Shiki figure at its declared physical size."""
import argparse
import base64
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


def dimensions(data):
    svg = ET.fromstring(data)
    if svg.tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("expected SVG")
    dims = []
    for name in ("width", "height"):
        m = re.fullmatch(r"([0-9]+(?:[.][0-9]+)?)mm", svg.get(name, ""))
        if not m or not 0 < float(m[1]) <= 1200:
            raise ValueError("expected physical dimensions in mm from plot.paper")
        dims.append(float(m[1]))
    for element in svg.iter():
        for key, value in element.attrib.items():
            if key.endswith("href") and not value.startswith(("data:image/png;base64,", "#")):
                raise ValueError("external images are unsupported")
    return dims


def export_image(data, kind, dpi):
    width, height = dimensions(data)
    if not 72 <= dpi <= 2400:
        raise ValueError("dpi must be in [72, 2400]")
    if kind == "svg":
        return data
    if not shutil.which("inkscape"):
        raise ValueError("install Inkscape 1.2 or later")
    vector = kind in ("pdf", "eps")
    if not vector and width * height * (dpi / 25.4)**2 > 85000000:
        raise ValueError("bitmap exceeds 85 megapixels")
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "figure.svg"
        dst = src.with_suffix("." + (kind if vector else "png"))
        src.write_bytes(data)
        result = subprocess.run(["inkscape", str(src), "--export-area-page",
                                 f"--export-dpi={dpi}", f"--export-filename={dst}"],
                                capture_output=True)
        if result.returncode or not dst.exists():
            raise ValueError(result.stderr.decode(errors="replace"))
        if vector:
            return dst.read_bytes()
        from PIL import Image
        with Image.open(dst) as im:
            if any(abs(actual - mm * dpi / 25.4) > 1 for actual, mm in zip(im.size, (width, height))):
                raise ValueError("raster dimensions disagree with SVG")
            output = src.with_name("print." + kind)
            opts = {"dpi": (dpi, dpi)}
            if kind in ("tiff", "tif"):
                opts.update(compression="tiff_lzw")
            if kind in ("jpeg", "jpg"):
                opts.update(quality=98, subsampling=0)
            im.convert("RGB").save(output, **opts)
            return output.read_bytes()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", help="SVG file or - for stdin")
    p.add_argument("output", help="filename or extension with --base64")
    p.add_argument("--dpi", type=int, default=600)
    p.add_argument("--base64", action="store_true", help="return encoded bytes on stdout")
    args = p.parse_args()
    kind = args.output if args.base64 else Path(args.output).suffix[1:].lower()
    if kind not in ("svg", "pdf", "eps", "png", "tif", "tiff", "jpg", "jpeg", "bmp"):
        p.error("expected SVG, PDF, EPS, PNG, TIFF, JPEG or BMP")
    data = sys.stdin.buffer.read() if args.source == "-" else Path(args.source).read_bytes()
    try:
        result = export_image(data, kind, args.dpi)
    except (ValueError, OSError, ET.ParseError, ImportError) as e:
        p.error(str(e))
    if args.base64:
        print(base64.b64encode(result).decode("ascii"))
    else:
        Path(args.output).write_bytes(result)


if __name__ == "__main__":
    main()
