"""Check the standalone HyperRig-derived installer with a simulated TANK-MINI; no physical device is opened.
Usage from the repository root:
    python -B tools/check_desktop_installer_standalone.py --program build/standalone-installer --loader build/mini-stage --output build/CHECK-standalone
"""
from __future__ import annotations
import argparse
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_desktop_installer as standalone  # noqa: E402
import check_installer  # noqa: E402

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--program", type=Path, required=True)
    parser.add_argument("--loader", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--distro", default="Ubuntu")
    args = parser.parse_args(argv)
    program = (ROOT / args.program).resolve()
    loader = (ROOT / args.loader).resolve()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to(ROOT / "build"):
        parser.error("use a fresh directory under build/")
    standalone.check(program)
    output.mkdir(parents=True)
    binary = check_installer.engine(output / "host", args.distro)
    return subprocess.run(["node", "--experimental-websocket", "--no-warnings", "app/installer/check_program.js", str(program), binary,
        str(loader), str(output), "--standalone-only"], cwd=ROOT).returncode
if __name__ == "__main__":
    raise SystemExit(main())
