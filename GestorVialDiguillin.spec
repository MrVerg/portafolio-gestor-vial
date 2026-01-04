# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['backend\\server.py'],
    pathex=[],
    binaries=[],
    datas=[('public', 'public'), ('scripts', 'scripts')],
    hiddenimports=['mop_api', 'etl_pipeline', 'extract_gg', 'requests', 'openpyxl', 'pandas'],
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
    name='GestorVialDiguillin',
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
