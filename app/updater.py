"""Busca una versión nueva de TraduChat en GitHub Releases y, en el .exe, la descarga, la comprueba y se reemplaza.

El .exe en marcha no se puede borrar pero sí renombrar: se aparta como TraduChat.exe.old, se pone el nuevo en su
sitio, se arranca y este proceso se cierra. El .old se borra en el siguiente arranque."""
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from collections import namedtuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import version as ver  # noqa: E402

API = f"https://api.github.com/repos/{ver.REPO}/releases/latest"
EXE_NAME, SUMS_NAME = "TraduChat.exe", "SHA256SUMS"
USER_AGENT = f"TraduChat/{ver.VERSION} (+https://github.com/{ver.REPO})"

Release = namedtuple("Release", "version tag page exe_url sums_url")


class UpdateError(Exception):
    pass


def fetch(url, timeout=20):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/octet-stream, "
                                                   "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return resp.read()
    except OSError as exc:
        raise UpdateError(f"sin conexión con GitHub: {exc}") from exc


def latest(get=fetch):
    """La última versión publicada, o None si no se pudo saber."""
    try:
        data = json.loads(get(API))
    except (UpdateError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("draft") or data.get("prerelease"):
        return None
    tag = str(data.get("tag_name") or "")
    number = ver.parse(tag)
    if not number:
        return None
    assets = {a.get("name"): a.get("browser_download_url") for a in data.get("assets") or [] if isinstance(a, dict)}
    return Release(number, tag, data.get("html_url") or ver.RELEASES, assets.get(EXE_NAME), assets.get(SUMS_NAME))


def is_newer(release, current=ver.VERSION):
    return bool(release) and release.version > ver.parse(current)


def expected_hash(sums, name=EXE_NAME):
    for line in sums.decode("utf-8", "replace").splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == name and len(parts[0]) == 64:
            return parts[0].lower()
    return None


def download(release, folder, get=fetch):
    """Descarga el .exe nuevo junto al actual (TraduChat.exe.new) y comprueba su SHA-256. Devuelve la ruta."""
    if not release.exe_url or not release.sums_url:
        raise UpdateError("la versión publicada no trae el .exe o su suma de comprobación")
    want = expected_hash(get(release.sums_url))
    if not want:
        raise UpdateError("SHA256SUMS no trae la suma de TraduChat.exe")
    data = get(release.exe_url, timeout=120)
    if hashlib.sha256(data).hexdigest() != want:
        raise UpdateError("la descarga no coincide con su suma de comprobación; no se instala")
    path = os.path.join(folder, EXE_NAME + ".new")
    with open(path, "wb") as fh:
        fh.write(data)
    return path


def apply(new_path, exe, launch=subprocess.Popen):
    """Pone el .exe nuevo en el sitio del actual y lo arranca con --updated. El llamante debe salir después."""
    old = exe + ".old"
    try:
        if os.path.exists(old):
            os.remove(old)
    except OSError:
        pass
    try:
        os.replace(exe, old)
    except OSError as exc:
        raise UpdateError(f"no se pudo apartar el .exe actual: {exc}") from exc
    try:
        os.replace(new_path, exe)
    except OSError as exc:
        os.replace(old, exe)
        raise UpdateError(f"no se pudo poner el .exe nuevo: {exc}") from exc
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")  # el nuevo proceso no debe usar nuestra carpeta temporal
    launch([exe, "--updated"], creationflags=0x08000000, env=env)


def cleanup(exe):
    """Borra el .exe viejo que dejó una actualización anterior."""
    for leftover in (exe + ".old", exe + ".new"):
        try:
            os.remove(leftover)
        except OSError:
            pass
