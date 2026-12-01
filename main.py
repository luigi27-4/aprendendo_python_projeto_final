"""Entrada de conveniência para python main.py; o APK usa src/main.py."""

import runpy
import sys
from pathlib import Path

source = Path(__file__).resolve().parent / "src"
sys.path.insert(0, str(source))
runpy.run_path(str(source / "main.py"), run_name="__main__")
