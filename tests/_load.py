"""Load modules of the integration without Home Assistant (stand-in package)."""
import importlib
import sys
import types
from pathlib import Path

ROOT = Path(__file__).parent.parent / "custom_components"


def load(name: str):
    if "aquaterra_pilot" not in sys.modules:
        pkg = types.ModuleType("aquaterra_pilot")
        pkg.__path__ = [str(ROOT / "aquaterra_pilot")]
        sys.modules["aquaterra_pilot"] = pkg
    return importlib.import_module(f"aquaterra_pilot.{name}")
