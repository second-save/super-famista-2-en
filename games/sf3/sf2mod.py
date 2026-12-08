"""Import an SF2 module (games/sf2/NAME.py) as sf2_NAME, so its names don't clash with SF3's own modules."""
import importlib.util
import sys
from pathlib import Path


def load(name):
    key = f"sf2_{name}"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, Path(__file__).parents[1] / "sf2" / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]
