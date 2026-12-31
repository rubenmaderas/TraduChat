"""Versión de TraduChat: la misma para la app y el addon (empaquetar.py comprueba que el .toc coincide)."""
VERSION = "1.11.0"
REPO = "rubenmaderas/TraduChat"
RELEASES = f"https://github.com/{REPO}/releases"


def parse(text):
    """'v1.11.0' -> (1, 11, 0); () si no es una versión."""
    text = (text or "").strip().lstrip("vV")
    parts = []
    for piece in text.split("."):
        digits = ""
        for ch in piece:
            if not ch.isdigit():
                break
            digits += ch
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts)
