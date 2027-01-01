"""Encuentra las carpetas de AddOns de WoW e instala o actualiza el addon TraduChat que viaja dentro de la app.

Nunca pisa una versión mayor (por ejemplo, la de CurseForge) y guarda una copia (TraduChat.bak) antes de sobrescribir.
Uso suelto:  python app\\addon_setup.py [carpeta de WoW o de AddOns]   (sin carpeta, las que encuentre)
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import version as ver  # noqa: E402

NAME = "TraduChat"
FLAVORS = ("_retail_", "_classic_", "_classic_era_", "_forever_", "_ptr_", "_beta_", "_anniversary_")
STANDARD_ROOTS = (r"C:\Program Files (x86)\World of Warcraft", r"C:\Program Files\World of Warcraft")
REGISTRY_KEYS = (r"SOFTWARE\WOW6432Node\Blizzard Entertainment\World of Warcraft",
                 r"SOFTWARE\Blizzard Entertainment\World of Warcraft")
STATE_PATH = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "TraduChat", "estado.json")


def bundled_addon():
    """Carpeta del addon que lleva la app: dentro del .exe (PyInstaller) o junto al código fuente; None si no hay."""
    bases = [getattr(sys, "_MEIPASS", None), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
    for base in bases:
        if base:
            path = os.path.join(base, "addon", NAME)
            if os.path.isfile(os.path.join(path, NAME + ".toc")):
                return path
    return None


def toc_version(folder):
    """Versión del .toc de un addon instalado: (1, 11, 0); () si no está o no se lee."""
    try:
        with open(os.path.join(folder, NAME + ".toc"), encoding="utf-8-sig") as fh:
            match = re.search(r"^##\s*Version:\s*(\S+)", fh.read(), re.M)
    except OSError:
        return ()
    return ver.parse(match.group(1)) if match else ()


def toc_files(folder):
    """Ficheros que carga el .toc de un addon (las líneas que no son comentarios), en minúsculas."""
    try:
        with open(os.path.join(folder, NAME + ".toc"), encoding="utf-8-sig") as fh:
            return {line.strip().lower() for line in fh if line.strip() and not line.lstrip().startswith("#")}
    except OSError:
        return set()


def needs_restart(folder):
    """Tras actualizar en una carpeta de AddOns: True si el .toc nuevo trae ficheros que la copia anterior
    (TraduChat.bak) no tenía. WoW lee la lista del .toc solo al arrancar, así que /reload no los cargaría."""
    old = toc_files(os.path.join(folder, NAME + ".bak"))
    return bool(old) and bool(toc_files(os.path.join(folder, NAME)) - old)


def addons_dir(path):
    """De una carpeta de WoW (o de su Wow.exe, o ya de AddOns) a su Interface\\AddOns; None si no parece WoW."""
    if not path:
        return None
    path = os.path.normpath(path)
    if os.path.isfile(path):
        path = os.path.dirname(path)
    if os.path.basename(path).lower() == "addons" and os.path.isdir(path):
        return path
    candidate = os.path.join(path, "Interface", "AddOns")
    if os.path.isdir(candidate):
        return candidate
    # una instalación recién hecha aún no tiene Interface: vale si al lado está el ejecutable del juego
    try:
        names = [n.lower() for n in os.listdir(path)]
    except OSError:
        return None
    if any(n.startswith("wow") and n.endswith(".exe") and "launcher" not in n for n in names):
        return candidate
    return None


def registry_roots():
    try:
        import winreg
    except ImportError:
        return []
    roots = []
    for key in REGISTRY_KEYS:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
                roots.append(winreg.QueryValueEx(handle, "InstallPath")[0])
        except OSError:
            continue
    return roots


def expand_root(root):
    """Una carpeta de WoW con varias versiones (_retail_, _forever_...) da una entrada por versión."""
    out = []
    for flavor in FLAVORS:
        found = addons_dir(os.path.join(root, flavor))
        if found:
            out.append(found)
    found = addons_dir(root)
    if found:
        out.append(found)
    if os.path.basename(os.path.normpath(root)).lower() in FLAVORS:
        found = addons_dir(os.path.dirname(os.path.normpath(root)))
        if found:
            out.append(found)
    return out


def load_state(path=STATE_PATH):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(state, path=STATE_PATH):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def find_dirs(process_exe="", state=None, roots=None, registry=registry_roots):
    """Carpetas de AddOns: la del WoW abierto, las ya usadas, las del registro y las rutas estándar. Sin repetir."""
    state = load_state() if state is None else state
    found = []
    for path in [addons_dir(process_exe)] + list(state.get("dirs", {})):
        if path and os.path.isdir(os.path.dirname(path)):
            found.append(path)
    for root in list(registry()) + list(STANDARD_ROOTS if roots is None else roots):
        found.extend(expand_root(root))
    seen, out = set(), []
    for path in found:
        key = os.path.normcase(os.path.normpath(path))
        if key not in seen:
            seen.add(key)
            out.append(os.path.normpath(path))
    return out


def status(folder, bundled):
    """missing | older | same | newer: el addon instalado en esa carpeta de AddOns frente al que lleva la app."""
    have = toc_version(os.path.join(folder, NAME))
    want = toc_version(bundled)
    if not have:
        return "missing"
    if have < want:
        return "older"
    return "same" if have == want else "newer"


def install(folder, bundled):
    """Copia el addon a folder\\TraduChat. Lo anterior queda en TraduChat.bak. (True, "") o (False, motivo)."""
    target = os.path.join(folder, NAME)
    staging, backup = target + ".new", target + ".bak"
    try:
        os.makedirs(folder, exist_ok=True)
        shutil.rmtree(staging, ignore_errors=True)
        shutil.copytree(bundled, staging, ignore=shutil.ignore_patterns("__pycache__"))
        if os.path.isdir(target):
            shutil.rmtree(backup, ignore_errors=True)
            os.replace(target, backup)
        os.replace(staging, target)
        return True, ""
    except PermissionError:
        shutil.rmtree(staging, ignore_errors=True)
        return False, ("Windows no deja escribir en esa carpeta. Cierra WoW, o abre TraduChat como administrador "
                       "una vez, o da permiso de escritura a la carpeta del juego.")
    except OSError as exc:
        shutil.rmtree(staging, ignore_errors=True)
        return False, str(exc)


def sync(dirs, bundled, ask, state, log=print):
    """Instala donde falta (si `ask` dice que sí, una sola vez por carpeta) y actualiza donde es más antiguo.
    Devuelve [(carpeta, "instalado"|"actualizado"|error)]."""
    done = []
    known = state.setdefault("dirs", {})
    for folder in dirs:
        state_now = status(folder, bundled)
        if state_now in ("same", "newer"):
            known.setdefault(folder, "yes")
            continue
        if state_now == "missing":
            answer = known.get(folder)
            if answer is None:
                answer = "yes" if ask(folder) else "no"
                known[folder] = answer
            if answer != "yes":
                continue
        ok, why = install(folder, bundled)
        verb = "instalado" if state_now == "missing" else "actualizado"
        log(f"addon {verb} en {folder}" if ok else f"no se pudo instalar el addon en {folder}: {why}")
        done.append((folder, verb if ok else why))
        if ok:
            known[folder] = "yes"
    return done


def pick_folder():
    """Ventana para elegir la carpeta de WoW (tkinter, en su propio proceso)."""
    import tkinter
    from tkinter import filedialog
    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    path = filedialog.askdirectory(title="Carpeta de World of Warcraft (la que tiene Wow.exe)")
    root.destroy()
    return path


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    bundled = bundled_addon()
    if not bundled:
        print("Esta copia de TraduChat no lleva el addon dentro.")
        return 1
    state = load_state()
    if "--elegir" in argv:
        chosen = pick_folder()
        argv = [chosen] if chosen else []
        if not chosen:
            return 0
    paths = [a for a in argv if not a.startswith("--")]
    if paths:
        dirs = [d for d in (addons_dir(p) for p in paths) if d]
        if not dirs:
            print("Eso no parece una carpeta de WoW (no tiene Wow.exe ni Interface\\AddOns).")
            return 1
        for d in dirs:
            state.setdefault("dirs", {})[d] = "yes"
    else:
        dirs = find_dirs(state=state)
    if not dirs:
        print("No he encontrado WoW. Indica la carpeta:  addon_setup.py \"C:\\ruta\\de\\WoW\"")
        return 1
    results = sync(dirs, bundled, lambda folder: True, state)
    save_state(state)
    for folder in dirs:
        print(f"{folder}: {status(folder, bundled)}")
    print("Reinicia el juego (o /reload si ya lo tenías) para cargar el addon.")
    return 0 if all(r[1] in ("instalado", "actualizado") for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
