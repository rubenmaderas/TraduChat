import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import empaquetar  # noqa: E402

FORBIDDEN = {".bat", ".cmd", ".exe", ".dll", ".py", ".ps1", ".vbs", ".jar", ".sh"}


class Packaging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addon_zip, cls.app_zip = empaquetar.build(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_addon_zip_is_curseforge_safe(self):
        names = zipfile.ZipFile(self.addon_zip).namelist()
        self.assertIn("TraduChat/TraduChat.toc", names)
        self.assertIn("TraduChat/TraduChat.lua", names)
        self.assertTrue(all(n.startswith("TraduChat/") for n in names))
        self.assertEqual([n for n in names if Path(n).suffix.lower() in FORBIDDEN], [])

    def test_addon_files_do_not_mention_bat_launchers(self):
        for f in empaquetar.addon_files():
            if f.suffix.lower() in (".lua", ".toc", ".xml", ".txt", ".md"):
                self.assertNotIn(".bat", f.read_text(encoding="utf-8"), f.name)

    def test_every_lua_file_is_listed_in_the_toc_and_ships_in_the_zip(self):
        toc = next(empaquetar.ADDON.glob("*.toc")).read_text(encoding="utf-8").splitlines()
        listed = [line.strip() for line in toc if line.strip() and not line.startswith("#")]
        on_disk = sorted(p.name for p in empaquetar.ADDON.glob("*.lua"))
        self.assertEqual(sorted(listed), on_disk)
        names = zipfile.ZipFile(self.addon_zip).namelist()
        for lua in on_disk:
            self.assertIn("TraduChat/" + lua, names)

    def test_app_zip_has_the_app_but_no_tests(self):
        names = zipfile.ZipFile(self.app_zip).namelist()
        for needed in ("app/servicio.py", "app/translate.py", "app/contexto.py", "iniciar.bat"):
            self.assertIn("TraduChat-App/" + needed, names)
        self.assertFalse([n for n in names if "/tests/" in n or "__pycache__" in n])

    def test_app_zip_ships_every_module_and_launcher(self):
        names = zipfile.ZipFile(self.app_zip).namelist()
        modules = ["app/" + p.name for p in (empaquetar.ROOT / "app").glob("*.py")]
        icons = ["app/iconos/" + p.name for p in (empaquetar.ROOT / "app" / "iconos").glob("*.ico")]
        launchers = [p.name for p in empaquetar.ROOT.glob("*.bat") if p.name != "instalar_addon.bat"]
        self.assertIn("app/tray.py", modules)
        self.assertIn("ajustes.bat", launchers)
        self.assertEqual(len(icons), 4)
        for needed in modules + icons + launchers:
            self.assertIn("TraduChat-App/" + needed, names)

    def test_addon_zip_ships_the_icon(self):
        self.assertIn("TraduChat/Icon.tga", zipfile.ZipFile(self.addon_zip).namelist())

    def test_every_screenshot_linked_in_the_docs_exists_and_ships_with_the_app(self):
        names = zipfile.ZipFile(self.app_zip).namelist()
        for doc in ("README.md", "CURSEFORGE.md"):
            text = (empaquetar.ROOT / doc).read_text(encoding="utf-8")
            links = re.findall(r"\]\((?:https://raw\.githubusercontent\.com/rubenmaderas/TraduChat/main/)?"
                               r"(assets/capturas/[^)\s]+)\)", text)
            self.assertTrue(links, f"{doc}: sin capturas enlazadas")
            for rel in links:
                self.assertTrue((empaquetar.ROOT / rel).is_file(), f"{doc}: falta {rel}")
                if doc == "README.md":
                    self.assertIn("TraduChat-App/" + rel, names)

    def test_zip_names_carry_the_toc_version(self):
        self.assertIn(empaquetar.version(), self.addon_zip.name)

    def test_the_app_zip_carries_the_addon_so_the_app_can_install_it(self):
        names = zipfile.ZipFile(self.app_zip).namelist()
        for f in empaquetar.addon_files():
            self.assertIn("TraduChat-App/addon/TraduChat/" + f.relative_to(empaquetar.ADDON).as_posix(), names)
        self.assertEqual(empaquetar.app_version(), empaquetar.version())

    def test_the_release_has_checksums_and_the_notes_of_its_version(self):
        line = empaquetar.sums([self.addon_zip]).strip()
        self.assertRegex(line, r"^[0-9a-f]{64}  " + re.escape(self.addon_zip.name) + "$")
        notes = empaquetar.notes(empaquetar.version())
        self.assertNotEqual(notes, "TraduChat " + empaquetar.version())
        self.assertNotIn("Novedades de la", notes.splitlines()[0])

    def test_forbidden_file_in_addon_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            addon = Path(d) / "TraduChat"
            addon.mkdir()
            (addon / "TraduChat.toc").write_text("## Version: 1.0\nTraduChat.lua\n", encoding="utf-8")
            (addon / "TraduChat.lua").write_text("", encoding="utf-8")
            (addon / "run.bat").write_text("", encoding="utf-8")
            with self.assertRaises(SystemExit):
                empaquetar.addon_files(addon)


if __name__ == "__main__":
    unittest.main()
