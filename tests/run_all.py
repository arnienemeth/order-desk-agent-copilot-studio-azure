"""Runs all automatic checks without Azure and without credits: python tests/run_all.py"""
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
failed = []
for name in sorted(f for f in os.listdir(here) if f.startswith("test_") and f.endswith(".py")):
    r = subprocess.run([sys.executable, os.path.join(here, name)], capture_output=True, text=True)
    lines = [l for l in (r.stdout if r.returncode == 0 else r.stderr).splitlines() if l.strip()]
    print(name, "->", lines[-1] if lines else "no output")
    if r.returncode: failed.append(name)
sys.exit("FAILED: " + ", ".join(failed) if failed else 0)
