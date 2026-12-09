"""Build a release: build -> tests -> smoke boot -> SNES checksum -> BPS (re-applied and checked) -> zip.

    python3 -X utf8 tools/release.py sf1 1.0 [--force]

Out: dist/<game>/<Name>_EN_v<ver>.bps and .zip (patch + README.txt from games/<game>/README.txt), and the
playable image build/<game>_en_release.sfc. Stops at the first failure; never overwrites a version without --force.
The visual tour is tools/debug/sf1_scene.sh all (no in-ROM debug code to switch off).
"""
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

GAMES = {"sf1": ("Super Famista (Japan).sfc", "Super_Famista", "tools/build_sf1.py"),
         "sf2": ("Super Famista 2 (Japan).sfc", "Super_Famista_2", "tools/build_sf2.py"),
         "sf3": ("Super Famista 3 (Japan).sfc", "Super_Famista_3", "tools/build_sf3.py"),
         "sf4": ("Super Famista 4 (Japan) (Rev 1).sfc", "Super_Famista_4", "tools/build_sf4.py"),
         "sf5": ("Super Famista 5 (Japan).sfc", "Super_Famista_5", "tools/build_sf5.py")}
QA = {"sf2": "work/qa/sf2", "sf3": "work/qa/sf3", "sf4": "work/qa/sf4", "sf5": "work/qa/sf5"}   # visual-QA gate (tools/debug/tour_sf2.py); sf1 shipped before the gate


def run(*cmd, **kw):
    print("$", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True, cwd=ROOT, **kw)


def hashes(data):
    return f"CRC32 {zlib.crc32(data):08X}  MD5 {hashlib.md5(data).hexdigest()}  SHA-1 {hashlib.sha1(data).hexdigest()}"


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in GAMES or "--help" in sys.argv:
        print(__doc__)
        return 0 if "--help" in sys.argv else 2
    game, ver, force = sys.argv[1], sys.argv[2], "--force" in sys.argv
    rom_name, stem, build = GAMES[game]
    dist = ROOT / "dist" / game
    patch, zpath = dist / f"{stem}_EN_v{ver}.bps", dist / f"{stem}_EN_v{ver}.zip"
    if (patch.exists() or zpath.exists()) and not force:
        sys.exit(f"{patch.name} already exists: pass --force to overwrite")
    readme = ROOT / "games" / game / "README.txt"
    text = readme.read_text(encoding="utf-8")
    assert "{" not in text, "README.txt still has a {placeholder}"
    py = sys.executable
    run(py, "-X", "utf8", build)
    run(py, "-X", "utf8", "tools/check.py")
    if game in QA:
        run(py, Path(SKILL) / "scripts/qa_gate.py", "check", f"{QA[game]}/manifest.tsv", f"{QA[game]}/verdicts")
    built = ROOT / "build" / f"{game}_en.sfc"
    rel = ROOT / "build" / f"{game}_en_release.sfc"
    shutil.copyfile(built, rel)
    run(py, Path(SKILL) / "scripts/bps.py", "snes-checksum", rel)
    env = dict(os.environ, MESEN=os.environ.get("MESEN", str(ROOT / "tools/mesen/Mesen.app/Contents/MacOS/Mesen")))
    run(py, Path(SKILL) / "scripts/emu.py", rel, "--out", ROOT / "work/release_smoke", "--smoke",
        "--route-str", "500 -;6 start;300 -", env=env)
    dist.mkdir(parents=True, exist_ok=True)
    orig = ROOT / "rom" / rom_name
    run(py, Path(SKILL) / "scripts/bps.py", "make", orig, rel, patch)
    check = ROOT / "work" / "release_check.sfc"
    run(py, Path(SKILL) / "scripts/bps.py", "apply", orig, patch, check)
    assert check.read_bytes() == rel.read_bytes(), "re-applied patch differs from the release image"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(patch, patch.name)
        z.writestr("README.txt", text)
    print("base   ", hashes(orig.read_bytes()))
    print("patched", hashes(rel.read_bytes()))
    print("patch   SHA-1", hashlib.sha1(patch.read_bytes()).hexdigest())
    print("wrote", zpath)
    return 0


if __name__ == "__main__":
    sys.exit(main())
