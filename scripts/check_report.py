"""Check the HTML report and its embedded reproducible optimization state."""

import html
import json
import re
import sys

report = sys.stdin.read()
assert "<canvas" in report and "<svg" in report and "パレート解" in report
state = json.loads(html.unescape(re.search(r"<pre>(.*?)</pre>", report, re.S)[1]))
assert len(state["trials"]) == 16
for trial in state["trials"]:
    q, life = trial["values"]
    assert 1.19 < q < 1.58 and 199 < life < 1001
