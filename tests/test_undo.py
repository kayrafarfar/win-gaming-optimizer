import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import win_optimizer


class RegistryUndoTests(unittest.TestCase):
    def setUp(self):
        self.entry = {
            "root": "HKEY_CURRENT_USER",
            "path": r"System\GameConfigStore",
            "name": "GameDVR_Enabled",
            "before": {"exists": True, "value": 1, "type": win_optimizer.winreg.REG_DWORD},
            "after": {"exists": True, "value": 0, "type": win_optimizer.winreg.REG_DWORD},
        }

    @patch.object(win_optimizer, "_read_registry_state")
    @patch.object(win_optimizer.winreg, "CreateKey")
    @patch.object(win_optimizer.winreg, "SetValueEx")
    def test_restores_prior_value_when_current_value_matches(self, set_value, create_key, read_state):
        read_state.return_value = self.entry["after"]
        key_context = MagicMock()
        key_context.__enter__.return_value = object()
        create_key.return_value = key_context

        self.assertTrue(win_optimizer.restore_registry_entry(self.entry))

        set_value.assert_called_once_with(
            key_context.__enter__.return_value,
            "GameDVR_Enabled",
            0,
            win_optimizer.winreg.REG_DWORD,
            1,
        )

    @patch.object(win_optimizer, "_read_registry_state")
    @patch.object(win_optimizer.winreg, "CreateKey")
    def test_does_not_overwrite_value_changed_after_optimization(self, create_key, read_state):
        read_state.return_value = {"exists": True, "value": 2, "type": win_optimizer.winreg.REG_DWORD}

        self.assertFalse(win_optimizer.restore_registry_entry(self.entry))

        create_key.assert_not_called()

    @patch.object(win_optimizer.winreg, "CreateKey")
    def test_rejects_registry_values_outside_the_undo_allowlist(self, create_key):
        entry = dict(self.entry, path=r"Software\Microsoft\Windows\CurrentVersion\Run")

        self.assertFalse(win_optimizer.restore_registry_entry(entry))

        create_key.assert_not_called()


class CommandErrorTests(unittest.TestCase):
    @patch.object(win_optimizer.subprocess, "run")
    def test_checked_command_raises_on_nonzero_exit(self, run):
        run.return_value = SimpleNamespace(returncode=1, stdout="", stderr="access denied")

        with self.assertRaisesRegex(RuntimeError, "access denied"):
            win_optimizer.run_cmd("example command", check=True)

    def test_command_failure_message_uses_stdout_when_cli_reports_errors_there(self):
        result = win_optimizer.CommandResult(1, "localized command failure")

        self.assertFalse(result.succeeded)
        self.assertEqual(result.failure_message, "localized command failure")


class SteamLibraryDetectionTests(unittest.TestCase):
    @patch.object(win_optimizer, "get_sz")
    def test_finds_cs2_in_a_non_default_steam_library(self, get_value):
        with tempfile.TemporaryDirectory() as temp_dir:
            steam_root = os.path.join(temp_dir, "Steam")
            library = os.path.join(temp_dir, "Games Library")
            os.makedirs(os.path.join(steam_root, "steamapps"))
            executable = os.path.join(
                library, "steamapps", "common", "Counter-Strike Global Offensive",
                "game", "bin", "win64", "cs2.exe",
            )
            os.makedirs(os.path.dirname(executable))
            with open(executable, "wb"):
                pass
            escaped_library = library.replace("\\", "\\\\")
            with open(os.path.join(steam_root, "steamapps", "libraryfolders.vdf"), "w", encoding="utf-8") as file:
                file.write(f'"libraryfolders" {{ "1" {{ "path" "{escaped_library}" }} }}')

            def read_value(root, path, name, default=None):
                if (root == win_optimizer.winreg.HKEY_CURRENT_USER
                        and path == r"Software\Valve\Steam" and name == "SteamPath"):
                    return win_optimizer.RegistryRead("value", steam_root, win_optimizer.winreg.REG_SZ)
                return win_optimizer.RegistryRead("missing")

            get_value.side_effect = read_value
            self.assertEqual(win_optimizer.detect_cs2_path(), os.path.normpath(executable))


if __name__ == "__main__":
    unittest.main()
