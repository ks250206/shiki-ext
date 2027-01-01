import json
import tempfile
import unittest
from pathlib import Path

import h5py
from nexus import convert


class TestNexus(unittest.TestCase):
    def test_roundtrip(self):
        docs = [
            dict(doc="start", uid="test", plan="scan", metadata={"sample": "銅"}),
            dict(doc="descriptor", uid="test", channels=["I/A"]),
            dict(
                doc="event",
                seq=1,
                readings=[dict(channel="I/A", timestamp_ms=23, unit="A", value=0.125)],
            ),
            dict(doc="stop", uid="test", exit_status="aborted:hot", num_events=1),
        ]
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "run.nxs"
            with self.assertRaises(ValueError):
                convert(map(json.dumps, docs[:-1]), out)
            self.assertFalse(out.exists())
            convert(map(json.dumps, docs), out)
            with h5py.File(out) as f:
                self.assertEqual(f["entry/data_0/value"][0], 0.125)
                self.assertEqual(f["entry/data_0/time"][0], 23)
                self.assertEqual(f["entry/data_0/value"].attrs["units"], "A")
                self.assertEqual(f["entry/exit_status"].asstr()[()], "aborted:hot")
            with self.assertRaises(FileExistsError):
                convert(map(json.dumps, docs), out)


if __name__ == "__main__":
    unittest.main()
