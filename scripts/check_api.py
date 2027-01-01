"""Detect removed public signature blocks after regenerating the reference."""

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1]
prefix = "docs/src/content/docs/en/reference"
base = sys.argv[1]


def signatures(doc):
    return Counter(
        " ".join(block.split())
        for block in re.findall(r"^```shiki\n(pub .*?)\n```", doc, re.M | re.S)
    )


before = subprocess.check_output(
    ["git", "ls-tree", "-r", "--name-only", base, "--", prefix], cwd=root, text=True
)
removed = []
checked = 0
for name in before.splitlines():
    if not name.endswith(".md"):
        continue
    old = signatures(
        subprocess.check_output(["git", "show", base + ":" + name], cwd=root, text=True)
    )
    path = root / name
    new = signatures(path.read_text()) if path.exists() else Counter()
    checked += old.total()
    for block in (old - new).elements():
        removed.append(f"{name} {block}")
if not checked:
    raise SystemExit("No public declarations found in baseline")
if removed:
    raise SystemExit("\n".join(removed))
print(f"Preserved {checked} documented declarations")
