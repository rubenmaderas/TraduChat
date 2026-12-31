"""Genera los zips de TraduChat en dist\\.

  TraduChat-<version>.zip      solo el addon: es lo unico que se sube a CurseForge (sin .bat, .py ni ejecutables)
  TraduChat-App-<version>.zip  la app de Windows que el jugador descarga aparte (GitHub, etc.)

Uso:  python empaquetar.py             los zips
      python empaquetar.py --release   ademas SHA256SUMS y la version publicada en GitHub (necesita gh y dist\\TraduChat.exe)
"""
import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ADDON = ROOT / "addon" / "TraduChat"
APP_FILES = [
    "app/bridge.py", "app/contexto.py", "app/injector.py", "app/servicio.py", "app/traduchat.py", "app/translate.py",
    "app/tray.py", "app/autostart.py", "app/ajustes.py", "app/traduchat_exe.py", "app/version.py",
    "app/addon_setup.py", "app/memoria.py", "app/updater.py", "app/mantenimiento.py", "app/voz.py",
    "app/iconos/traduchat.ico", "app/iconos/ok.ico", "app/iconos/wait.ico", "app/iconos/warn.ico",
    "iniciar.bat", "iniciar_consola.bat", "iniciar_ventana.bat", "ajustes.bat", "diagnostico.bat", "README.md",
]
# CurseForge solo acepta contenido de addon: nada ejecutable ni scripts
ADDON_ALLOWED = {".lua", ".toc", ".xml", ".tga", ".blp", ".ttf", ".ogg", ".mp3", ".wav", ".txt", ".md"}


def version(addon=ADDON):
    toc = next(addon.glob("*.toc")).read_text(encoding="utf-8")
    return re.search(r"^##\s*Version:\s*(\S+)", toc, re.M).group(1)


def app_version(root=ROOT):
    return re.search(r'^VERSION\s*=\s*"([^"]+)"', (root / "app" / "version.py").read_text(encoding="utf-8"),
                     re.M).group(1)


def addon_files(addon=ADDON):
    files = sorted(p for p in addon.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    bad = [p.name for p in files if p.suffix.lower() not in ADDON_ALLOWED]
    if bad:
        raise SystemExit("el addon contiene ficheros no permitidos en CurseForge: " + ", ".join(bad))
    return files


def build(out, addon=ADDON, root=ROOT):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ver = version(addon)
    if addon == ADDON and app_version(root) != ver:
        raise SystemExit(f"la version del addon ({ver}) y la de app/version.py ({app_version(root)}) no coinciden")
    addon_zip, app_zip = out / f"TraduChat-{ver}.zip", out / f"TraduChat-App-{ver}.zip"
    with zipfile.ZipFile(addon_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for f in addon_files(addon):
            z.write(f, Path(addon.name) / f.relative_to(addon))
    with zipfile.ZipFile(app_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in APP_FILES:
            z.write(root / rel, "TraduChat-App/" + rel)
        # la app instala el addon por ti: viaja dentro, en addon/TraduChat
        for f in addon_files(addon):
            z.write(f, "TraduChat-App/addon/" + addon.name + "/" + f.relative_to(addon).as_posix())
        # el README de la app enlaza las capturas con rutas relativas
        for shot in sorted((root / "assets" / "capturas").glob("*.png")):
            z.write(shot, "TraduChat-App/assets/capturas/" + shot.name)
    return addon_zip, app_zip


def sums(files):
    """Contenido de SHA256SUMS (formato de sha256sum): la app comprueba con él el .exe que descarga."""
    return "".join(f"{hashlib.sha256(Path(f).read_bytes()).hexdigest()}  {Path(f).name}\n" for f in files)


def notes(ver, readme=ROOT / "README.md"):
    """Las novedades de esa versión, sacadas del README."""
    text = readme.read_text(encoding="utf-8")
    match = re.search(rf"^(#+) Novedades de la {re.escape(ver)}[ \t]*(?:\([^\n]*\))?[ \t]*$(.*?)(?=^#{{1,3}} |\Z)",
                      text, re.M | re.S)
    return match.group(2).strip() if match else f"TraduChat {ver}"


def release(root=ROOT, run=subprocess.run):
    dist = root / "dist"
    ver = version()
    files = [dist / "TraduChat.exe", *build(dist)]
    missing = [f.name for f in files if not f.exists()]
    if missing:
        raise SystemExit("falta " + ", ".join(missing) + ": ejecuta antes python construir_exe.py")
    (dist / "SHA256SUMS").write_text(sums(files), encoding="utf-8")
    (dist / "NOTAS.md").write_text(notes(ver), encoding="utf-8")
    cmd = ["gh", "release", "create", f"v{ver}", "--title", f"TraduChat {ver}", "--notes-file",
           str(dist / "NOTAS.md"), *map(str, files), str(dist / "SHA256SUMS")]
    return run(cmd, cwd=root).returncode


if __name__ == "__main__":
    if "--release" in sys.argv[1:]:
        sys.exit(release())
    for z in build(ROOT / "dist"):
        print(z.relative_to(ROOT), f"{z.stat().st_size // 1024} KB")
    sys.exit(0)
