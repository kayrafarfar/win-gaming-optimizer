import unittest
from unittest.mock import MagicMock, patch

import win_optimizer


class RegistryReadTests(unittest.TestCase):
    def test_distinguishes_value_missing_key_and_access_error(self):
        key = MagicMock()
        key.__enter__.return_value = key
        with patch.object(win_optimizer.winreg, "OpenKey", return_value=key), patch.object(
            win_optimizer.winreg,
            "QueryValueEx",
            return_value=(7, win_optimizer.winreg.REG_DWORD),
        ):
            actual = win_optimizer.get_dword("root", "path", "name")
        self.assertEqual((actual.state, actual.value), ("value", 7))

        with patch.object(win_optimizer.winreg, "OpenKey", side_effect=FileNotFoundError):
            missing_key = win_optimizer.get_dword("root", "path", "name")
        self.assertEqual(missing_key.state, "missing")

        with patch.object(win_optimizer.winreg, "OpenKey", return_value=key), patch.object(
            win_optimizer.winreg, "QueryValueEx", side_effect=FileNotFoundError
        ):
            missing_value = win_optimizer.get_sz("root", "path", "name")
        self.assertEqual(missing_value.state, "missing")

        with patch.object(win_optimizer.winreg, "OpenKey", side_effect=PermissionError("denied")):
            denied = win_optimizer.get_dword("root", "path", "name")
        self.assertEqual(denied.state, "error")
        self.assertIn("denied", denied.error)

    def test_wrong_registry_type_is_reported_as_error(self):
        key = MagicMock()
        key.__enter__.return_value = key
        with patch.object(win_optimizer.winreg, "OpenKey", return_value=key), patch.object(
            win_optimizer.winreg,
            "QueryValueEx",
            return_value=("1", win_optimizer.winreg.REG_SZ),
        ):
            result = win_optimizer.get_dword("root", "path", "name")
        self.assertEqual(result.state, "error")

    def test_unknown_registry_states_are_not_rendered_as_enabled_or_disabled(self):
        missing = win_optimizer.describe_binary_registry_value(
            win_optimizer.RegistryRead("missing")
        )
        denied = win_optimizer.describe_binary_registry_value(
            win_optimizer.RegistryRead("error", error="denied")
        )
        disabled = win_optimizer.describe_binary_registry_value(
            win_optimizer.RegistryRead("value", 0, win_optimizer.winreg.REG_DWORD)
        )

        self.assertTrue("Not configured" in missing or "Ayarlanmamış" in missing)
        self.assertTrue("read failed" in denied.lower() or "okunamadı" in denied.lower())
        self.assertTrue("Disabled" in disabled or "Kapalı" in disabled)

    def test_gpu_preference_merge_preserves_other_entries_and_is_idempotent(self):
        original = "OtherPreference=9;SwapEffectUpgrade=0;Custom=kept;"
        merged = win_optimizer.merge_gpu_preferences(
            original,
            {"SwapEffectUpgrade": "1", "VRROptimizeEnable": "1"},
        )
        self.assertEqual(
            win_optimizer.parse_gpu_preferences(merged),
            {
                "otherpreference": "9",
                "swapeffectupgrade": "1",
                "custom": "kept",
                "vrroptimizeenable": "1",
            },
        )
        self.assertEqual(
            win_optimizer.merge_gpu_preferences(merged, {
                "SwapEffectUpgrade": "1",
                "VRROptimizeEnable": "1",
            }),
            merged,
        )

    def test_power_checks_use_guid_data_not_localized_powercfg_output(self):
        scheme = win_optimizer.RegistryRead(
            "value", "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
        )
        self.assertEqual(win_optimizer.power_scheme_label(scheme), win_optimizer.t("Yüksek Performans", "High Performance"))

        with patch.object(win_optimizer, "_active_power_scheme_guid", return_value=scheme), patch.object(
            win_optimizer,
            "_power_read_ac_value_index",
            return_value=win_optimizer.RegistryRead("value", 75),
        ) as read_value, patch.object(win_optimizer, "run_cmd") as run_cmd:
            settings = win_optimizer.get_all_power_ac()

        self.assertEqual(len(settings), len(win_optimizer.POWER_SETTINGS))
        self.assertEqual(settings["893dee8e-2bef-41e0-89c6-b55d0929964c"].value, 75)
        self.assertEqual(read_value.call_count, len(win_optimizer.POWER_SETTINGS))
        run_cmd.assert_not_called()


if __name__ == "__main__":
    unittest.main()
