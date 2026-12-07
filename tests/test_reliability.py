import json
import os
import tempfile
import unittest
import uuid
import ctypes
from unittest.mock import MagicMock, patch

import win_optimizer
import win_optimizer_gui


class HardwareAndCheckTests(unittest.TestCase):
    def test_classifies_common_gpu_vendors_and_hybrid_systems(self):
        examples = [
            ({"Name": "Intel UHD Graphics 770", "PNPDeviceID": "PCI\\VEN_8086"}, "integrated"),
            ({"Name": "AMD Radeon RX 7900 XTX", "PNPDeviceID": "PCI\\VEN_1002"}, "discrete"),
            ({"Name": "NVIDIA GeForce RTX 4060 Laptop GPU", "PNPDeviceID": "PCI\\VEN_10DE"}, "discrete"),
            ({"Name": "AMD Radeon(TM) Graphics", "PNPDeviceID": "PCI\\VEN_1002"}, "integrated"),
        ]
        self.assertEqual(
            [win_optimizer.classify_gpu_device(device) for device, _ in examples],
            [expected for _, expected in examples],
        )
        hybrid = win_optimizer.describe_gpu_devices([
            {"Name": "Intel UHD Graphics", "PNPDeviceID": "PCI\\VEN_8086"},
            {"Name": "NVIDIA GeForce RTX 4060", "PNPDeviceID": "PCI\\VEN_10DE"},
        ])
        self.assertTrue("Hybrid graphics" in hybrid or "Hibrit GPU" in hybrid)

    def test_intel_arc_model_is_discrete_but_ambiguous_arc_name_is_unknown(self):
        discrete = win_optimizer.classify_gpu_device(
            {"Name": "Intel(R) Arc(TM) A770 Graphics", "PNPDeviceID": "PCI\\VEN_8086"}
        )
        ambiguous = win_optimizer.classify_gpu_device(
            {"Name": "Intel(R) Arc(TM) Graphics", "PNPDeviceID": "PCI\\VEN_8086"}
        )

        self.assertEqual(discrete, "discrete")
        self.assertEqual(ambiguous, "unknown")

    def test_refresh_rate_query_enumerates_every_active_display(self):
        api = MagicMock()
        names = ["\\\\.\\DISPLAY1", "\\\\.\\DISPLAY2"]
        rates = {names[0]: 144, names[1]: 60}

        def enum_devices(_adapter, index, device_pointer, _flags):
            if index >= len(names):
                return 0
            device = ctypes.cast(
                device_pointer, ctypes.POINTER(win_optimizer._DISPLAY_DEVICEW)
            ).contents
            device.DeviceName = names[index]
            device.StateFlags = 0x1
            return 1

        def enum_settings(device_name, _mode, mode_pointer):
            mode = ctypes.cast(
                mode_pointer, ctypes.POINTER(win_optimizer._DEVMODEW)
            ).contents
            mode.dmDisplayFrequency = rates[device_name]
            return 1

        api.EnumDisplayDevicesW.side_effect = enum_devices
        api.EnumDisplaySettingsW.side_effect = enum_settings
        with patch.object(win_optimizer.ctypes, "WinDLL", return_value=api):
            result = win_optimizer.query_display_refresh_rates()

        self.assertTrue(result.succeeded, result.failure_message)
        self.assertEqual(
            [item["refresh_hz"] for item in json.loads(result.stdout)],
            [144, 60],
        )

    def test_hardware_query_failure_and_unexpected_shape_are_explicit(self):
        with patch.object(win_optimizer, "run_ps", return_value=win_optimizer.CommandResult(error="denied")):
            failed = win_optimizer.detect_hardware_info()
        self.assertIn("denied", failed["error"])

        with patch.object(win_optimizer, "run_ps", return_value=win_optimizer.CommandResult(0, "[]")):
            malformed = win_optimizer.detect_hardware_info()
        self.assertIn("unexpected data shape", malformed["error"])

    def test_collect_checks_keeps_shared_graphics_preferences_as_one_optional_action(self):
        missing = win_optimizer.RegistryRead("missing")
        power_values = {setting: missing for setting in win_optimizer.POWER_SETTINGS}
        powershell_results = [
            win_optimizer.CommandResult(0, "[]"),
            win_optimizer.CommandResult(0, "0"),
        ]
        with (
            patch.object(win_optimizer, "get_active_power_scheme", return_value=missing),
            patch.object(win_optimizer, "get_all_power_ac", return_value=power_values),
            patch.object(win_optimizer, "get_dword", return_value=missing),
            patch.object(win_optimizer, "get_sz", return_value=missing),
            patch.object(win_optimizer, "get_service_start", return_value=missing),
            patch.object(
                win_optimizer,
                "query_gpu_devices",
                return_value=win_optimizer.CommandResult(
                    0,
                    json.dumps([
                        {"Name": "Intel UHD Graphics", "PNPDeviceID": "PCI\\VEN_8086"},
                        {"Name": "Intel Arc A770", "PNPDeviceID": "PCI\\VEN_8086"},
                    ]),
                ),
            ),
            patch.object(
                win_optimizer,
                "query_display_refresh_rates",
                return_value=win_optimizer.CommandResult(0, '[{"name":"DISPLAY1","refresh_hz":144}]'),
            ),
            patch.object(win_optimizer, "query_active_network_adapters", return_value=(win_optimizer.CommandResult(0, "[]"), [])),
            patch.object(win_optimizer, "query_widgets_presence", return_value=win_optimizer.CommandResult(0, "absent")),
            patch.object(win_optimizer, "run_cmd", return_value=win_optimizer.CommandResult(error="unavailable")),
            patch.object(win_optimizer, "run_ps", side_effect=powershell_results),
            patch.object(win_optimizer, "detect_cs2_path", return_value=None),
            patch.object(win_optimizer, "get_dir_size_mb", return_value=0),
            patch.object(win_optimizer.os.path, "exists", return_value=False),
        ):
            items = win_optimizer.collect_checks()

        preferences = [item for item in items if item["key"] == "windowed-vrr-preferences"]
        self.assertEqual(len(items), 61)
        self.assertEqual(len(preferences), 1)
        self.assertIsNotNone(preferences[0]["fix"])
        self.assertTrue(
            "not guaranteed" in preferences[0]["description"].lower()
            or "garanti edilmez" in preferences[0]["description"].lower()
        )
        self.assertFalse(any("Variable Refresh" in item["name"] for item in items))


