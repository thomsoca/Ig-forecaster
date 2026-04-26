"""Top-level entry point for Streamlit Cloud.

Streamlit Cloud expects a Python file at the repo root. This delegates to the
real app at ui/main.py which sets up the 4-page structure.
"""
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
runpy.run_path(str(ROOT / "ui" / "main.py"), run_name="__main__")
