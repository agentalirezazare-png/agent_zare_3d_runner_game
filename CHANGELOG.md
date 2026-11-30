## [2.5.4] - 2026-12-01
- Replaced the single-sector progress bar with a six-segment career tracker.
- Completed sectors remain filled, the active sector fills progressively, and upcoming sectors stay inactive.
- Kept the existing HUD footprint, sector colors, gameplay logic, controls, physics, and scoring unchanged.
- Python 3.13 `py_compile` passed; Windows PyInstaller 6.22.3 build completed successfully.
- Desktop EXE: `C:\\Users\\Dell\\OneDrive\\Desktop\\AgentZare_GalacticRunner_2_5_4.exe` (27,241,958 bytes).
- Desktop EXE SHA-256: `9C3EE8D2BB5DE07EEC7E52C9E2D4211782F9DE404C1F5F70AE5AD028821C7E90`.
- EXE launched on the Windows desktop and both observed processes reported `Responding=True`; manual visual confirmation of the HUD remains pending.

## [2.5.3] - 2026-12-01
- Added four recurring obstacle-pattern signatures: traffic rush, cone slalom, barrier gate, and mixed double-beat.
- Pattern weighting now evolves by career sector, with richer combinations introduced in the later sectors.
- Advanced staggered hazards remain confined to blocked lanes; the selected safe lane and reachable-lane checks are preserved.
- Kept the existing speed curve, collision geometry, jump/brake physics, controls, scoring, and recovery-row cadence unchanged.
- Python 3.13 `py_compile` passed; Windows PyInstaller 6.22.3 build completed successfully.
- Desktop EXE: `C:\\Users\\Dell\\OneDrive\\Desktop\\AgentZare_GalacticRunner_2_5_3.exe` (27,242,080 bytes).
- Desktop EXE SHA-256: `DB8C9F4AF26514641B25E5713CB2A97C4B866222877B9633620845BB57887B9A`.
- Manual gameplay validation of late-sector difficulty, obstacle readability, and fairness remains pending.

## [2.5.2] - 2026-12-01
- Refined mobile touch controls with explicit jump-button pressed feedback and a stronger brake pressed pulse.
- Jump control now has distinct ready and cooldown/airborne visual states, including a muted unavailable appearance.
- Tightened brake and jump touch hitboxes to match the visible circular controls, reducing accidental jump activation from the former broad lower-right screen region.
- Preserved keyboard controls, jump physics, braking behavior, scoring, obstacle timing, and gameplay balance.
- Python `py_compile` passed and Windows PyInstaller build completed successfully (exit code 0).
- Desktop EXE: `C:\\Users\\Dell\\OneDrive\\Desktop\\AgentZare_GalacticRunner_2_5_2.exe` (27,242,253 bytes).
- Desktop EXE SHA-256: `DF86DDB02E768604E8EF2DDB254C959D613544F876F154921CC226E748E38F7B`.
- Manual touch-device validation and FPS comparison are pending.

## [2.5.1] - 2026-12-01
- Added a new illuminated Persian direction sign reading «سه‌راه افسریه» in the distant city skyline, positioned between the MOTEL and SARA storefront signs.
- Reused the existing right-to-left Persian shaping and scaling path so the lettering remains legible without introducing garbled glyphs.
- No gameplay physics, collision geometry, obstacle timing, or scoring values changed.
- Python `py_compile` and local Windows PyInstaller build completed successfully (exit code 0).
- Desktop EXE: `C:\\Users\\Dell\\OneDrive\\Desktop\\AgentZare_GalacticRunner_2_5_1.exe` (27,240,661 bytes).
- Desktop EXE SHA-256: `1D01ED7D829275785AD757E32098B8912C23B1BF3296A3B13DDE29F3BA1F8EED`.
- Latest local Windows PyInstaller rebuild completed successfully (exit code 0); updated executable copied to the desktop.
- Manual in-game visual validation of the new distant sign is pending.

## [2.49] - 2026-12-01
- Added context-aware HUD notification colors for sector clears, route events, event completions, perfect jumps, near misses, nitro activation, achievements, and mission rewards.
- Route-event notices use distinct meteor, nebula, and energy colors; sector-clear notices inherit the current sector palette.
- No gameplay physics, collision geometry, obstacle timing, or scoring values changed.
- Python compile-check and Windows EXE build completed successfully (exit code 0).
- Desktop EXE SHA-256: `9C66E333ECB2FE49B43C1A2F8E763673BAAB002022F713C34C5FA527164DA914`.
- Manual HUD readability check: user confirmed the 2.49 notifications are OK.

## [2.48] - 2026-12-01
- Added six distinct career-sector visual identities: ion blue, emerald, solar gold, plasma orange, magenta, and cosmic violet.
- Sector accents now coordinate the horizon haze, road-edge glow, reflective guardrail studs, curve warning boards, and roadside lamps.
- Added a preallocated translucent horizon layer; the new visuals do not change collision geometry, obstacle timing, or difficulty balance.
- Fixed a guardrail-rendering initialization issue found during first launch; recompiled, rebuilt, and relaunched successfully.
- Local Windows EXE copied to the desktop and startup process confirmed responsive. Local SHA-256: `BE0A4E0DB7A1F1FA86C66566505B0FB503A4FA83289971E42B32A069DFF283BF`.
- GitHub Actions run `46515845983` completed successfully: compile-check, Windows EXE build, SHA-256 verification, and artifact upload. CI EXE SHA-256: `8CCC842C036F5A6A12E71054B55B0FF67D776BBAE4902F0B4D6043C28D60D6B1`.
- Manual visual/gameplay validation of all six sector transitions remains pending.

## [2.47] - 2026-12-01
- Added timed route events: Meteor Shower, Nebula Fog, and Energy Field.
- Meteor Shower adds non-colliding cinematic streaks; Nebula Fog adds a subtle atmospheric overlay and slight speed reduction; Energy Field adds animated traces and a modest speed increase.
- Survive a complete event to earn a completion bonus; events are distance-spaced and do not introduce unavoidable collision hazards.
- Reused preallocated overlay surfaces to keep event rendering lightweight.
- Local `py_compile` and PyInstaller Windows EXE build succeeded; the 2.47 executable was copied to the desktop and its process launch was confirmed. Local EXE SHA-256: `896887A5E89EEA93C259979EB5340C7124A71704659F45A323EFE4EC465E44ED`.
- GitHub Actions run `46514594805` completed successfully, including compile-check, Windows EXE packaging, SHA-256 verification, and artifact upload. CI EXE SHA-256: `BDE6489E4E94E22441FD34EB56BEFE6C4C986175C207BE79A06177BFFFA1F035`.
- Manual gameplay validation of all three route events remains pending.

> Manual testing is required to confirm event readability, event timing, and performance on the target desktop.

## [2.46] - 2026-12-01
- Added adaptive lane-pressure AI that tracks the rider's recent lane preference with a short-decay memory.
- Obstacle lane selection now uses weighted sampling to challenge repeated lane-camping while preserving a reachable safe route.
- Advanced staggered hazard combos scale modestly with observed camping pressure; no fixed lane is permanently targeted.
- Local `py_compile` and PyInstaller Windows EXE build succeeded; the 2.46 executable was copied to the desktop and its process launch was confirmed. GitHub Actions verification and manual gameplay validation remain pending.

> Manual testing is required to confirm the new adaptive patterns feel varied, readable, and fair across all six difficulty sectors.

