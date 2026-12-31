"""TraduChat.exe: arranque con Windows desde el .exe, ajustes en otro proceso, punto de entrada y construccion."""
import os
import sys
import tempfile
import unittest
import winreg
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
sys.path.insert(0, ROOT)

import ajustes  # noqa: E402
import autostart  # noqa: E402
import construir_exe  # noqa: E402
import servicio  # noqa: E402
import traduchat_exe  # noqa: E402

FROZEN = mock.patch.object(sys, "frozen", True, create=True)


class ExeAutostart(unittest.TestCase):
    def setUp(self):
        self.key = rf"Software\TraduChatExeTest{os.getpid()}"

    def tearDown(self):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, self.key)
        except OSError:
            pass

    def register(self, value):
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, self.key, 0, winreg.KEY_SET_VALUE) as handle:
            winreg.SetValueEx(handle, autostart.VALUE, 0, winreg.REG_SZ, value)

    def test_the_exe_registers_itself_without_a_script(self):
        with FROZEN:
            self.assertEqual(autostart.command(), f'"{sys.executable}" --tray')

    def test_a_script_install_still_registers_the_service(self):
        self.assertFalse(autostart.frozen())
        self.assertTrue(autostart.command().endswith('servicio.py" --tray'))

    def test_an_exe_entry_counts_as_enabled(self):
        self.register(r'"C:\Users\x\AppData\Local\TraduChat\TraduChat.exe" --tray')
        self.assertTrue(autostart.is_enabled(self.key))

    def test_a_moved_exe_is_registered_again(self):
        self.register(r'"C:\viejo\TraduChat.exe" --tray')
        with FROZEN:
            self.assertTrue(autostart.refresh(self.key))
            self.assertEqual(autostart.registered(self.key), autostart.command())
            self.assertFalse(autostart.refresh(self.key))

    def test_a_script_run_never_rewrites_the_entry(self):
        self.register(r'"C:\viejo\TraduChat.exe" --tray')
        self.assertFalse(autostart.refresh(self.key))
        self.assertEqual(autostart.registered(self.key), r'"C:\viejo\TraduChat.exe" --tray')


class FirstRun(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.marker = os.path.join(self.dir.name, "TraduChat", "primer_arranque")
        self.log = []
        self.asked = []

    def tearDown(self):
        self.dir.cleanup()

    def run_setup(self, answer=True, enabled=False, frozen=True):
        patches = [mock.patch.object(autostart, "is_enabled", return_value=enabled),
                   mock.patch.object(autostart, "set_enabled", return_value=True),
                   mock.patch.object(autostart, "refresh"),
                   mock.patch.object(autostart, "frozen", return_value=frozen)]
        started = [p.start() for p in patches]
        try:
            servicio.setup_autostart(self.log.append, marker=self.marker,
                                     ask=lambda: self.asked.append(1) or answer)
        finally:
            for p in patches:
                p.stop()
        return started[1], started[2]  # set_enabled, refresh

    def test_a_script_run_never_asks(self):
        set_enabled, _ = self.run_setup(frozen=False)
        self.assertEqual((self.asked, set_enabled.call_count, os.path.exists(self.marker)), ([], 0, False))

    def test_the_exe_asks_once_and_registers_when_the_answer_is_yes(self):
        set_enabled, _ = self.run_setup(answer=True)
        set_enabled.assert_called_once_with(True)
        self.assertEqual((len(self.asked), self.log), (1, ["arranque con Windows activado"]))
        self.run_setup(answer=True)
        self.assertEqual(len(self.asked), 1)

    def test_a_no_is_remembered_and_nothing_is_registered(self):
        set_enabled, _ = self.run_setup(answer=False)
        self.assertEqual((set_enabled.call_count, os.path.exists(self.marker)), (0, True))
        self.run_setup(answer=False)
        self.assertEqual(len(self.asked), 1)

    def test_when_already_enabled_it_does_not_ask_and_fixes_the_path(self):
        set_enabled, refresh = self.run_setup(enabled=True)
        self.assertEqual((self.asked, set_enabled.call_count, refresh.call_count), ([], 0, 1))


class ExeProcesses(unittest.TestCase):
    def test_settings_open_in_a_new_process_of_the_same_exe(self):
        launched = []
        with FROZEN, mock.patch.object(servicio.subprocess, "Popen", lambda cmd, **kw: launched.append((cmd, kw))):
            servicio.open_settings()
        (cmd, kw), = launched
        self.assertEqual(cmd, [sys.executable, "--ajustes"])
        self.assertEqual(kw["creationflags"], 0x08000000)
        self.assertEqual(kw["env"]["PYINSTALLER_RESET_ENVIRONMENT"], "1")

    def test_the_entry_point_defaults_to_tray_mode(self):
        with mock.patch.object(servicio, "main", return_value=0) as main:
            self.assertEqual(traduchat_exe.main([]), 0)
        main.assert_called_once_with(["--tray"])

    def test_the_entry_point_keeps_the_autostart_flag(self):
        with mock.patch.object(servicio, "main", return_value=0) as main:
            traduchat_exe.main(["--autostart", "on"])
        main.assert_called_once_with(["--autostart", "on"])

    def test_the_entry_point_opens_the_settings_window(self):
        with mock.patch.object(ajustes, "main") as window, mock.patch.object(servicio, "main") as main:
            self.assertEqual(traduchat_exe.main(["--ajustes"]), 0)
        window.assert_called_once_with()
        main.assert_not_called()


class Build(unittest.TestCase):
    def test_the_command_builds_one_windowless_file_with_the_icons(self):
        cmd = construir_exe.command(construir_exe.ROOT)
        for flag in ("--onefile", "--noconsole"):
            self.assertIn(flag, cmd)
        self.assertEqual(cmd[cmd.index("--name") + 1], "TraduChat")
        self.assertTrue(os.path.exists(cmd[cmd.index("--icon") + 1]))
        self.assertTrue(cmd[cmd.index("--add-data") + 1].endswith(";iconos"))
        self.assertTrue(cmd[-1].endswith("traduchat_exe.py") and os.path.exists(cmd[-1]))

    def test_the_work_folder_is_removed_even_when_the_build_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "build"))
            code = construir_exe.build(construir_exe.Path(tmp), run=lambda cmd: SimpleNamespace(returncode=3))
            self.assertEqual((code, os.path.exists(os.path.join(tmp, "build"))), (3, False))


if __name__ == "__main__":
    unittest.main()
