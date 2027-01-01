"""Lee de la pantalla la tira de celdas que pinta el addon TraduChat y la decodifica."""
import ctypes
import os
import sys
import time
from ctypes import wintypes
from dataclasses import dataclass

COLS, MAXROWS, PREAMBLE, HEADER_CELLS = 48, 9, 8, 8
MAX_CELL = 16
GRAB_W, GRAB_H = COLS * MAX_CELL, MAXROWS * MAX_CELL + 4
T_CHAT, T_CFG, T_TRANS, T_ENTER, T_SAY = 0, 1, 2, 3, 4
SEP = "\x1f"


@dataclass
class Packet:
    type: int
    seq: int
    payload: bytes

    @property
    def text(self):
        return self.payload.decode("utf-8", "replace")


def enable_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


# --------------------------------------------------------------------------- decodificador

class Frame:
    """Imagen BGRA (de arriba a abajo) con acceso por pixel."""

    def __init__(self, data, stride, height):
        self.data, self.stride, self.height = data, stride, height

    def px(self, x, y):
        i = y * self.stride + x * 4
        return self.data[i + 2], self.data[i + 1], self.data[i]  # r, g, b


def _classify(rgb):
    r, g, b = rgb
    if r >= 170 and g >= 170 and b >= 170:
        return "W"
    if r <= 85 and g <= 85 and b <= 85:
        return "K"
    return "?"


