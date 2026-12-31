"""Escribe texto en la ventana activa (SendInput Unicode) y maneja el portapapeles de Windows."""
import ctypes
import time
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 0x0002, 0x0004
VK_RETURN = 0x0D
CF_UNICODETEXT, GMEM_MOVEABLE = 13, 0x0002
ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class _InputUnion(ctypes.Union):
    # MOUSEINPUT es el miembro mas grande: sin el, sizeof(INPUT) seria incorrecto y SendInput fallaria
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _InputUnion)]


user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT
user32.GetForegroundWindow.restype = wintypes.HWND
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.SetClipboardData.restype = wintypes.HANDLE
user32.GetClipboardData.argtypes = [wintypes.UINT]
user32.GetClipboardData.restype = wintypes.HANDLE
kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]


def _send_units(units):
    """units: lista de (unidad UTF-16, es_pulsacion). Devuelve cuantos eventos acepto Windows."""
    events = (INPUT * len(units))()
    for event, (unit, down) in zip(events, units):
        event.type = INPUT_KEYBOARD
        event.ki.wScan = unit
        event.ki.dwFlags = KEYEVENTF_UNICODE | (0 if down else KEYEVENTF_KEYUP)
    return user32.SendInput(len(units), events, ctypes.sizeof(INPUT))


def type_text(text, send=_send_units, chunk=32, pause=0.004):
    """Teclea `text` como si se escribiera. True si Windows acepto todos los eventos.

    Falla (False) si la ventana activa se ejecuta con mas privilegios que esta app (UIPI).
    """
    raw = text.encode("utf-16-le")
    units = [int.from_bytes(raw[i:i + 2], "little") for i in range(0, len(raw), 2)]
    events = [(u, down) for u in units for down in (True, False)]
    step = chunk * 2
    for start in range(0, len(events), step):
        batch = events[start:start + step]
        if send(batch) != len(batch):
            return False
        if pause and start + step < len(events):
            time.sleep(pause)
    return True


def press_enter(send=None):
    """Pulsa y suelta Intro (tecla real, no Unicode). True si Windows acepto los dos eventos."""
    events = (INPUT * 2)()
    for event, flags in zip(events, (0, KEYEVENTF_KEYUP)):
        event.type = INPUT_KEYBOARD
        event.ki.wVk = VK_RETURN
        event.ki.wScan = 0x1C
        event.ki.dwFlags = flags
    return (send or user32.SendInput)(2, events, ctypes.sizeof(INPUT)) == 2


def foreground_is(hwnd):
    return bool(hwnd) and (user32.GetForegroundWindow() or 0) == hwnd


def _open_clipboard(retries=20):
    for _ in range(retries):
        if user32.OpenClipboard(None):
            return True
        time.sleep(0.01)
    return False


def set_clipboard(text):
    data = (text + "\0").encode("utf-16-le")
    if not _open_clipboard():
        return False
    try:
        user32.EmptyClipboard()
        handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        if not handle:
            return False
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            kernel32.GlobalFree(handle)
            return False
        ctypes.memmove(ptr, data, len(data))
        kernel32.GlobalUnlock(handle)
        if not user32.SetClipboardData(CF_UNICODETEXT, handle):
            kernel32.GlobalFree(handle)
            return False
        return True
    finally:
        user32.CloseClipboard()


def get_clipboard():
    if not _open_clipboard():
        return None
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return None
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return None
        try:
            return ctypes.wstring_at(ptr)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def beep():
    user32.MessageBeep(0x40)
