# Agent Zare Galactic Runner

A Python/Pygame motorcycle endless runner with pseudo-3D road perspective, progressive difficulty, career records, missions, upgrades, Persian roadside signage, procedural engine/effect audio, perfect-jump scoring, staggered multi-lane hazards, a three-lane tactical threat radar, and adaptive lane-pressure AI.

## Current release source

- **Version:** 2.46
- **Main source:** `agent_zare_3d_runner_cinematic_2_46.py`
- **PyInstaller spec:** `AgentZare_GalacticRunner_2_46.spec`
- **Executable artifact:** `AgentZare_GalacticRunner_2_46.exe`

## Requirements

- Python 3.10+
- pygame 2.6+
- arabic-reshaper 3.x
- python-bidi 0.6+
- PyInstaller 6.x (Windows executable builds only)

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run from source

```bash
python agent_zare_3d_runner_cinematic_2_46.py
```

## Build on Windows

```bash
python -m PyInstaller --clean --noconfirm AgentZare_GalacticRunner_2_46.spec
```

The spec is repository-portable and has no developer-specific absolute font path. Sign rendering uses Unicode-capable system fonts with fallback handling.

GitHub Actions compile-checks the source, builds the Windows executable, verifies the output and SHA-256, and uploads the EXE as a workflow artifact.

## Controls

- **A / D** or **Left / Right:** steer
- **Space / Up / W:** jump
- **S / Down / Ctrl:** brake
- **P / Esc:** pause
- **1 / 2 / 3:** purchase upgrades in the upgrade store
- **B / T / Y:** change bike, route, and weather in the main menu
- **A:** open Career Hub from the main menu
- **C:** open daily and season missions
- **S:** open the Pilot Upgrade Store from the main menu

Touch controls are also supported.

## Save data

Career progress is stored under:

`%APPDATA%/AgentZareGalacticRunner/career_profile.json`

The game may also create a local best-score file beside the source/executable.

## Versioning and testing

Versioned source files and their build specs are retained side by side to preserve prior releases. CI success verifies compilation and packaging; it does not replace manual gameplay, audio, or target-device testing.
