"""Icono de TraduChat junto al reloj (area de notificacion), solo con ctypes: estado, ajustes, arranque y salir."""
import ctypes
import os
import threading
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

WM_NULL, WM_DESTROY, WM_CLOSE, WM_COMMAND, WM_APP = 0x0000, 0x0002, 0x0010, 0x0111, 0x8000
WM_LBUTTONUP, WM_LBUTTONDBLCLK, WM_RBUTTONUP = 0x0202, 0x0203, 0x0205
CALLBACK_MSG, REFRESH_MSG, BALLOON_MSG = WM_APP + 1, WM_APP + 2, WM_APP + 3
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 1, 2, 4, 0x10
NIIF_INFO = 1
MF_STRING, MF_GRAYED, MF_DISABLED, MF_CHECKED, MF_SEPARATOR = 0, 1, 2, 8, 0x800
TPM_RIGHTBUTTON = 2
IMAGE_ICON, LR_LOADFROMFILE, SM_CXSMICON = 1, 0x10, 49
ID_SETTINGS, ID_AUTOSTART, ID_LOG, ID_QUIT = 101, 102, 103, 104
ID_EXTRA = 200  # entradas que añade el servicio (addon, actualizaciones, caché): 200, 201...

COLORS = {"ok": (46, 158, 91), "wait": (122, 127, 135), "warn": (217, 138, 27)}
ICON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "iconos")


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HANDLE), ("hIcon", wintypes.HANDLE),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HANDLE),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]


class GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
                ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HANDLE),
                ("szTip", ctypes.c_wchar * 128), ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD),
                ("szInfo", ctypes.c_wchar * 256), ("uTimeout", wintypes.UINT), ("szInfoTitle", ctypes.c_wchar * 64),
                ("dwInfoFlags", wintypes.DWORD), ("guidItem", GUID), ("hBalloonIcon", wintypes.HANDLE)]


class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wintypes.BOOL), ("xHotspot", wintypes.DWORD), ("yHotspot", wintypes.DWORD),
                ("hbmMask", wintypes.HANDLE), ("hbmColor", wintypes.HANDLE)]


user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.RegisterClassW.restype = wintypes.ATOM
user32.UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HANDLE]
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND,
                                   wintypes.HANDLE, wintypes.HANDLE, ctypes.c_void_p]
