"""Build a standalone, HyperRig-derived TANK-MINI installer for Windows.

This target deliberately omits the editor bundle and the sealed editor-base ZIP. It packages the checked installer page,
firmware application-area image, HyperRig loader, local backup store, and the pinned Electron runtime. It does not turn the
raw app-area image into a flashable file: device writes happen only through the installer protocol and its backup/recovery flow.
No device is opened by this builder.

Usage (Windows x64, from the repository root):
    python -B tools/build_desktop_installer.py --firmware build/product --loader build/mini-stage --output build/standalone-installer [--zip]
    python -B tools/build_desktop_installer.py --check build/standalone-installer

Fetch the pinned Electron runtime first with:
    python -c "from tools.build_product_release import fetch_electron; print(fetch_electron())"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import build_desktop_editor as desktop  # shared pinned Electron, fuse, icon, branding and installer payload checks

PROGRAM = "HyperRig"
KIND = "hyperrig-mini-installer"
APP = ROOT / "app/desktop"
UPSTREAM_REVISION = "c1b318099bde1a0db3718ffefc646a6ccda11a66"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def require(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit(message)


def encoded(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def source_revision() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def provenance_files():
    """Licences/notices for the standalone app and its firmware/loader; no editor-service marks are included."""
    paths = {
        "NOTICE.md": ROOT / "release/NOTICE-standalone-installer.md",
        "LICENSE.md": ROOT / "LICENSE.md",
        "ac79-sdk-LICENSE.txt": ROOT / "third_party/ac79-sdk/LICENSE",
        "btstack-LICENSE.txt": ROOT / "third_party/btstack/LICENSE",
        "m-bootloader.md": ROOT / "firmware/mini_stage/THIRD_PARTY.md",
        "fonts.md": ROOT / "app/installer/page/fonts/LICENSES.md",
        "micro-ecc-BSD-2-Clause.txt": ROOT / "release/licenses/micro-ecc-BSD-2-Clause.txt",
        "neuralampmodelercore-MIT.txt": ROOT / "release/licenses/neuralampmodelercore-MIT.txt",
    }
    out = {}
    for name, path in paths.items():
        require(path.is_file(), f"required notice or licence is missing: {path.relative_to(ROOT)}")
        out["licenses/" + name] = path.read_bytes()
    # This package-specific notice describes the components actually shipped; it avoids republishing UltraRig's installer/editor inventory.
    return out


def installer_payload(firmware: Path, loader: Path):
    record = json.loads((firmware / "build-manifest.json").read_bytes())
    product = record.get("product")
    require(isinstance(product, dict) and product.get("version") and product.get("build_id"), "firmware product metadata is missing")
    out = desktop.installer(firmware, loader, product)
    # Add a build-specific switch through an external script so the shared UI suppresses editor navigation only in this app.
    index = out["index.html"].decode("utf-8")
    marker = '<script src="app.js"></script>'
    require(index.count(marker) == 1, "the installer page entry point changed; review the standalone injection")
    out["index.html"] = index.replace(marker, '<script src="standalone-mode.js"></script>\n' + marker).encode("utf-8")
    out["standalone-mode.js"] = b'"use strict"; window.HYPERRIG_INSTALLER_ONLY = true;\n'
    return record, product, out


def build(firmware: Path, loader: Path, output: Path, make_zip=False):
    require(os.name == "nt", "the Windows program file is finished on Windows")
    output = output.resolve()
    require(output.is_relative_to(ROOT / "build") and not output.exists(), "use a fresh directory under build/")
    firmware, loader = firmware.resolve(), loader.resolve()
    record, product, payload = installer_payload(firmware, loader)
    release = desktop.electron("win32-x64")
    pictures = desktop.icon_pictures()
    folder = output / PROGRAM
    files = {name: raw for name, raw in release.items() if name not in ("electron.exe", "LICENSE", "LICENSES.chromium.html", "version")}
    files["licenses/ELECTRON-LICENSE.txt"] = release["LICENSE"]
    files["licenses/CHROMIUM-LICENSES.html"] = release["LICENSES.chromium.html"]
    files.update(provenance_files())
    inner = {"installer-main.js": (APP / "installer-main.js").read_bytes(), "rules.js": (APP / "rules.js").read_bytes(),
             "store.js": (APP / "store.js").read_bytes()}
    sources = {name: sha(raw) for name, raw in inner.items()}
    manifest = {
        "schema": 1,
        "kind": KIND,
        "version": product["version"],
        "firmware": f"{product['version']} {product['build_id']}",
        "revision": source_revision(),
        "upstream": {"project": "HyperRig", "repository": "https://github.com/danmigdev/hyperrig", "base_revision": UPSTREAM_REVISION},
        "files": {},
        "host_sources": sources,
        "installer": {name: sha(raw) for name, raw in payload.items()},
        "firmware_carried": json.loads(payload["firmware/firmware.json"]),
        "device_io_performed": False,
        "hardware_tested": False,
    }
    files.update({"resources/app/" + name: raw for name, raw in inner.items()})
    files.update({"resources/app/installer/" + name: raw for name, raw in payload.items()})
    files["resources/app/icon.png"] = pictures[256]
    files["resources/app/manifest.json"] = encoded(manifest)
    files["resources/app/package.json"] = encoded({"name": "hyperrig-mini-installer", "productName": "HyperRig TANK-MINI Installer",
        "version": product["version"], "main": "installer-main.js", "private": True,
        "description": "Standalone installer derived from HyperRig for the M-VAVE TANK-MINI"})
    files["README.txt"] = readme(product["version"], product["build_id"], manifest["revision"]).replace("\n", "\r\n").encode("utf-8")
    for name, raw in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    program = folder / (PROGRAM + ".exe")
    program.write_bytes(desktop.fuse(release["electron.exe"]))
    desktop.brand(program, pictures, product["version"], manifest["revision"])
    record_out = {"schema": 1, "kind": KIND, "version": product["version"], "revision": manifest["revision"],
        "upstream": manifest["upstream"], "platform": "win32-x64", "electron": desktop.ELECTRON["version"],
        "electron_sha256": desktop.ELECTRON["win32-x64"]["sha256"], "firmware": manifest["firmware"],
        "host_sources": sources, "device_io": False, "hardware_test": False,
        "files": {p.relative_to(folder).as_posix(): sha(p.read_bytes()) for p in sorted(folder.rglob("*")) if p.is_file()}}
    if make_zip:
        archive = output / f"HyperRig-TANK-MINI-Installer-{product['version']}-Windows-x64.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for name in sorted(record_out["files"]):
                z.write(folder / name, f"{PROGRAM}/{name}")
        record_out["archive"] = {"name": archive.name, "bytes": archive.stat().st_size, "sha256": sha(archive.read_bytes())}
    (output / "installer.json").write_bytes(encoded(record_out))
    return check(output)


def readme(version, build_id, revision):
    return f"""HyperRig-derived installer for M-VAVE TANK-MINI\n\nProduct version: {version}\nFirmware build: {build_id}\nSource revision: {revision}\nBased on HyperRig upstream: https://github.com/danmigdev/hyperrig\nUpstream base revision: {UPSTREAM_REVISION}\n\nThis standalone Windows x64 program contains the HyperRig installer, its firmware/loader payload, and local backup/recovery\nstore. It does not include the editor. It is a community build derived from HyperRig and is not an official M-VAVE/Sinco tool.\n\nStart HyperRig.exe and connect one TANK-MINI directly by USB. The installer validates the payload, backs up the pedal before\nwriting, and offers recovery through the same installer. Follow the on-screen steps and do not disconnect power or USB while\na write is in progress. Keep the backup in %APPDATA%\\HyperRig TANK-MINI Installer\\pedals.\n\nThe installer and firmware checks in this repository include simulations; they are not a physical-pedal validation. No claim of\nphysical hardware validation is made by this package. Do not use a raw .bin as an M-UPGRADE .fwsc file.\n\nLicense restrictions apply. HyperRig is based on UltraRig and is noncommercial under the included PolyForm Noncommercial\nLicense. Do not sell this program or a pedal with it. See the licenses folder, especially NOTICE.md and LICENSE.md.\n\nTo remove the program, delete its folder. Keep the backup folder until you no longer need to restore the pedal.\n"""