class CommandParsingTests(unittest.TestCase):
    def test_selection_parser_accepts_only_documented_ranges(self):
        self.assertEqual(win_optimizer.parse_selection("3, 6, 17-20", set(range(1, 22)), set(range(1, 22))), ([3, 6, 17, 18, 19, 20], True))
        for invalid in ("3-6-17", "-2", "6-3", "1, 999"):
            self.assertEqual(
                win_optimizer.parse_selection(invalid, set(range(1, 22)), set(range(1, 22))),
                ([], False),
            )

    def test_nagle_report_names_the_values_it_checks(self):
        adapters = [{
            "Name": "Ethernet",
            "TcpAckFrequency": win_optimizer.RegistryRead("value", 1, win_optimizer.winreg.REG_DWORD),
            "TCPNoDelay": win_optimizer.RegistryRead("value", 0, win_optimizer.winreg.REG_DWORD),
        }]

        status = win_optimizer.describe_nagle_settings(adapters)

        self.assertIn("TcpAckFrequency=1", status)
        self.assertIn("TCPNoDelay=0", status)
        self.assertTrue("not confirmed" in status.lower() or "doğrulanmadı" in status.lower())

    def test_dynamic_tick_does_not_claim_a_state_when_output_is_unrecognized(self):
        unknown = win_optimizer.describe_dynamic_tick(
            win_optimizer.CommandResult(0, "localized or truncated output")
        )
        self.assertTrue("unknown" in unknown.lower() or "bilinmiyor" in unknown.lower())
        self.assertTrue(win_optimizer.parse_dynamic_tick_output("disabledynamictick Yes"))
        self.assertFalse(win_optimizer.parse_dynamic_tick_output("disabledynamictick No"))
        self.assertIsNone(win_optimizer.parse_dynamic_tick_output("disabledynamictick maybe"))