def measure_cell(frame, width=GRAB_W):
    """Tamano de celda en pixeles a partir de las 8 celdas B/N alternas, o None si no hay tira."""
    y = 1
    if _classify(frame.px(0, y)) != "W":
        return None
    cur, transitions = "W", []
    for x in range(1, min(width, frame.stride // 4)):
        c = _classify(frame.px(x, y))
        if c == "?" or c == cur:
            continue
        transitions.append(x)
        cur = c
        if len(transitions) == PREAMBLE - 1:
            break
    if len(transitions) < PREAMBLE - 1:
        return None
    # Los bordes difuminados desplazan cada tipo de transicion; restando transiciones del mismo tipo se cancela.
    last = PREAMBLE - 2
    size = (transitions[last] - transitions[0] + transitions[last - 1] - transitions[1]) / (2 * last - 2)
    if not 3 <= size <= MAX_CELL:
        return None
    if any(abs(t - (i + 1) * size) > 1.6 for i, t in enumerate(transitions)):
        return None
    return size


class _Levels:
    def __init__(self, frame, size):
        self.frame, self.size = frame, size
        self.hi = self._center(0)
        self.lo = self._center(1)
        self.ok = all(h - l >= 80 for h, l in zip(self.hi, self.lo))

    def _center(self, idx):
        x = int((idx % COLS + 0.5) * self.size)
        y = int((idx // COLS + 0.5) * self.size)
        return self.frame.px(x, y)

    def value(self, idx):
        v = 0
        for c, lo, hi in zip(self._center(idx), self.lo, self.hi):
            lvl = min(3, max(0, round((c - lo) * 3 / (hi - lo))))
            v = v * 4 + lvl
        return v


def _cells_to_bytes(values, count):
    out, acc, bits = bytearray(), 0, 0
    for v in values:
        acc = (acc << 6) | v
        bits += 6
        while bits >= 8:
            bits -= 8
            out.append((acc >> bits) & 0xFF)
            acc &= (1 << bits) - 1
    return bytes(out[:count])


def checksum(data):
    a = b = 0
    for byte in data:
        a = (a + byte) % 255
        b = (b + a) % 255
    return a, b


def read_header(frame, size):
    """Devuelve (type, seq, length) si hay una cabecera valida tras el preambulo."""
    levels = _Levels(frame, size)
    if not levels.ok:
        return None
    head = _cells_to_bytes([levels.value(PREAMBLE + i) for i in range(HEADER_CELLS)], 6)
    if head[0] >> 4 != 0xA:
        return None
    length = head[2] * 256 + head[3]
    if length > 300 or (6 + length) * 8 / 6 + PREAMBLE > COLS * MAXROWS:
        return None
    return head[0] & 0x0F, head[1], length


def _decode(frame, size):
    """Decodifica un paquete completo con ese tamano de celda y comprueba el checksum."""
    levels = _Levels(frame, size)
    if not levels.ok:
        return None
    header = read_header(frame, size)
    if header is None:
        return None
    ptype, seq, length = header
    total = (6 + length) * 8
    ncells = -(-total // 6)
    if (PREAMBLE + ncells + COLS - 1) // COLS * size > frame.height:
        return None
    data = _cells_to_bytes([levels.value(PREAMBLE + i) for i in range(ncells)], 6 + length)
    payload = data[6:]
    if checksum(data[:4] + payload) != (data[4], data[5]):
        return None
    return Packet(ptype, seq, payload)


# Factores de tamano que se prueban si el checksum falla: la medida de la celda puede errar unas decimas de pixel.
SCALES = tuple(1 + k * 0.002 for k in sorted(range(-30, 31), key=lambda k: (abs(k), k)))


def decode_strip(frame, size, prefer=1.0):
    """Como `read_packet`, pero reintenta con tamanos de celda cercanos; devuelve (paquete, factor usado)."""
    if read_header(frame, size) is None:
        return None, prefer
    for scale in (prefer,) + tuple(s for s in SCALES if s != prefer):
        packet = _decode(frame, size * scale)
        if packet is not None:
            return packet, scale
    return None, prefer


def read_packet(frame, size):
    """Decodifica un paquete completo y comprueba el checksum; None si no es valido."""
    return decode_strip(frame, size)[0]


# --------------------------------------------------------------------------- captura Win32

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.GetDC.restype = wintypes.HDC
user32.GetDC.argtypes = [wintypes.HWND]
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.c_void_p, wintypes.UINT,
                                   ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.BitBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                         wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

SRCCOPY, CAPTUREBLT = 0x00CC0020, 0x40000000
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


class Grabber:
    def __init__(self, width=GRAB_W, height=GRAB_H):
        self.width, self.height = width, height
        self.screen = user32.GetDC(None)
        self.mem = gdi32.CreateCompatibleDC(self.screen)
        bmi = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
        self.bits = ctypes.c_void_p()
        self.bitmap = gdi32.CreateDIBSection(self.screen, ctypes.byref(bmi), 0, ctypes.byref(self.bits), None, 0)
        gdi32.SelectObject(self.mem, self.bitmap)

    def grab(self, x, y, h):
        """Copia h filas desde (x, y) de la pantalla; devuelve un Frame."""
        h = min(h, self.height)
        gdi32.BitBlt(self.mem, 0, 0, self.width, h, self.screen, x, y, SRCCOPY | CAPTUREBLT)
        gdi32.GdiFlush()
        return Frame(ctypes.string_at(self.bits, self.width * h * 4), self.width * 4, h)


def _process_name(hwnd):
    return os.path.basename(process_path(hwnd)).lower()


def process_path(hwnd):
    """Ruta completa del ejecutable dueño de la ventana, o "" si no se puede saber."""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = kernel32.OpenProcess(0x1000, False, pid.value)
    if not handle:
        return ""
    try:
        buf, size = ctypes.create_unicode_buffer(520), wintypes.DWORD(520)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return buf.value
        return ""
    finally:
        kernel32.CloseHandle(handle)


def find_wow_window():
    """(hwnd, x, y, w, h, exe) del area cliente del cliente de WoW visible, o None."""
    found = []

    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        title = ctypes.create_unicode_buffer(128)
        user32.GetWindowTextW(hwnd, title, 128)
        if not title.value.startswith("World of Warcraft"):
            return True
        exe = _process_name(hwnd)
        if not exe.startswith("wow") or "launcher" in exe:
            return True
        rect, origin = wintypes.RECT(), wintypes.POINT(0, 0)
        user32.GetClientRect(hwnd, ctypes.byref(rect))
        user32.ClientToScreen(hwnd, ctypes.byref(origin))
        if rect.right > 0 and rect.bottom > 0:
            found.append((hwnd, origin.x, origin.y, rect.right, rect.bottom, exe))
        return True

    user32.EnumWindows(WNDENUMPROC(callback), 0)
    if not found:
        return None
    front = user32.GetForegroundWindow()
    for w in found:
        if w[0] == front:
            return w
    return max(found, key=lambda w: w[3] * w[4])


# --------------------------------------------------------------------------- bucle de lectura

class BridgeReader:
    """Hilo que sondea la tira y entrega los paquetes nuevos a `on_packet`."""

    def __init__(self, on_packet, on_status=None, interval=0.02):
        self.on_packet, self.on_status, self.interval = on_packet, on_status, interval
        self.running = False
        self.last_seq = None
        self.scale = 1.0
        self.status = "searching"
        self.detail = ""
        self.window = None  # (hwnd, x, y, w, h, exe) de la ultima ventana de WoW encontrada
        self.seen_hwnd = None  # ventana donde ya se vio la tira: el addon solo la pinta mientras envia

    def _set_status(self, status, detail=""):
        if status != self.status or detail != self.detail:
            self.status, self.detail = status, detail
            if self.on_status:
                self.on_status(status, detail)

    def _step(self, grabber, next_search):
        """Una iteracion del sondeo; devuelve (segundos a dormir, proxima busqueda de ventana)."""
        now = time.time()
        if self.window is None or now >= next_search:
            self.window = find_wow_window()
            next_search = now + 1.0
        if self.window is None:
            self.seen_hwnd = None
            self._set_status("searching")
            return 0.5, next_search
        hwnd, x, y, _, _, exe = self.window
        frame = grabber.grab(x, y, MAX_CELL)
        size = measure_cell(frame)
        if size is None:
            # Sin paquete en pantalla no hay tira: se sigue sondeando rapido para no perder el siguiente parpadeo.
            if self.seen_hwnd != hwnd:
                self._set_status("no_addon", exe)
            return self.interval, next_search
        self.seen_hwnd = hwnd
        self._set_status("connected", exe)
        header = read_header(frame, size)
        if header is not None and header[1] != self.last_seq:
            packet, self.scale = decode_strip(grabber.grab(x, y, int(size * MAXROWS) + 2), size, self.scale)
            if packet is not None:
                self.last_seq = packet.seq
                self.on_packet(packet)
        return self.interval, next_search

    def run(self):
        self.running = True
        grabber = Grabber()
        next_search = 0
        while self.running:
            try:
                delay, next_search = self._step(grabber, next_search)
            except Exception as exc:  # un fallo puntual no debe parar el puente
                self._set_status("error", repr(exc))
                delay = 1.0
            time.sleep(delay)

    def stop(self):
        self.running = False


def main():
    """Modo diagnostico: imprime lo que llega desde el juego."""
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    enable_dpi_awareness()
    reader = BridgeReader(
        lambda p: print(f"[{time.strftime('%H:%M:%S')}] tipo={p.type} seq={p.seq} {p.text.replace(SEP, ' | ')!r}"),
        lambda s, d: print(f"estado: {s} {d}"))
    try:
        reader.run()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
