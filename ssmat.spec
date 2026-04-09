# ssmat.spec
# ==========
# PyInstaller spec file for SSMAT.
#
# Build command (run from the ssmat/ project root):
#   pyinstaller ssmat.spec
#
# Output:
#   dist/SSMAT.exe   ← single portable executable
#
# Notes:
#   - --onefile mode: everything bundled into one .exe
#   - --windowed / --noconsole: no black console window on launch
#   - The SQLite database is stored in %APPDATA%\SSMAT\ at runtime,
#     NOT inside the bundle, so data survives app updates.

import sys
from pathlib import Path

block_cipher = None

# Collect all source files from the project
a = Analysis(
    ['main.py'],                        # Entry point
    pathex=[str(Path('.').resolve())],  # Project root on sys.path
    binaries=[],
    datas=[],                           # No extra data files needed
    hiddenimports=[
        # bcrypt uses cffi under the hood — include it explicitly
        'bcrypt',
        '_cffi_backend',
        # PyQt5 modules that PyInstaller may miss on some systems
        'PyQt5',
        'PyQt5.QtWidgets',
        'PyQt5.QtCore',
        'PyQt5.QtGui',
        'PyQt5.sip',
        # sqlite3 is stdlib but list it anyway
        'sqlite3',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclude large unused packages to keep .exe smaller
        'tkinter',
        'matplotlib',
        'numpy',
        'PIL',
        'pandas',
        'scipy',
        'IPython',
        'jupyter',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=block_cipher,
)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='SSMAT',               # Output filename: SSMAT.exe
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,                   # Compress with UPX if available (smaller .exe)
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,              # No console window (windowed app)
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # icon='assets/icon.ico',   # Uncomment and add icon.ico to enable custom icon
)