class GuiSafetyTests(unittest.TestCase):
    def test_window_close_is_blocked_while_an_operation_is_running(self):
        app = win_optimizer_gui.OptimizerApp.__new__(win_optimizer_gui.OptimizerApp)
        app.busy = True
        app.destroy = MagicMock()

        with patch.object(win_optimizer_gui.messagebox, "showwarning") as showwarning:
            app._on_close()

        showwarning.assert_called_once()
        app.destroy.assert_not_called()

    def test_window_close_is_allowed_when_idle(self):
        app = win_optimizer_gui.OptimizerApp.__new__(win_optimizer_gui.OptimizerApp)
        app.busy = False
        app.destroy = MagicMock()

        app._on_close()

        app.destroy.assert_called_once()


class JournalRecoveryTests(unittest.TestCase):
    def _history_paths(self, root):
        app_data = os.path.join(root, "WinOptimizer")
        return app_data, os.path.join(app_data, "changes.json")

    def test_apply_selected_journals_unique_ids_and_marks_complete(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app_data, history_path = self._history_paths(temp_dir)
            before = {"exists": True, "value": 1, "type": win_optimizer.winreg.REG_DWORD}
            after = {"exists": True, "value": 0, "type": win_optimizer.winreg.REG_DWORD}

            def apply_value():
                entry = win_optimizer.record_registry_before(
                    win_optimizer.winreg.HKEY_CURRENT_USER,
                    r"System\GameConfigStore",
                    "GameDVR_Enabled",
                    0,
                    win_optimizer.winreg.REG_DWORD,
                )
                entry["after"] = after
                win_optimizer._save_history()

            item = {"name": "Disable GameDVR", "fix": apply_value}
            with (
                patch.object(win_optimizer, "APP_DATA_DIR", app_data),
                patch.object(win_optimizer, "HISTORY_PATH", history_path),
                patch.object(win_optimizer, "ACTIVE_CHANGE", None),
                patch.object(win_optimizer, "ACTIVE_ITEM", None),
                patch.object(win_optimizer, "_read_registry_state", return_value=before),
                patch.object(win_optimizer, "record_registry_after"),
            ):
                first_result = win_optimizer.apply_selected([item], {1})
                first = win_optimizer._load_history()["changes"][0]
                second_result = win_optimizer.apply_selected([item], {1})
                history = win_optimizer._load_history()

            self.assertEqual(first_result[0]["level"], "success")
            self.assertEqual(second_result[0]["level"], "success")
            self.assertNotEqual(first["id"], history["changes"][1]["id"])
            self.assertTrue(uuid.UUID(history["changes"][0]["id"]))
            self.assertTrue(all(change["status"] == "complete" for change in history["changes"]))

    def test_recovery_restores_only_the_selected_operation_and_keeps_allowlist(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app_data, history_path = self._history_paths(temp_dir)
            selected_id = str(uuid.uuid4())
            other_id = str(uuid.uuid4())
            history = {
                "version": 1,
                "changes": [
                    {
                        "id": selected_id,
                        "name": "Interrupted GameDVR update",
                        "created_at": "2026-01-01T00:00:00",
                        "status": "in_progress",
                        "values": [{
                            "root": "HKEY_CURRENT_USER",
                            "path": r"System\GameConfigStore",
                            "name": "GameDVR_Enabled",
                            "before": {"exists": True, "value": 1, "type": win_optimizer.winreg.REG_DWORD},
                            "after": {"exists": True, "value": 0, "type": win_optimizer.winreg.REG_DWORD},
                        }],
                    },
                    {
                        "id": other_id,
                        "name": "Other operation",
                        "created_at": "2026-01-01T00:01:00",
                        "status": "complete",
                        "values": [{
                            "root": "HKEY_CURRENT_USER",
                            "path": r"Software\Microsoft\Windows\CurrentVersion\Run",
                            "name": "Unsafe",
                            "before": {"exists": True, "value": "old", "type": win_optimizer.winreg.REG_SZ},
                            "after": {"exists": True, "value": "new", "type": win_optimizer.winreg.REG_SZ},
                        }],
                    },
                ],
            }
            os.makedirs(app_data)
            with open(history_path, "w", encoding="utf-8") as file:
                json.dump(history, file)
            key_context = MagicMock()
            key = object()
            key_context.__enter__.return_value = key

            with (
                patch.object(win_optimizer, "APP_DATA_DIR", app_data),
                patch.object(win_optimizer, "HISTORY_PATH", history_path),
                patch.object(win_optimizer, "ACTIVE_CHANGE", None),
                patch.object(
                    win_optimizer,
                    "_read_registry_state",
                    return_value={"exists": True, "value": 0, "type": win_optimizer.winreg.REG_DWORD},
                ),
                patch.object(win_optimizer.winreg, "CreateKey", return_value=key_context),
                patch.object(win_optimizer.winreg, "SetValueEx") as set_value,
            ):
                results = win_optimizer.recover_interrupted_changes(interactive=False)
                remaining = win_optimizer._load_history()["changes"]

            self.assertTrue(any(result["level"] == "success" for result in results), results)
            set_value.assert_called_once_with(
                key, "GameDVR_Enabled", 0, win_optimizer.winreg.REG_DWORD, 1
            )
            self.assertEqual([change["id"] for change in remaining], [other_id])

    def test_corrupt_status_is_rejected_without_coercion(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            _, history_path = self._history_paths(temp_dir)
            os.makedirs(os.path.dirname(history_path))
            with open(history_path, "w", encoding="utf-8") as file:
                json.dump({
                    "version": 1,
                    "changes": [{
                        "id": str(uuid.uuid4()),
                        "name": "Bad entry",
                        "created_at": "2026-01-01T00:00:00",
                        "status": [],
                        "values": [],
                    }],
                }, file)
            with patch.object(win_optimizer, "HISTORY_PATH", history_path):
                with self.assertRaisesRegex(ValueError, "Invalid change status"):
                    win_optimizer._load_history()

    def test_gpu_preference_update_refuses_to_overwrite_a_newer_registry_value(self):
        stale = win_optimizer.RegistryRead(
            "value", "UserChoice=old;", win_optimizer.winreg.REG_SZ
        )
        changed = {
            "exists": True,
            "value": "UserChoice=new;",
            "type": win_optimizer.winreg.REG_SZ,
        }
        with (
            patch.object(win_optimizer, "get_sz", return_value=stale),
            patch.object(win_optimizer, "ACTIVE_CHANGE", {"version": 1, "changes": []}),
            patch.object(win_optimizer, "ACTIVE_ITEM", {"values": []}),
            patch.object(win_optimizer, "_read_registry_state", return_value=changed),
            patch.object(win_optimizer, "_save_history"),
            patch.object(win_optimizer.winreg, "CreateKey") as create_key,
        ):
            with self.assertRaisesRegex(RuntimeError, "changed after it was read"):
                win_optimizer.apply_gpu_preference_updates(
                    "DirectXUserGlobalGPUPreferences", {"VRROptimizeEnable": "1"}
                )

        create_key.assert_not_called()


if __name__ == "__main__":
    unittest.main()
