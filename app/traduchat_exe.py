"""Punto de entrada de TraduChat.exe (PyInstaller): el mismo servicio, sin Python instalado ni .bat."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import servicio  # noqa: E402


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--ajustes" in argv:  # la ventana de ajustes va en otro proceso del mismo .exe
        import ajustes
        ajustes.main()
        return 0
    if "--tray" not in argv and "--autostart" not in argv:
        argv.append("--tray")  # el .exe nunca abre una consola
    return servicio.main(argv)


if __name__ == "__main__":
    sys.exit(main())
