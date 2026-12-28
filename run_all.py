"""Run the whole project: clean -> analyse -> verify -> SQL load script -> tests."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [["python/clean.py"], ["python/analyze.py"], ["python/verify_10.py"],
         ["python/build_sql_load.py"], ["-m", "pytest", "-q", "tests"]]

for step in STEPS:
    print(f"\n=== {' '.join(step)}")
    subprocess.run([sys.executable, *step], cwd=ROOT, check=True)
print("\nAll steps passed.")
