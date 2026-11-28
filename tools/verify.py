"""Run each suite in its own directory, then check repository-level references."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
tests = sorted(root.rglob("test_*.py"))
if not tests:
    sys.exit("No regression tests found")
for directory in sorted({test.parent for test in tests}):
    subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-v"], cwd=directory, check=True)
subprocess.run(["node", "--test", "protections/test.mjs"], cwd=root, check=True)
subprocess.run([sys.executable, "case/verify_ia6.py"], cwd=root, check=True)
for document in sorted(root.rglob("*.json")):
    json.loads(document.read_bytes())
print(f"Verified {len(tests)} test modules and repository JSON syntax.")
