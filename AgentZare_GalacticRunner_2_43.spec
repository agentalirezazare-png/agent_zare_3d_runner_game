# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['agent_zare_3d_runner_cinematic_2_43.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['arabic_reshaper', 'bidi.algorithm'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='AgentZare_GalacticRunner_2_43',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

[executed on device: DESKTOP-SH6Q82J (12ab8d92-1c24-4925-8315-894375ef6cd0)]