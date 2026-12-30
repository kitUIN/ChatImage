"""Compatibility entry point for the shared repository tool."""
from pathlib import Path
import runpy
import sys

if __name__ == "__main__":
    tests = Path(__file__).resolve().parents[4] / "tests"
    sys.path.insert(0, str(tests))
    runpy.run_path(str(tests / Path(__file__).name), run_name="__main__")
