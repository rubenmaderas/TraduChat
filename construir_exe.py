"""Genera dist\\TraduChat.exe con PyInstaller: la app en un solo fichero, sin Python ni .bat.

Uso:  python -m pip install pyinstaller
      python construir_exe.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def command(root=ROOT):
    app, work = root / "app", root / "build"
    return [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--noconsole",
            "--name", "TraduChat", "--icon", str(app / "iconos" / "traduchat.ico"),
            "--add-data", f"{app / 'iconos'};iconos", "--add-data", f"{root / 'addon' / 'TraduChat'};addon/TraduChat",
            "--paths", str(app),
            "--distpath", str(root / "dist"), "--workpath", str(work), "--specpath", str(work),
            str(app / "traduchat_exe.py")]


def build(root=ROOT, run=subprocess.run):
    try:
        done = run(command(root))
    finally:
        shutil.rmtree(root / "build", ignore_errors=True)
    return done.returncode


if __name__ == "__main__":
    code = build()
    if code == 0:
        exe = ROOT / "dist" / "TraduChat.exe"
        print(exe.relative_to(ROOT), f"{exe.stat().st_size // 1024} KB")
    sys.exit(code)
