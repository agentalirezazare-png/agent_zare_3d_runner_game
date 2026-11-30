# Changelog

## [2.43] - 2026-11-30
- Reworked overhead gantry boards to use a single large, high-contrast brand line and remove tiny perspective subtitles.
- Corrected Persian neon sign source strings with explicit Unicode escapes, including the Afsariyeh label.
- Made the PyInstaller spec portable by removing a developer-machine-specific font directory dependency.
- Built locally with Python 3.13, Pygame 2.6.1 and PyInstaller; compile check and EXE packaging succeeded.
- Local Windows EXE SHA-256: `A928D3AEE54326BCE12C389D0068BD3CEAC5CF050B67DB107C3B953B7B312B13`.

> Manual gameplay and visual validation of the revised overhead signs are still pending.

## [2.38] - 2026-11-30
- Three-layer procedural motorcycle engine loop with dynamic blending.
- Rising rev sound when boost/special mode activates.
- Persistent crash diagnostics in the user's application data directory.

### CI verification
- GitHub Actions run completed successfully for 2.38.
- Artifact: `AgentZare-EXE-2.38`.
- CI executable SHA-256: `2308B7F6C08B7ABCB0008C8AC6F99EE9DB39249DF17A7F280306A7A6B3E734F0`.