user32.CreateWindowExW.restype = wintypes.HWND
user32.DestroyWindow.argtypes = [wintypes.HWND]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostQuitMessage.argtypes = [ctypes.c_int]
user32.CreatePopupMenu.restype = wintypes.HANDLE
user32.AppendMenuW.argtypes = [wintypes.HANDLE, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
user32.TrackPopupMenu.argtypes = [wintypes.HANDLE, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                  wintypes.HWND, ctypes.c_void_p]
user32.DestroyMenu.argtypes = [wintypes.HANDLE]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.CreateIconIndirect.argtypes = [ctypes.POINTER(ICONINFO)]
user32.CreateIconIndirect.restype = wintypes.HANDLE
user32.DestroyIcon.argtypes = [wintypes.HANDLE]
user32.LoadImageW.argtypes = [wintypes.HANDLE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int,
                              wintypes.UINT]
user32.LoadImageW.restype = wintypes.HANDLE
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
user32.RegisterWindowMessageW.restype = wintypes.UINT
shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
shell32.Shell_NotifyIconW.restype = wintypes.BOOL
gdi32.CreateBitmap.argtypes = [ctypes.c_int, ctypes.c_int, wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
gdi32.CreateBitmap.restype = wintypes.HANDLE
gdi32.DeleteObject.argtypes = [wintypes.HANDLE]
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HANDLE


def icon_pixels(color, size=32):
    """BGRA: cuadrado redondeado del color del estado con una T blanca."""
    r, g, b = color
    radius = size // 5
    pixels = bytearray(size * size * 4)
    for y in range(size):
        for x in range(size):
            dx = max(radius - x, x - (size - 1 - radius), 0)
            dy = max(radius - y, y - (size - 1 - radius), 0)
            if dx * dx + dy * dy > radius * radius:
                continue
            bar = size // 4 <= y < size // 4 + size // 8 and size // 4 <= x < size - size // 4
            stem = size // 4 <= y < size - size // 5 and size // 2 - size // 12 <= x < size // 2 + size // 12
            rgb = (255, 255, 255) if bar or stem else (r, g, b)
            i = (y * size + x) * 4
            pixels[i:i + 4] = bytes((rgb[2], rgb[1], rgb[0], 255))
    return bytes(pixels)


def load_icon(state, folder=None):
    """El icono de ese estado (app/iconos/<estado>.ico) al tamaño de la bandeja; None si no está o no se puede leer."""
    path = os.path.join(folder or ICON_DIR, state + ".ico")
    if not os.path.isfile(path):
        return None
    size = user32.GetSystemMetrics(SM_CXSMICON) or 16
    return user32.LoadImageW(None, path, IMAGE_ICON, size, size, LR_LOADFROMFILE) or None


def make_icon(color, size=32):
    color_bitmap = gdi32.CreateBitmap(size, size, 1, 32, icon_pixels(color, size))
    mask_bitmap = gdi32.CreateBitmap(size, size, 1, 1, bytes(size * size // 8))
    info = ICONINFO(True, 0, 0, mask_bitmap, color_bitmap)
    icon = user32.CreateIconIndirect(ctypes.byref(info))
    gdi32.DeleteObject(color_bitmap)
    gdi32.DeleteObject(mask_bitmap)
    return icon


class Tray:
    """Se crea y se ejecuta en el mismo hilo (el de los mensajes de Windows); el resto de metodos valen desde cualquiera."""

    def __init__(self, title="TraduChat", on_settings=None, on_log=None, get_autostart=None, set_autostart=None,
                 on_quit=None, items=None):
        self.title = title
        self.on_settings, self.on_log, self.on_quit = on_settings, on_log, on_quit
        self.get_autostart, self.set_autostart = get_autostart, set_autostart
        self.items = items  # () -> [(texto, marcado o None, función) o None para una raya], se pide al abrir el menú
        self._shown_items = []
        self._balloon = None
        self.state, self.text = "wait", title
        self.hwnd = None
        self.visible = False
        self.ready = threading.Event()
        self._icons = {}
        self._wndproc = WNDPROC(self._proc)
        self._class = f"TraduChatTray{os.getpid()}"
        self._taskbar = user32.RegisterWindowMessageW("TaskbarCreated")

    # ---- desde cualquier hilo

    def set_state(self, state, text):
        self.state, self.text = state if state in COLORS else "wait", text
        if self.hwnd:
            user32.PostMessageW(self.hwnd, REFRESH_MSG, 0, 0)

    def quit(self):
        if self.hwnd:
            user32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)

    def notify(self, title, text):
        """Aviso en globo junto al reloj (Windows lo muestra unos segundos)."""
        self._balloon = (title[:63], text[:255])
        if self.hwnd:
            user32.PostMessageW(self.hwnd, BALLOON_MSG, 0, 0)

    # ---- hilo de mensajes

    def _data(self, flags):
        data = NOTIFYICONDATAW()
        data.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        data.hWnd, data.uID, data.uFlags, data.uCallbackMessage = self.hwnd, 1, flags, CALLBACK_MSG
        data.hIcon = self._icon()
        data.szTip = f"{self.title}: {self.text}"[:127]
        return data

    def _icon(self):
        if self.state not in self._icons:
            # si faltan los .ico queda el cuadrado de color de siempre
            self._icons[self.state] = load_icon(self.state) or make_icon(COLORS[self.state])
        return self._icons[self.state]

    def _add(self):
        self.visible = bool(shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(self._data(NIF_MESSAGE | NIF_ICON | NIF_TIP))))

    def _refresh(self):
        if self.visible:
            shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self._data(NIF_ICON | NIF_TIP)))

    def _show_balloon(self):
        if not self.visible or not self._balloon:
            return
        data = self._data(NIF_INFO)
        data.szInfoTitle, data.szInfo = self._balloon
        data.dwInfoFlags = NIIF_INFO
        self._balloon = None
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(data))

    def _extra(self):
        try:
            return list(self.items()) if self.items else []
        except Exception:
            return []

    def _menu(self):
        menu = user32.CreatePopupMenu()
        autostart = bool(self.get_autostart and self.get_autostart())
        user32.AppendMenuW(menu, MF_STRING | MF_DISABLED | MF_GRAYED, 0, self.text[:80])
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        if self.on_settings:
            user32.AppendMenuW(menu, MF_STRING, ID_SETTINGS, "Configurar traductor…")
        if self.set_autostart:
            user32.AppendMenuW(menu, MF_STRING | (MF_CHECKED if autostart else 0), ID_AUTOSTART, "Iniciar con Windows")
        if self.on_log:
            user32.AppendMenuW(menu, MF_STRING, ID_LOG, "Ver registro")
        self._shown_items = self._extra()
        if self._shown_items:
            user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        for i, item in enumerate(self._shown_items):
            if item is None:
                user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
                continue
            label, checked, _ = item
            user32.AppendMenuW(menu, MF_STRING | (MF_CHECKED if checked else 0), ID_EXTRA + i, label)
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(menu, MF_STRING, ID_QUIT, "Salir de TraduChat")
        point = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(point))
        user32.SetForegroundWindow(self.hwnd)  # sin esto el menu no se cierra al hacer clic fuera
        user32.TrackPopupMenu(menu, TPM_RIGHTBUTTON, point.x, point.y, 0, self.hwnd, None)
        user32.PostMessageW(self.hwnd, WM_NULL, 0, 0)
        user32.DestroyMenu(menu)

    def _command(self, item):
        if item == ID_SETTINGS and self.on_settings:
            self.on_settings()
        elif item == ID_AUTOSTART and self.set_autostart:
            self.set_autostart(not (self.get_autostart and self.get_autostart()))
        elif item == ID_LOG and self.on_log:
            self.on_log()
        elif item == ID_QUIT:
            user32.DestroyWindow(self.hwnd)
        elif 0 <= item - ID_EXTRA < len(self._shown_items) and self._shown_items[item - ID_EXTRA]:
            # en otro hilo: lo que hagan (descargas, copiar carpetas, preguntas) no debe congelar el icono
            threading.Thread(target=self._shown_items[item - ID_EXTRA][2], daemon=True).start()

    def _proc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == CALLBACK_MSG:
                if lparam in (WM_RBUTTONUP, WM_LBUTTONUP):
                    self._menu()
                elif lparam == WM_LBUTTONDBLCLK and self.on_settings:
                    self.on_settings()
                return 0
            if msg == REFRESH_MSG:
                self._refresh()
                return 0
            if msg == BALLOON_MSG:
                self._show_balloon()
                return 0
            if msg == WM_COMMAND:
                self._command(wparam & 0xFFFF)
                return 0
            if msg == self._taskbar:  # el explorador se reinicio: el icono hay que volver a ponerlo
                self._add()
                return 0
            if msg == WM_CLOSE:
                user32.DestroyWindow(hwnd)
                return 0
            if msg == WM_DESTROY:
                if self.visible:
                    shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._data(0)))
                    self.visible = False
                user32.PostQuitMessage(0)
                return 0
        except Exception:  # una excepcion no puede cruzar la devolucion de llamada a Windows
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def create(self):
        instance = kernel32.GetModuleHandleW(None)
        wc = WNDCLASSW()
        wc.lpfnWndProc, wc.hInstance, wc.lpszClassName = self._wndproc, instance, self._class
        if not user32.RegisterClassW(ctypes.byref(wc)):
            return False
        self.hwnd = user32.CreateWindowExW(0, self._class, self.title, 0, 0, 0, 0, 0, None, None, instance, None)
        if not self.hwnd:
            return False
        self._add()
        self.ready.set()
        return self.visible

    def loop(self):
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def close(self):
        for icon in self._icons.values():
            user32.DestroyIcon(icon)
        self._icons.clear()
        user32.UnregisterClassW(self._class, kernel32.GetModuleHandleW(None))
        self.hwnd = None
        if self.on_quit:
            self.on_quit()

    def run(self):
        """Crea el icono y atiende los mensajes hasta que se elige Salir. False si no se pudo crear."""
        ok = self.create()
        self.ready.set()
        if not ok:
            if self.hwnd:
                user32.DestroyWindow(self.hwnd)
            self.close()
            return False
        try:
            self.loop()
        finally:
            self.close()
        return True
