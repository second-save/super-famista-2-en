import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_roms_match_pinned_hashes():
    r = subprocess.run([sys.executable, str(ROOT / "tools/check_rom.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
