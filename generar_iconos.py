"""Genera los iconos a partir de assets/Icon_TraduChat.jpeg. Solo hace falta al cambiar la imagen (requiere Pillow):

    pip install pillow
    python generar_iconos.py

Crea app/iconos/*.ico (icono de la bandeja con un punto de estado, y uno sin punto), el icono del addon
(addon/TraduChat/Icon.tga), el del botón del minimapa (addon/TraduChat/IconMinimap.tga, dibujado a mano: dos
bocadillos con dos idiomas) y el logo de CurseForge
(assets/logo_curseforge.png). El resultado se guarda en el repositorio, así que quien usa TraduChat no necesita Pillow.
"""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "assets" / "Icon_TraduChat.jpeg"
ICONS = ROOT / "app" / "iconos"
CROP = (60, 60, 965, 965)  # el marco dorado entero, sin el fondo liso de alrededor
SIZES = (16, 20, 24, 32, 40, 48, 64)
STATES = {"ok": (46, 158, 91), "wait": (122, 127, 135), "warn": (217, 138, 27)}  # los mismos colores que app/tray.py


def base(size, dot=None):
    """El icono a `size` px con las esquinas redondeadas y, si se pide, un punto de estado abajo a la derecha."""
    scale = 4
    big = size * scale
    art = Image.open(SOURCE).convert("RGB").crop(CROP).resize((big, big), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, big - 1, big - 1), radius=int(big * 0.14), fill=255)
    art.putalpha(mask)
    if dot:
        d = int(big * 0.46)
        ring = max(scale, int(d * 0.16))
        x1 = y1 = big - 1
        x0, y0 = x1 - d, y1 - d
        draw = ImageDraw.Draw(art)
        draw.ellipse((x0, y0, x1, y1), fill=(255, 255, 255, 255))
        draw.ellipse((x0 + ring, y0 + ring, x1 - ring, y1 - ring), fill=dot + (255,))
    return art.resize((size, size), Image.LANCZOS)


def minimap_icon(size=64):
    """Dos bocadillos de idiomas distintos (A y 文) sobre un círculo oscuro, dibujados a mano para que se lean a 24 px."""
    from PIL import ImageFont

    scale = 8
    big = size * scale
    k = big / 512
    bg = (16, 24, 40, 255)
    art = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(art)
    draw.ellipse((0, 0, big - 1, big - 1), fill=bg)

    def box(x0, y0, x1, y1):
        return tuple(int(v * k) for v in (x0, y0, x1, y1))

    def poly(*points):
        return [(int(x * k), int(y * k)) for x, y in points]

    def bubble(rect, tail, fill, margin=0):
        x0, y0, x1, y1 = rect
        draw.rounded_rectangle(box(x0 - margin, y0 - margin, x1 + margin, y1 + margin), radius=int(64 * k), fill=fill)
        draw.polygon(poly(*[(x + (dx * margin), y + (dy * margin)) for (x, y), (dx, dy) in tail]), fill=fill)

    back = (62, 78, 326, 282)
    front = (186, 190, 450, 394)
    back_tail = (((112, 270), (-1, 0)), ((100, 332), (-1, 1)), ((184, 276), (1, 0)))
    front_tail = (((400, 380), (-1, 0)), ((412, 438), (1, 1)), ((346, 386), (1, 0)))
    bubble(back, back_tail, (79, 179, 255, 255))
    bubble(front, front_tail, bg, margin=16)
    bubble(front, front_tail, (255, 209, 0, 255))

    def letter(text, font_file, px, rect, color):
        font = ImageFont.truetype(font_file, int(px * k))
        x0, y0, x1, y1 = (v * k for v in rect)
        draw.text(((x0 + x1) / 2, (y0 + y1) / 2), text, font=font, fill=color, anchor="mm")

    fonts = Path("C:/Windows/Fonts")
    letter("A", str(fonts / "arialbd.ttf"), 150, (62, 70, 310, 270), (255, 255, 255, 255))
    letter("文", str(fonts / "msyhbd.ttc"), 168, front, (52, 36, 0, 255))
    return art.resize((size, size), Image.LANCZOS)


def ico_entry(image):
    """Una imagen de un .ico en formato BMP (el que entienden Windows y tkinter sin sorpresas)."""
    w, h = image.size
    header = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    pixels = bytearray()
    data = image.load()
    for y in range(h - 1, -1, -1):
        for x in range(w):
            r, g, b, a = data[x, y]
            pixels += bytes((b, g, r, a))
    row = ((w + 31) // 32) * 4
    return header + bytes(pixels) + bytes(row * h)  # la máscara AND a cero: manda el canal alfa


def write_ico(path, dot=None):
    entries = [ico_entry(base(size, dot)) for size in SIZES]
    out = bytearray(struct.pack("<HHH", 0, 1, len(entries)))
    offset = 6 + 16 * len(entries)
    for size, entry in zip(SIZES, entries):
        out += struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(entry), offset)
        offset += len(entry)
    for entry in entries:
        out += entry
    path.write_bytes(bytes(out))
    return path


def main():
    ICONS.mkdir(parents=True, exist_ok=True)
    made = [write_ico(ICONS / "traduchat.ico")]
    made += [write_ico(ICONS / f"{state}.ico", color) for state, color in STATES.items()]
    made.append(ROOT / "addon" / "TraduChat" / "Icon.tga")
    base(128).save(made[-1], format="TGA")  # potencia de 2 y sin comprimir, como pide el juego
    made.append(ROOT / "addon" / "TraduChat" / "IconMinimap.tga")
    minimap_icon().save(made[-1], format="TGA")
    made.append(ROOT / "assets" / "logo_curseforge.png")
    base(400).save(made[-1], format="PNG", optimize=True)
    for path in made:
        print(path.relative_to(ROOT), f"{path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    sys.exit(main())
