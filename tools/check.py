"""Run every tests/test_*.py function (no pytest on this machine). Exit 1 on the first failure."""
import importlib.util, sys, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
failed = 0
for path in sorted((ROOT / "tests").glob("test_*.py")):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in sorted(n for n in dir(mod) if n.startswith("test_")):
        try:
            getattr(mod, name)()
            print(f"ok   {path.stem}.{name}")
        except Exception:
            failed += 1
            print(f"FAIL {path.stem}.{name}")
            traceback.print_exc()
sys.exit(1 if failed else 0)
