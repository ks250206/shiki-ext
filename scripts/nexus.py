"""Stream lab.documents_to_jsonl into one NeXus NXentry per file. Requires h5py."""

import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import h5py


def group(parent, name, kind):
    child = parent.create_group(name)
    child.attrs["NX_class"] = kind
    return child


def add_signal(entry, key, reading):
    data = group(entry, key, "NXdata")
    data.attrs["signal"] = "value"
    data.attrs["axes"] = "time"
    data.attrs["channel"] = reading["channel"]
    for name, dtype in (("value", "f8"), ("time", "i8"), ("seq", "i8")):
        data.create_dataset(name, (0,), maxshape=(None,), chunks=(256,), dtype=dtype)
    data["time"].attrs["units"] = "ms"
    data["value"].attrs["units"] = reading["unit"]
    return data


def append(data, reading, seq):
    n = len(data["time"])
    value, stamp = reading["value"], reading["timestamp_ms"]
    if type(stamp) is not int or stamp < 0 or (n and stamp < data["time"][n - 1]):
        raise ValueError("invalid or decreasing timestamp")
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("invalid reading")
    if reading["unit"] != data["value"].attrs["units"]:
        raise ValueError("unit changed during the experiment")
    for name, v in (("time", stamp), ("value", value), ("seq", seq)):
        data[name].resize(n + 1, axis=0)
        data[name][n] = v


def convert(lines, output):
    """Publish only complete runs. Keep aborted runs and their status for diagnosis."""
    output = Path(output)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        path = Path(work) / "run.nxs"
        with h5py.File(path, "w") as f:
            entry = group(f, "entry", "NXentry")
            channels = {}
            uid, stopped, events = None, False, 0
            for line in lines:
                doc = json.loads(line)
                kind = doc["doc"]
                if stopped or (uid is None and kind != "start"):
                    raise ValueError("unexpected document order")
                if kind == "start":
                    if uid is not None or not doc["uid"]:
                        raise ValueError("invalid run UID")
                    uid = doc["uid"]
                    entry["experiment_identifier"] = uid
                    entry["title"] = doc["plan"]
                    entry["metadata_json"] = json.dumps(
                        doc["metadata"], ensure_ascii=False
                    )
                elif kind == "event":
                    events += 1
                    if doc["seq"] != events:
                        raise ValueError("non-contiguous events")
                    for r in doc["readings"]:
                        ch = r["channel"]
                        if ch not in channels:
                            channels[ch] = add_signal(entry, f"data_{len(channels)}", r)
                        append(channels[ch], r, events)
                elif doc["uid"] != uid:
                    raise ValueError("mixed run IDs")
                elif kind == "descriptor":
                    entry["channels_json"] = json.dumps(
                        doc["channels"], ensure_ascii=False
                    )
                elif kind == "stop":
                    if doc["num_events"] != events:
                        raise ValueError("event count mismatch")
                    entry["exit_status"] = doc["exit_status"]
                    stopped = True
                else:
                    raise ValueError("unknown document")
            if not stopped:
                raise ValueError("missing stop document")
        os.link(path, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    convert(sys.stdin, parser.parse_args().output)