def check(output: Path):
    output = output.resolve()
    data = json.loads((output / "installer.json").read_bytes())
    folder = output / PROGRAM
    require(data.get("kind") == KIND and data.get("platform") == "win32-x64", "not a standalone HyperRig installer build")
    require(data.get("electron_sha256") == desktop.ELECTRON["win32-x64"]["sha256"], "Electron differs from the pinned release")
    here = {p.relative_to(folder).as_posix(): sha(p.read_bytes()) for p in sorted(folder.rglob("*")) if p.is_file()}
    require(here == data["files"], "a file of the installer differs from its record")
    require("resources/app/editor" not in here and not any(n.startswith("resources/app/editor/") for n in here), "editor files must not be in this standalone package")
    appdir = folder / "resources/app"
    manifest = json.loads((appdir / "manifest.json").read_bytes())
    pkg = json.loads((appdir / "package.json").read_bytes())
    require(manifest.get("kind") == KIND and manifest.get("files") == {} and manifest.get("upstream", {}).get("project") == "HyperRig", "provenance or standalone manifest is missing")
    expected_sources = {name: sha((APP / name).read_bytes()) for name in ("installer-main.js", "rules.js", "store.js")}
    require(manifest.get("host_sources") == expected_sources and data.get("host_sources") == expected_sources, "desktop host sources differ from the build record")
    require(pkg.get("main") == "installer-main.js" and "HyperRig" in pkg.get("productName", ""), "standalone Electron entry point is missing")
    installer_files = {n.removeprefix("resources/app/installer/"): h for n, h in here.items() if n.startswith("resources/app/installer/")}
    require(installer_files == manifest.get("installer"), "installer payload differs from the manifest")
    require("standalone-mode.js" in installer_files and "firmware/image.bin" in installer_files and "firmware/stage-package.bin" in installer_files and "firmware/stage-code.bin" in installer_files,
            "the installer page or checked firmware/loader payload is incomplete")
    require("resources/app/installer-main.js" in here and "resources/app/rules.js" in here and "resources/app/store.js" in here, "standalone host files are missing")
    require(not any("private" in n.lower() or n.endswith((".pem", ".key", ".pfx", ".jsonl")) for n in here), "a file that must not be shipped")
    raw = (folder / (PROGRAM + ".exe")).read_bytes()
    start = raw.find(desktop.FUSE_WIRE) + len(desktop.FUSE_WIRE) + 2
    require(start >= len(desktop.FUSE_WIRE) + 2 and all(raw[start + i] == ord("0") for i in desktop.FUSES_OFF), "an Electron fuse is on")
    archive = data.get("archive")
    if archive:
        archive_path = output / archive["name"]
        require(archive_path.is_file() and sha(archive_path.read_bytes()) == archive["sha256"], "the standalone ZIP differs from its record")
        with zipfile.ZipFile(archive_path) as z:
            zipped = {name.removeprefix(PROGRAM + "/"): sha(z.read(name)) for name in z.namelist() if not name.endswith("/") and name.startswith(PROGRAM + "/")}
        require(zipped == here, "the standalone ZIP contents differ from the checked program folder")
    total = sum((folder / n).stat().st_size for n in here)
    return {"result": "pass", "kind": KIND, "directory": str(folder), "version": data["version"], "revision": data["revision"],
            "upstream_base": data["upstream"]["base_revision"], "files": len(here), "megabytes": round(total / 1e6, 1),
            "archive": data.get("archive", {}).get("name"), "hardware_test": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--firmware", type=Path)
    parser.add_argument("--loader", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--zip", action="store_true")
    parser.add_argument("--check", type=Path)
    args = parser.parse_args(argv)
    if args.check:
        result = check(args.check)
    else:
        if not (args.firmware and args.loader and args.output):
            parser.error("provide --firmware, --loader, and --output together, or --check")
        result = build(args.firmware, args.loader, args.output, make_zip=args.zip)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
