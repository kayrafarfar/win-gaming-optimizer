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
            patch.object(
                win_optimizer,
                "query_service_statuses",
                return_value=(win_optimizer.CommandResult(0, "[]"), {}),
            ),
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
            patch.object(win_optimizer, "get_dir_size_mb", return_value=(0, [])),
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
        chrome = next(item for item in items if item["name"] == win_optimizer.t(
            "Chrome Donanım Hızlandırma", "Chrome Hardware Acceleration"
        ))
        self.assertIn(win_optimizer.t("Bilinmiyor", "Unknown"), chrome["status"])
        cache = next(item for item in items if item["name"] == win_optimizer.t(
            "TEMP ve DirectX/NVIDIA Shader Önbelleği", "TEMP & DirectX/NVIDIA Shader Cache"
        ))
        self.assertTrue("file" in cache["status"].lower() or "dosya" in cache["status"].lower())


class ChromeAndServiceStatusTests(unittest.TestCase):
    def test_chrome_hardware_acceleration_requires_a_valid_profile_value(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            result = win_optimizer.read_chrome_hardware_acceleration(temp_dir)
            self.assertEqual(result.state, "missing")
            self.assertIn(
                win_optimizer.t("Bilinmiyor", "Unknown"),
                win_optimizer.describe_chrome_hardware_acceleration(result),
            )

            state_path = os.path.join(
                temp_dir, "Google", "Chrome", "User Data", "Local State"
            )
            os.makedirs(os.path.dirname(state_path))
            with open(state_path, "w", encoding="utf-8") as file:
                file.write("{ malformed")
            malformed = win_optimizer.read_chrome_hardware_acceleration(temp_dir)
            self.assertEqual(malformed.state, "error")
            self.assertIn(
                win_optimizer.t("Bilinmiyor", "Unknown"),
                win_optimizer.describe_chrome_hardware_acceleration(malformed),
            )

            with open(state_path, "w", encoding="utf-8") as file:
                json.dump({"hardware_acceleration_mode": {"enabled": False}}, file)
            disabled = win_optimizer.read_chrome_hardware_acceleration(temp_dir)
            self.assertEqual((disabled.state, disabled.value), ("value", False))
            self.assertTrue("Disabled" in win_optimizer.describe_chrome_hardware_acceleration(disabled)
                            or "Kapalı" in win_optimizer.describe_chrome_hardware_acceleration(disabled))

    def test_chrome_read_access_error_is_unknown_not_enabled(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch("builtins.open", side_effect=PermissionError("access denied")):
                result = win_optimizer.read_chrome_hardware_acceleration(temp_dir)

        self.assertEqual(result.state, "error")
        status = win_optimizer.describe_chrome_hardware_acceleration(result)
        self.assertTrue("Unknown" in status or "Bilinmiyor" in status)
        self.assertNotIn("Enabled", status)

    def test_service_output_reports_start_mode_and_runtime_state_separately(self):
        result = win_optimizer.CommandResult(0)
        services = win_optimizer.parse_service_statuses(
            '[{"Name":"SysMain","StartMode":"Auto","State":"Stopped"}]',
            ("SysMain",),
        )
        status = win_optimizer.describe_service_status(result, services, "SysMain")

        self.assertIn(win_optimizer.t("Otomatik", "Automatic"), status)
        self.assertIn(win_optimizer.t("Durduruldu", "Stopped"), status)
        self.assertIn(win_optimizer.t("Başlangıç türü", "Start type"), status)
        self.assertIn(win_optimizer.t("mevcut çalışma durumu", "current state"), status)
        self.assertNotIn("Enabled/manual", status)

    def test_service_query_failure_and_missing_service_are_not_guessed(self):
        failed = win_optimizer.describe_service_status(
            win_optimizer.CommandResult(error="CIM denied"), {}, "SysMain"
        )
        missing = win_optimizer.describe_service_status(
            win_optimizer.CommandResult(0, "[]"), {}, "SysMain"
        )

        self.assertIn(win_optimizer.t("Bilinmiyor", "Unknown"), failed)
        self.assertTrue(
            "not found" in missing.lower() or "bulunamadı" in missing.lower()
        )

    def test_service_query_rejects_untrusted_names_before_shell_construction(self):
        with patch.object(win_optimizer, "run_ps") as run_ps:
            with self.assertRaisesRegex(ValueError, "Invalid service name"):
                win_optimizer.query_service_statuses(("SysMain'; Remove-Item *",))

        run_ps.assert_not_called()


class CacheMeasurementTests(unittest.TestCase):
    def test_cache_size_is_measurement_only_and_does_not_remove_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = os.path.join(temp_dir, "cache.bin")
            with open(file_path, "wb") as file:
                file.write(b"cache-data")

            size, errors = win_optimizer.get_dir_size_mb([temp_dir])
            status = win_optimizer.describe_cache_directory_sizes([temp_dir])

            self.assertEqual(size, 0.0)
            self.assertFalse(errors)
            self.assertTrue(os.path.isfile(file_path))
            self.assertTrue(
                "no files deleted" in status.lower()
                or "dosya silinmedi" in status.lower()
            )

    def test_unavailable_directories_are_not_reported_as_zero_size(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            status = win_optimizer.describe_cache_directory_sizes(
                [os.path.join(temp_dir, "missing")]
            )

        self.assertTrue("unavailable" in status.lower() or "ölçülemedi" in status.lower())

    def test_partial_cache_scan_is_not_reported_as_complete(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            def failing_walk(path, onerror):
                onerror(PermissionError("access denied"))
                return iter(())

            with patch.object(win_optimizer.os, "walk", side_effect=failing_walk):
                status = win_optimizer.describe_cache_directory_sizes([temp_dir])

        self.assertTrue("partial measurement" in status or "ölçüm kısmi" in status)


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

    def test_interrupted_history_enables_explicit_recovery_control(self):
        app = win_optimizer_gui.OptimizerApp.__new__(win_optimizer_gui.OptimizerApp)
        app.busy = False
        app.history_list = MagicMock()
        app.recovery_button = MagicMock()
        app.undo_entries = []
        entry = {
            "display_id": 1,
            "id": str(uuid.uuid4()),
            "name": "Interrupted setting",
            "created_at": "2026-01-01",
            "value_count": 1,
            "status": "needs_recovery",
        }
        with patch.object(win_optimizer, "get_undo_entries", return_value=[entry]):
            app.refresh_history()

        app.recovery_button.configure.assert_called_with(state="normal")
        rendered = " ".join(
            str(call.args[1]) for call in app.history_list.insert.call_args_list
        )
        self.assertIn("Interrupted setting", rendered)
        self.assertTrue("Recovery needed" in rendered or "Kurtarma gerekli" in rendered)

    def test_recovery_requires_confirmation_and_starts_recovery_worker(self):
        app = win_optimizer_gui.OptimizerApp.__new__(win_optimizer_gui.OptimizerApp)
        app.undo_entries = [{
            "id": str(uuid.uuid4()),
            "status": "in_progress",
        }]
        app._start_worker = MagicMock()
        with patch.object(win_optimizer_gui.messagebox, "askyesno", return_value=True):
            app.recover_interrupted()

        app._start_worker.assert_called_once()
        self.assertEqual(app._start_worker.call_args.args[0], "recover")

    def test_recovery_cancellation_does_not_start_worker(self):
        app = win_optimizer_gui.OptimizerApp.__new__(win_optimizer_gui.OptimizerApp)
        app.undo_entries = [{"id": str(uuid.uuid4()), "status": "needs_recovery"}]
        app._start_worker = MagicMock()
        with patch.object(win_optimizer_gui.messagebox, "askyesno", return_value=False):
            app.recover_interrupted()

        app._start_worker.assert_not_called()


class VersionInfoTests(unittest.TestCase):
    def test_version_is_shared_with_cli_and_documented(self):
        self.assertEqual(win_optimizer.APP_VERSION, "1.0.0")
        root = os.path.dirname(os.path.dirname(__file__))
        with open(os.path.join(root, "version_info.txt"), "r", encoding="utf-8") as file:
            version_info = file.read()
        with open(os.path.join(root, "README.md"), "r", encoding="utf-8") as file:
            readme = file.read()
        self.assertIn("filevers=(1, 0, 0, 0)", version_info)
        self.assertIn("ProductVersion', '1.0.0.0'", version_info)
        self.assertIn("v1.0.0", readme)
        output = MagicMock()
        with patch.object(win_optimizer.sys, "argv", ["win_optimizer.py", "--version"]), patch(
            "builtins.print", output
        ):
            result = win_optimizer.main()

        self.assertEqual(result, 0)
        output.assert_called_once_with(win_optimizer.APP_VERSION)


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
