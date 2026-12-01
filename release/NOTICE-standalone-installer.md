# HyperRig-derived TANK-MINI installer: notice

This Windows x64 package is a community-built standalone installer derived from the HyperRig project for the M-VAVE TANK-MINI. It is not affiliated with, endorsed by, or supported by M-VAVE, Sinco, JieLi, the author of UltraRig, or the HyperRig maintainer. Product names and marks identify compatible hardware and upstream origins only. Installation replaces firmware and is performed at the user's risk; the program is provided without warranty.

The package includes the standalone installer UI and host, the HyperRig product firmware application-area payload, the HyperRig loader, and Electron/Chromium. It does **not** include the HyperRig editor, the sealed editor-base archive, TONE3000 or Patchstorage integrations, stock M-VAVE firmware, or any user's pedal backup. A raw `.app-area.bin` is not an M-UPGRADE `.fwsc` file.

## HyperRig and UltraRig

HyperRig is based on UltraRig. UltraRig is copyright (c) 2026 Manuel Aguirre and is under the PolyForm Noncommercial License 1.0.0; HyperRig's own code is also noncommercial under the included `LICENSE.md`. The firmware in this package is based on UltraRig and modified by HyperRig; it is not a release of UltraRig's author. The relevant firmware and installer component notices are listed below. The included upstream base commit is recorded in `installer.json` and `resources/app/manifest.json`; the exact HyperRig source revision is recorded there as well.

Do not sell this program or a pedal with it. The HyperRig/UltraRig noncommercial terms do not replace or restrict the separate licences of third-party components.

## Third-party components

| Component | Use in this package | Licence / notice |
| --- | --- | --- |
| JieLi AC79/WL82 SDK | Firmware | Apache License 2.0; `ac79-sdk-LICENSE.txt` |
| FreeRTOS V9.0.0 | SDK libraries linked into firmware | GNU GPL v2 with the FreeRTOS exception, as identified by the SDK; https://www.freertos.org/a00114.html |
| micro-ecc | SDK library | BSD 2-Clause; `micro-ecc-BSD-2-Clause.txt`; upstream source: https://github.com/kmackay/micro-ecc |
| BTstack-derived names in JieLi's SDK libraries | Firmware SDK libraries | See `btstack-LICENSE.txt`; source attribution is described in the HyperRig project notice |
| NeuralAmpModelerCore / embedded A2 capture | Firmware | MIT, Steven Atkinson (2023); `neuralampmodelercore-MIT.txt`; the capture is part of the firmware, not a separately supplied model file |
| Big Shoulders Display and Public Sans | Installer UI | SIL Open Font License 1.1; `fonts.md` |
| Electron and Chromium | Desktop host | `ELECTRON-LICENSE.txt` and `CHROMIUM-LICENSES.html` |

The corresponding SDK, BTstack, loader and font licence/notice files are in this folder. The project's source notice and build records identify additional component provenance. No M-VAVE firmware, software, captures or impulse responses are included.

## Build and test status

The build manifest identifies the source revision, pinned Electron release, firmware and loader hashes. Simulator checks exercise installation, update, backup and restore paths; they are not a physical-pedal validation. This package makes no claim that it has been tested on every hardware revision or USB/MIDI controller.
