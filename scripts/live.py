"""Watch a lab JSONL stream as a local auto-refreshing HTML file. No server required."""

import argparse
import html
import json
import os
import math
import sys
import tempfile
import time
from collections import defaultdict, deque
from pathlib import Path


def chart(name, unit, history):
    x0, x1 = history[0][0], history[-1][0]
    low, high = min(v for _, v in history), max(v for _, v in history)
    scale = high - low or 1
    coords = [
        (8 + 704 * (t - x0) / max(x1 - x0, 1), 142 - 126 * (v - low) / scale)
        for t, v in history
    ]
    points = " ".join(f"{x:.2f},{y:.2f}" for x, y in coords)
    return f"""
    <section><h2>{html.escape(name)}　{history[-1][1]:.6g} {html.escape(unit)}</h2>
    <svg viewBox="0 0 720 160" role="img" aria-label="{html.escape(name)}">
    <polyline points="{points}" fill="none" stroke="#00776c" stroke-width="2"/>
    <circle cx="{coords[-1][0]}" cy="{coords[-1][1]}" r="4" fill="#d85729"/></svg>
    <p>{x0}–{x1} ms　|　min {low:.6g}　max {high:.6g}</p></section>"""


def watch(lines, output):
    traces = defaultdict(lambda: deque(maxlen=512))
    output.mkdir()
    next_frame = 0
    status = "受信中"
    for line in lines:
        doc = json.loads(line)
        if doc["doc"] == "stop":
            status = doc["exit_status"]
        elif doc["doc"] == "event":
            for r in doc["readings"]:
                if not math.isfinite(r["value"]) or type(r["timestamp_ms"]) is not int:
                    raise ValueError("invalid sample")
                traces[r["channel"], r["unit"]].append((r["timestamp_ms"], r["value"]))
            if time.monotonic() < next_frame:
                continue
        else:
            continue
        done = doc["doc"] == "stop"
        refresh = "" if done else '<meta http-equiv="refresh" content="1">'
        body = "".join(chart(*key, samples) for key, samples in traces.items())
        with tempfile.NamedTemporaryFile(
            dir=output, mode="w", encoding="utf-8", delete=False
        ) as f:
            f.write(
                f"""<!doctype html><html lang="ja"><meta charset="utf-8">{refresh}
            <meta name="viewport" content="width=device-width,initial-scale=1"><title>計測モニター</title>
            <style>body{{font:16px system-ui;max-width:800px;margin:auto;color:#163844;padding:2vw}}
            svg{{width:100%;background:#f5f9fc}}section{{border-top:1px solid #bdcfdd}}</style>
            <h1>計測モニター</h1><p>{html.escape(status)}　直近 512 点</p>{body}</html>"""
            )
        os.replace(f.name, output / "index.html")
        next_frame = time.monotonic() + 0.5
        if done:
            return
    raise ValueError("stream ended without a stop document")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    watch(sys.stdin, parser.parse_args().new_directory)
