# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for building ZERO-DAY PROTOCOL on Windows

block_cipher = None

a = Analysis(
    ['../main_pygame.py'],
    pathex=['..'],
    binaries=[],
    datas=[
        ('../assets', 'assets'),
        ('../locales', 'locales'),
        ('../content', 'content'),
        ('../game', 'game'),
        ('../app', 'app'),
    ],
    hiddenimports=['yaml', 'pygame', 'PIL'],
    hookspath=[],
    runtime_hooks=[],
    excludes=['PySide6', 'tkinter'],
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ZeroDayProtocol',
    debug=False,
    strip=False,
    upx=True,
    console=False,
    icon='../assets/logo/zero_day_logo.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='ZeroDayProtocol',
)
