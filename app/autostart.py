"""Arranque automatico de TraduChat con Windows (clave Run del usuario; no necesita permisos de administrador)."""
import os
import sys
import winreg

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE = "TraduChat"
SERVICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "servicio.py")


def interpreter():
    """pythonw no abre ventana de consola."""
    windowless = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return windowless if os.path.exists(windowless) else sys.executable


def frozen():
    """True dentro de TraduChat.exe (PyInstaller): no hay intérprete ni servicio.py, el propio .exe es el programa."""
    return bool(getattr(sys, "frozen", False))


def command():
    if frozen():
        return f'"{sys.executable}" --tray'
    return f'"{interpreter()}" "{SERVICE}" --tray'


def registered(key=RUN_KEY):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
            value, _ = winreg.QueryValueEx(handle, VALUE)
    except OSError:
        return None
    return value if isinstance(value, str) else None


def is_enabled(key=RUN_KEY):
    value = registered(key)
    if value is None:
        return False
    value = value.lower()
    return "servicio.py" in value or "traduchat.exe" in value or (
        frozen() and os.path.basename(sys.executable).lower() in value)


def refresh(key=RUN_KEY):
    """Si el .exe ya estaba registrado pero se movió de carpeta, apunta el arranque a la ruta actual."""
    if frozen() and is_enabled(key) and registered(key) != command():
        return set_enabled(True, key)
    return False


def set_enabled(enabled, key=RUN_KEY):
    """True si, al terminar, el arranque automatico queda como se pidio."""
    try:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
            if enabled:
                winreg.SetValueEx(handle, VALUE, 0, winreg.REG_SZ, command())
            else:
                try:
                    winreg.DeleteValue(handle, VALUE)
                except FileNotFoundError:
                    pass
    except OSError:
        return False
    return is_enabled(key) == bool(enabled)
