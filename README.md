# Agent Zare Galactic Runner

A Python/Pygame motorcycle endless-runner project with a pseudo-3D road perspective, progressive difficulty, career records, missions, upgrades, Persian roadside signage, and procedural engine/effect audio.

## Current source

- **Version:** 2.38
- **Main file:** `agent_zare_3d_runner_cinematic_2_38.py`
- **Build recipe:** `AgentZare_GalacticRunner_2_38.spec`
- **Version patch:** `patch_2_38.py`

## Requirements

- Python 3.10 or newer
- Pygame
- arabic-reshaper
- python-bidi
- PyInstaller (only if building a Windows executable)

Install the dependencies:

```bash
python -m pip install pygame arabic-reshaper python-bidi
```

## Run from source

From the repository directory:

```bash
python agent_zare_3d_runner_cinematic_2_38.py
```

## Build a Windows executable

Install PyInstaller:

```bash
python -m pip install pyinstaller
```

Then build:

```bash
pyinstaller --clean --noconfirm AgentZare_GalacticRunner_2_38.spec
```

The checked-in spec currently includes a machine-specific font data path (`C:/Users/Dell/Downloads/Persian_Fonts`). If that folder is not present on your computer, edit the `datas` entry in the spec before building, or remove it if you do not need bundled external fonts.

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

Career progress is stored in the user's application data directory under:

`%APPDATA%/AgentZareGalacticRunner/career_profile.json`

The game may also create a local best-score file beside the source/executable.

## Notes

- This repository stores the Python source and build-related files; it does not currently include a packaged EXE.
- Keep versioned source files side by side when publishing future releases so earlier builds remain available.
- The project uses procedural audio and does not require external music or sound files.
