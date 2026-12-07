import ctypes
import datetime
import json
import locale
import os
import re
import subprocess
import sys
import uuid
import winreg
from ctypes import wintypes

os.system("")
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
DIM = "\033[90m"
BOLD = "\033[1m"
RESET = "\033[0m"

APP_DATA_ROOT = os.environ.get("LOCALAPPDATA") or os.path.join(
    os.path.expanduser("~"), "AppData", "Local"
)
APP_DATA_DIR = os.path.join(APP_DATA_ROOT, "WinOptimizer")
HISTORY_PATH = os.path.join(APP_DATA_DIR, "changes.json")
APP_VERSION = "1.0.0"
ACTIVE_CHANGE = None
ACTIVE_ITEM = None
SERVICE_NAMES = ("SysMain", "DiagTrack", "dmwappushservice", "WerSvc", "WSearch")
RESTORABLE_REGISTRY_VALUES = {
    r"Software\Microsoft\DirectX\UserGpuPreferences": None,
    r"System\GameConfigStore": {"GameDVR_Enabled"},
    r"Software\Microsoft\Windows\CurrentVersion\GameDVR": {"AppCaptureEnabled"},
}
PROFILE_PRESETS = {
    "default": set(),
    "balanced": {"disable-gamedvr"},
    "gaming": {
        "windowed-vrr-preferences",
        "cs2-high-performance-gpu",
        "disable-gamedvr",
        "disable-xbox-capture",
    },
    "competitive": {
        "cs2-high-performance-gpu",
        "disable-gamedvr",
        "disable-xbox-capture",
    },
    "cs2": {"cs2-high-performance-gpu"},
}


def detect_lang():
    for i, arg in enumerate(sys.argv[1:]):
        a = arg.lower()
        if a in ("--tr", "tr", "--lang=tr"):
            return "tr"
        if a in ("--en", "en", "--lang=en"):
            return "en"
        if a == "--lang" and i + 2 < len(sys.argv):
            nxt = sys.argv[i + 2].lower()
            if nxt.startswith("tr"):
                return "tr"
            if nxt.startswith("en"):
                return "en"
    try:
        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        if (lang_id & 0x3FF) == 0x1F:
            return "tr"
    except Exception:
        pass
    loc = (locale.getdefaultlocale()[0] or "").lower()
    return "tr" if loc.startswith("tr") else "en"


LANG = detect_lang()

UI = {
    "tr": {
        "title": f"=== WINDOWS & OYUN PERFORMANS OPTİMİZASYON ARACI v{APP_VERSION} ===",
        "scanning": "Sistem ayarları taranıyor...",
        "summary": "Özet -> Denetim: {total} | Uygulanabilir değişiklik: {actionable} | Uyarı [!]: {warn} | Optimum: {ok} | Bilgi [i]: {info}",
        "no_fix": "Güvenle otomatik uygulanabilecek bir ayar bulunamadı.",
        "select_title": "Seçim Yapın:",
        "opt_y": "  s          -> Kullanılabilir, geri alınabilir ayarları uygula",
        "opt_n": "  n          -> Hiçbirini uygulama ve çık",
        "opt_num": "  sayılar    -> Seçilen ayarları uygula (örn: 3, 6, 17-20; aralık başlangıç-bitiş)",
        "opt_r": "  u          -> Önceki bir değişikliği geri al",
        "prompt": "Seçiminiz (s / n / u / 3, 6, 17-20): ",
        "invalid": "[!] Geçersiz giriş.",
        "applying": "\nSeçilen {count} ayar uygulanıyor...\n",
        "applied": "[+] Uygulandı:",
        "not_fixable": "[i] Yalnızca bilgi; güvenli otomatik işlem yok:",
        "err": "[-] Hata:",
        "cancelled": "İşlem iptal edildi.",
        "done": "Seçilen işlemler tamamlandı; hata mesajlarını kontrol edin. Gerekirse Windows'u yeniden başlatın.",
        "cat_gpu": "1. EKRAN VE GPU AYARLARI",
        "cat_cpu": "2. GÜÇ VE İŞLEMCİ YÖNETİMİ",
        "cat_game": "3. OYUN VE MULTİMEDYA ÖNCELİĞİ",
        "cat_input": "4. FARE, KLAVYE VE GİRİŞ GECİKMESİ",
        "cat_net": "5. AĞ VE ÇEVRİMİÇİ GECİKME (PING/JITTER)",
        "cat_mem": "6. DEPOLAMA, BELLEK VE DOSYA SİSTEMİ",
        "cat_ui": "7. MASAÜSTÜ VE GÖRSEL EFEKTLER",
        "cat_bg": "8. ARKA PLAN, TELEMETRİ VE GÜVENLİK",
    },
    "en": {
        "title": f"=== WINDOWS & GAMING PERFORMANCE OPTIMIZER v{APP_VERSION} ===",
        "scanning": "Scanning system settings...",
        "summary": "Summary -> Checks: {total} | Actionable changes: {actionable} | Warnings [!]: {warn} | Optimal: {ok} | Info [i]: {info}",
        "no_fix": "No broadly safe automatic changes are available.",
        "select_title": "Choose Action:",
        "opt_y": "  s          -> Apply available, reversible settings",
        "opt_n": "  n          -> Apply none and exit",
        "opt_num": "  numbers    -> Apply selected items (e.g. 3, 6, 17-20; ranges use start-end)",
        "opt_r": "  u          -> Undo a previous change",
        "prompt": "Your choice (s / n / u / 3, 6, 17-20): ",
        "invalid": "[!] Invalid input.",
        "applying": "\nApplying {count} selected setting(s)...\n",
        "applied": "[+] Applied:",
        "not_fixable": "[i] Informational only; no safe automatic action:",
        "err": "[-] Error:",
        "cancelled": "Cancelled.",
        "done": "Selected operations finished; review any errors above. Restart Windows if needed.",
        "cat_gpu": "1. DISPLAY & GPU SETTINGS",
        "cat_cpu": "2. POWER & CPU MANAGEMENT",
        "cat_game": "3. GAMING & MULTIMEDIA PRIORITY",
        "cat_input": "4. MOUSE, KEYBOARD & INPUT LATENCY",
        "cat_net": "5. NETWORK & ONLINE LATENCY (PING/JITTER)",
        "cat_mem": "6. STORAGE, MEMORY & FILE SYSTEM",
        "cat_ui": "7. DESKTOP & VISUAL EFFECTS",
        "cat_bg": "8. BACKGROUND APPS, TELEMETRY & SECURITY",
    },
}[LANG]


def t(tr_text, en_text):
    return tr_text if LANG == "tr" else en_text


class CommandResult:
    __slots__ = ("returncode", "stdout", "stderr", "error")

    def __init__(self, returncode=None, stdout="", stderr="", error=None):
        self.returncode = returncode
        self.stdout = stdout.strip()
        self.stderr = stderr.strip()
        self.error = error

    @property
    def succeeded(self):
        return self.returncode == 0 and self.error is None

    @property
    def failure_message(self):
        return self.error or self.stderr or self.stdout or f"Process exited with code {self.returncode}"


def run_cmd(cmd, check=False):
    try:
        p = subprocess.run(
            f"chcp 437 >nul && {cmd}",
            shell=True,
            capture_output=True,
            text=True,
            encoding="cp437",
            errors="replace",
            timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        result = CommandResult(p.returncode, p.stdout, p.stderr)
    except (OSError, subprocess.SubprocessError) as exc:
        result = CommandResult(error=str(exc))
        if check:
            raise RuntimeError(f"Could not run command: {cmd}: {exc}") from exc
    if check and not result.succeeded:
        raise RuntimeError(result.failure_message)
    return result


def run_ps(cmd, check=False):
    full_cmd = (
        "$ErrorActionPreference = 'Stop'; "
        "$ProgressPreference = 'SilentlyContinue'; "
        "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
        f"try {{ {cmd} }} catch {{ [Console]::Error.WriteLine($_.Exception.Message); exit 1 }}"
    )
    try:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", full_cmd],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        result = CommandResult(p.returncode, p.stdout, p.stderr)
    except (OSError, subprocess.SubprocessError) as exc:
        result = CommandResult(error=str(exc))
        if check:
            raise RuntimeError(f"Could not run PowerShell command: {cmd}: {exc}") from exc
    if check and not result.succeeded:
        raise RuntimeError(result.failure_message)
    return result


class RegistryRead:
    __slots__ = ("state", "value", "value_type", "error")

    def __init__(self, state, value=None, value_type=None, error=None):
        self.state = state
        self.value = value
        self.value_type = value_type
        self.error = error

    def __str__(self):
        return str(self.value) if self.state == "value" else registry_unknown_text(self)


def read_registry_value(root, path, name):
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as key:
            value, value_type = winreg.QueryValueEx(key, name)
    except FileNotFoundError:
        return RegistryRead("missing")
    except OSError as exc:
        return RegistryRead("error", error=str(exc))
    return RegistryRead("value", value, value_type)


def get_dword(root, path, name):
    result = read_registry_value(root, path, name)
    if result.state != "value":
        return result
    if result.value_type != winreg.REG_DWORD:
        return RegistryRead("error", error=f"Expected REG_DWORD, found type {result.value_type}")
    return RegistryRead("value", int(result.value), result.value_type)


def set_dword(root, path, name, value):
    tracked = record_registry_before(root, path, name, int(value), winreg.REG_DWORD)
    with winreg.CreateKey(root, path) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(value))
    record_registry_after(tracked, root, path, name)


def get_sz(root, path, name):
    result = read_registry_value(root, path, name)
    if result.state != "value":
        return result
    if result.value_type not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
        return RegistryRead("error", error=f"Expected REG_SZ, found type {result.value_type}")
    return RegistryRead("value", str(result.value), result.value_type)


def registry_unknown_text(result):
    if result.state == "missing":
        return t("Ayarlanmamış (Windows varsayılanı kullanılıyor)", "Not configured (using Windows default)")
    detail = f": {result.error}" if result.error else ""
    return t(f"Kayıt defteri okunamadı{detail}", f"Registry read failed{detail}")


def power_unknown_text(result):
    if result.state == "missing":
        return t("Bu güç ayarı bu planda bulunmuyor", "Power setting is unavailable in this plan")
    detail = f": {result.error}" if result.error else ""
    return t(f"Güç ayarı okunamadı{detail}", f"Power setting read failed{detail}")


def describe_registry_value(result, formatter):
    if result.state != "value":
        return registry_unknown_text(result)
    return formatter(result.value)


def describe_power_value(result, formatter):
    if result.state != "value":
        return power_unknown_text(result)
    return formatter(result.value)


def describe_binary_registry_value(result, enabled_value=1):
    return describe_registry_value(
        result,
        lambda value: (
            t("Açık", "Enabled") if value == enabled_value else
            t("Kapalı", "Disabled") if value in (0, 1) else
            t(f"Değer: {value}", f"Value: {value}")
        ),
    )


def set_sz(root, path, name, value, expected_before=None):
    tracked = record_registry_before(
        root, path, name, str(value), winreg.REG_SZ, expected_before=expected_before
    )
    with winreg.CreateKey(root, path) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_SZ, str(value))
    record_registry_after(tracked, root, path, name)


def _registry_root_name(root):
    if root == winreg.HKEY_CURRENT_USER:
        return "HKEY_CURRENT_USER"
    raise ValueError("Only current-user registry settings can be changed by this tool.")


def _registry_root(name):
    if name != "HKEY_CURRENT_USER":
        raise ValueError(f"Unsupported registry root for rollback: {name}")
    return winreg.HKEY_CURRENT_USER


def _encode_registry_data(value):
    if isinstance(value, bytes):
        return {"type": "bytes", "value": list(value)}
    if isinstance(value, tuple):
        return {"type": "tuple", "value": list(value)}
    return value


def _registry_state_from_read(result):
    if result.state == "missing":
        return {"exists": False}
    if result.state != "value":
        raise RuntimeError(f"Could not verify the current registry value: {result.error}")
    return {
        "exists": True,
        "value": _encode_registry_data(result.value),
        "type": result.value_type,
    }


def _decode_registry_data(value):
    if isinstance(value, dict) and value.get("type") == "bytes":
        return bytes(value["value"])
    if isinstance(value, dict) and value.get("type") == "tuple":
        return tuple(value["value"])
    return value


def _read_registry_state(root_name, path, name):
    root = _registry_root(root_name)
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as key:
            value, value_type = winreg.QueryValueEx(key, name)
        return {
            "exists": True,
            "value": _encode_registry_data(value),
            "type": value_type,
        }
    except FileNotFoundError:
        return {"exists": False}


def _is_restorable_registry_target(root_name, path, name):
    allowed_names = RESTORABLE_REGISTRY_VALUES.get(path)
    if root_name != "HKEY_CURRENT_USER" or path not in RESTORABLE_REGISTRY_VALUES:
        return False
    if allowed_names is not None:
        return name in allowed_names
    return name == "DirectXUserGlobalGPUPreferences" or os.path.basename(name).lower() in {
        "cs2.exe", "chrome.exe", "msedge.exe"
    }


def _save_history():
    if ACTIVE_CHANGE is None:
        return
    os.makedirs(APP_DATA_DIR, exist_ok=True)
    temp_path = HISTORY_PATH + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(ACTIVE_CHANGE, file, ensure_ascii=False, indent=2)
    os.replace(temp_path, HISTORY_PATH)


def _load_history():
    if not os.path.exists(HISTORY_PATH):
        return {"version": 1, "changes": []}
    with open(HISTORY_PATH, "r", encoding="utf-8") as file:
        history = json.load(file)
    if not isinstance(history, dict) or history.get("version") != 1 or not isinstance(history.get("changes"), list):
        raise ValueError("Unsupported or invalid change history format.")
    for change in history["changes"]:
        operation_id = change.get("id") if isinstance(change, dict) else None
        valid_id = type(operation_id) is int
        if isinstance(operation_id, str):
            try:
                valid_id = str(uuid.UUID(operation_id)) == operation_id
            except ValueError:
                valid_id = False
        if (not isinstance(change, dict) or not valid_id
                or not isinstance(change.get("name"), str) or not isinstance(change.get("created_at"), str)
                or not isinstance(change.get("values"), list)):
            raise ValueError("Invalid change entry in undo history.")
        status = change.get("status", "complete")
        if not isinstance(status, str) or status not in {"in_progress", "needs_recovery", "complete"}:
            raise ValueError("Invalid change status in undo history.")
        for entry in change["values"]:
            if (not isinstance(entry, dict) or not isinstance(entry.get("root"), str)
                    or not isinstance(entry.get("path"), str) or not isinstance(entry.get("name"), str)
                    or not isinstance(entry.get("before"), dict)
                    or (entry.get("after") is not None and not isinstance(entry.get("after"), dict))):
                raise ValueError("Invalid registry entry in undo history.")
            for state in (entry["before"], entry["after"]):
                if state is not None and (
                    not isinstance(state.get("exists"), bool)
                    or (state["exists"] and ("value" not in state or not isinstance(state.get("type"), int)))
                ):
                    raise ValueError("Invalid registry state in undo history.")
    return history


def record_registry_before(root, path, name, expected_value, expected_type, expected_before=None):
    if ACTIVE_CHANGE is None or ACTIVE_ITEM is None:
        return None
    root_name = _registry_root_name(root)
    if not _is_restorable_registry_target(root_name, path, name):
        raise ValueError(f"Registry value is not enabled for reversible changes: {path}\\{name}")
    before = _read_registry_state(root_name, path, name)
    if expected_before is not None and before != expected_before:
        raise RuntimeError("The registry value changed after it was read; no change was applied.")
    for entry in ACTIVE_ITEM["values"]:
        if entry["root"] == root_name and entry["path"] == path and entry["name"] == name:
            entry["after"] = {
                "exists": True,
                "value": _encode_registry_data(expected_value),
                "type": expected_type,
            }
            _save_history()
            return entry
    entry = {
        "root": root_name,
        "path": path,
        "name": name,
        "before": before,
        "after": {
            "exists": True,
            "value": _encode_registry_data(expected_value),
            "type": expected_type,
        },
    }
    ACTIVE_ITEM["values"].append(entry)
    _save_history()
    return entry


def record_registry_after(entry, root, path, name):
    if entry is None:
        return
    entry["after"] = _read_registry_state(_registry_root_name(root), path, name)
    _save_history()


def restore_registry_entry(entry):
    if not _is_restorable_registry_target(entry.get("root"), entry.get("path"), entry.get("name", "")):
        return False
    root = _registry_root(entry["root"])
    if entry["after"] is None:
        return _read_registry_state(entry["root"], entry["path"], entry["name"]) == entry["before"]
    current = _read_registry_state(entry["root"], entry["path"], entry["name"])
    if current == entry["before"]:
        return True
    if current != entry["after"]:
        return False

    before = entry["before"]
    if before["exists"]:
        with winreg.CreateKey(root, entry["path"]) as key:
            winreg.SetValueEx(
                key,
                entry["name"],
                0,
                before["type"],
                _decode_registry_data(before["value"]),
            )
    else:
        try:
            with winreg.OpenKey(root, entry["path"], 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, entry["name"])
        except FileNotFoundError:
            pass
    return True


POWER_PROCESSOR_SUBGROUP = "54533251-82be-4824-96c1-47b60b740d00"
POWER_USB_SUBGROUP = "2a737441-1930-4402-8d77-b2bebba308a3"
POWER_WIFI_SUBGROUP = "19cbb8fa-5279-450e-9fac-8a3d5fedd0c1"
POWER_SETTINGS = {
    "893dee8e-2bef-41e0-89c6-b55d0929964c": POWER_PROCESSOR_SUBGROUP,
    "bc5038f7-23e0-4960-96da-33abaf5935ec": POWER_PROCESSOR_SUBGROUP,
    "0cc5b647-c1df-4637-891a-dec35c318583": POWER_PROCESSOR_SUBGROUP,
    "be337238-0d82-4146-a960-4f3749d470c7": POWER_PROCESSOR_SUBGROUP,
    "94d3a615-a899-4ac5-ae2b-e4d8f634367f": POWER_PROCESSOR_SUBGROUP,
    "48e6b7a6-50f5-4782-a5d4-53bb8f07e226": POWER_USB_SUBGROUP,
    "12bbebe6-58d6-4636-95bb-3217ef867c1a": POWER_WIFI_SUBGROUP,
}
POWER_SCHEME_NAMES = {
    "381b4222-f694-41f0-9685-ff5bb260df2e": ("Dengeli", "Balanced"),
    "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c": ("Yüksek Performans", "High Performance"),
    "e9a42b02-d5df-448d-aa00-03f14749eb61": ("Nihai Performans", "Ultimate Performance"),
    "a1841308-3541-4fab-bc81-f71556f20b4a": ("Güç Tasarrufu", "Power Saver"),
}


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]


def _guid_pointer(guid_text):
    return ctypes.cast(
        ctypes.create_string_buffer(uuid.UUID(guid_text).bytes_le),
        ctypes.POINTER(_GUID),
    )


def _active_power_scheme_guid():
    try:
        powrprof = ctypes.WinDLL("powrprof.dll", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        get_active_scheme = powrprof.PowerGetActiveScheme
        get_active_scheme.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.POINTER(_GUID))]
        get_active_scheme.restype = ctypes.c_uint32
        scheme_pointer = ctypes.POINTER(_GUID)()
        result = get_active_scheme(None, ctypes.byref(scheme_pointer))
        if result:
            return RegistryRead("error", error=f"PowerGetActiveScheme returned {result}")
        try:
            scheme_uuid = uuid.UUID(bytes_le=ctypes.string_at(scheme_pointer, ctypes.sizeof(_GUID)))
            return RegistryRead("value", str(scheme_uuid))
        finally:
            local_free = kernel32.LocalFree
            local_free.argtypes = [ctypes.c_void_p]
            local_free.restype = ctypes.c_void_p
            local_free(ctypes.cast(scheme_pointer, ctypes.c_void_p))
    except (AttributeError, OSError, ValueError) as exc:
        return RegistryRead("error", error=str(exc))


def _power_read_ac_value_index(scheme_guid, subgroup_guid, setting_guid):
    try:
        powrprof = ctypes.WinDLL("powrprof.dll", use_last_error=True)
        read_value = powrprof.PowerReadACValueIndex
        read_value.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_GUID),
            ctypes.POINTER(_GUID),
            ctypes.POINTER(_GUID),
            ctypes.POINTER(ctypes.c_uint32),
        ]
        read_value.restype = ctypes.c_uint32
        value = ctypes.c_uint32()
        result = read_value(
            None,
            _guid_pointer(scheme_guid),
            _guid_pointer(subgroup_guid),
            _guid_pointer(setting_guid),
            ctypes.byref(value),
        )
        if result == 2:
            return RegistryRead("missing")
        if result:
            return RegistryRead("error", error=f"PowerReadACValueIndex returned {result}")
        return RegistryRead("value", value.value)
    except (AttributeError, OSError, ValueError) as exc:
        return RegistryRead("error", error=str(exc))


def get_active_power_scheme():
    return _active_power_scheme_guid()


def power_scheme_label(result):
    if result.state != "value":
        return power_unknown_text(result)
    guid = result.value.lower()
    if guid in POWER_SCHEME_NAMES:
        return t(*POWER_SCHEME_NAMES[guid])
    return t(f"Özel/OEM planı ({guid})", f"Custom/OEM plan ({guid})")


def get_all_power_ac(scheme=None):
    scheme = scheme or _active_power_scheme_guid()
    if scheme.state != "value":
        return {guid: scheme for guid in POWER_SETTINGS}
    return {
        setting: _power_read_ac_value_index(scheme.value, subgroup, setting)
        for setting, subgroup in POWER_SETTINGS.items()
    }


def parse_service_statuses(output, expected_names=SERVICE_NAMES):
    data = json.loads(output)
    if data is None:
        data = []
    elif isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or any(not isinstance(item, dict) for item in data):
        raise ValueError("Service query returned an unexpected data shape.")

    expected = {name.casefold() for name in expected_names}
    services = {}
    for item in data:
        name = item.get("Name")
        start_mode = item.get("StartMode")
        state = item.get("State")
        if not isinstance(name, str) or name.casefold() not in expected:
            continue
        if not isinstance(start_mode, str) or not isinstance(state, str):
            continue
        services[name.casefold()] = {"start_mode": start_mode, "state": state}
    return services


def query_service_statuses(names=SERVICE_NAMES):
    if any(not re.fullmatch(r"[A-Za-z0-9_]+", name) for name in names):
        raise ValueError("Invalid service name.")
    filters = " OR ".join(f"Name='{name}'" for name in names)
    command = (
        f"$services = @(Get-CimInstance Win32_Service -Filter \"{filters}\" -ErrorAction Stop | "
        "Select-Object Name,StartMode,State); "
        "ConvertTo-Json -InputObject $services -Compress"
    )
    result = run_ps(command)
    if not result.succeeded:
        return result, {}
    try:
        return result, parse_service_statuses(result.stdout, names)
    except (TypeError, ValueError) as exc:
        return CommandResult(error=f"Invalid service query output: {exc}"), {}


def describe_service_status(result, services, name):
    if not result.succeeded:
        return t("Bilinmiyor (hizmet bilgisi alınamadı)", "Unknown (service information unavailable)") + f": {result.failure_message}"
    service = services.get(name.casefold())
    if service is None:
        return t("Hizmet bulunamadı veya bilgisi alınamadı", "Service not found or information unavailable")

    start_modes = {
        "boot": t("Önyükleme", "Boot"),
        "system": t("Sistem", "System"),
        "auto": t("Otomatik", "Automatic"),
        "manual": t("El ile", "Manual"),
        "disabled": t("Devre dışı", "Disabled"),
    }
    states = {
        "running": t("Çalışıyor", "Running"),
        "stopped": t("Durduruldu", "Stopped"),
        "start pending": t("Başlatılıyor", "Start pending"),
        "stop pending": t("Durduruluyor", "Stop pending"),
        "paused": t("Duraklatıldı", "Paused"),
        "continue pending": t("Devam ediyor", "Continue pending"),
        "pause pending": t("Duraklatılıyor", "Pause pending"),
    }
    mode = service["start_mode"]
    state = service["state"]
    mode_label = start_modes.get(mode.casefold(), t(f"Bilinmiyor ({mode})", f"Unknown ({mode})"))
    state_label = states.get(state.casefold(), t(f"Bilinmiyor ({state})", f"Unknown ({state})"))
    return t(
        f"Başlangıç türü: {mode_label}; mevcut çalışma durumu: {state_label}",
        f"Start type: {mode_label}; current state: {state_label}",
    )


def get_dir_size_mb(dirs):
    total = 0
    scanned_directories = 0
    errors = []

    def record_walk_error(error):
        errors.append(error)

    for d in dirs:
        if not d:
            continue
        try:
            if not os.path.exists(d):
                continue
            if not os.path.isdir(d):
                errors.append(OSError(f"Not a directory: {d}"))
                continue
            scanned_directories += 1
            for root, _, files in os.walk(d, onerror=record_walk_error):
                for f in files:
                    try:
                        total += os.path.getsize(os.path.join(root, f))
                    except OSError as exc:
                        errors.append(exc)
        except OSError as exc:
            errors.append(exc)
    if not scanned_directories and not errors:
        return None, errors
    return round(total / (1024 * 1024), 1), errors


def describe_cache_directory_sizes(dirs):
    size_mb, errors = get_dir_size_mb(dirs)
    if size_mb is None:
        return t("Boyut ölçülemedi (klasör bulunamadı)", "Size unavailable (directories not found)")
    status = f"{size_mb} MB; " + t("yalnızca boyut ölçümü, dosya silinmedi", "size only; no files deleted")
    if errors:
        status += t(
            f"; ölçüm kısmi ({len(errors)} okunamayan konum/dosya)",
            f"; partial measurement ({len(errors)} unreadable location(s)/file(s))",
        )
    return status


def begin_change_history():
    global ACTIVE_CHANGE
    ACTIVE_CHANGE = _load_history()
    ACTIVE_CHANGE["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")


def get_profile_selection(items, profile):
    profile_keys = PROFILE_PRESETS.get(profile)
    if profile_keys is None:
        raise ValueError(f"Unknown profile: {profile}")
    return {
        index for index, item in enumerate(items, 1)
        if item.get("key") in profile_keys and item["state"] == "warn" and item["fix"] is not None
    }


def parse_gpu_preferences(preferences):
    parsed = {}
    for entry in preferences.split(";"):
        key, separator, value = entry.partition("=")
        if separator:
            parsed[key.strip().casefold()] = value.strip()
    return parsed


def merge_gpu_preferences(preferences, updates):
    update_keys = {key.casefold(): (key, value) for key, value in updates.items()}
    merged = []
    seen_updates = set()
    for entry in preferences.split(";"):
        if not entry:
            continue
        key, separator, _ = entry.partition("=")
        normalized_key = key.strip().casefold()
        if separator and normalized_key in update_keys:
            if normalized_key not in seen_updates:
                original_key, value = update_keys[normalized_key]
                merged.append(f"{original_key}={value}")
                seen_updates.add(normalized_key)
        else:
            merged.append(entry)
    for normalized_key, (key, value) in update_keys.items():
        if normalized_key not in seen_updates:
            merged.append(f"{key}={value}")
    return ";".join(merged) + (";" if merged else "")


def apply_gpu_preference_updates(path, updates):
    root = winreg.HKEY_CURRENT_USER
    registry_path = r"Software\Microsoft\DirectX\UserGpuPreferences"
    current = get_sz(root, registry_path, path)
    expected_before = _registry_state_from_read(current)
    preferences = current.value if current.state == "value" else ""
    merged = merge_gpu_preferences(preferences, updates)
    set_sz(root, registry_path, path, merged, expected_before=expected_before)


def get_undo_entries():
    changes = _load_history()["changes"]
    return [
        {
            "display_id": display_id,
            "id": change["id"],
            "name": change["name"],
            "created_at": change["created_at"],
            "value_count": len(change["values"]),
            "status": change.get("status", "complete"),
        }
        for display_id, change in enumerate(reversed(changes), 1)
    ]


def begin_item_change(name):
    global ACTIVE_ITEM
    ACTIVE_ITEM = {
        "id": str(uuid.uuid4()),
        "name": name,
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "status": "in_progress",
        "values": [],
    }
    ACTIVE_CHANGE["changes"].append(ACTIVE_ITEM)
    try:
        _save_history()
    except Exception:
        ACTIVE_CHANGE["changes"].remove(ACTIVE_ITEM)
        ACTIVE_ITEM = None
        raise


def end_item_change(status="complete"):
    global ACTIVE_ITEM
    if ACTIVE_ITEM is not None:
        ACTIVE_ITEM["status"] = status
    ACTIVE_ITEM = None
    _save_history()


def apply_selected(items, selected):
    global ACTIVE_ITEM
    item_map = {index: item for index, item in enumerate(items, 1)}
    results = []
    try:
        begin_change_history()
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return [{"level": "error", "message": f"{t('Geri alma geçmişi başlatılamadı; değişiklik yapılmadı:', 'Could not start undo history; no changes were made:')} {exc}"}]

    for index in sorted(selected):
        item = item_map[index]
        if item["fix"] is None:
            results.append({"level": "info", "message": f"[{index}] {UI['not_fixable']} {item['name']}"})
            continue
        try:
            begin_item_change(item["name"])
        except (OSError, ValueError) as exc:
            results.append({"level": "error", "message": f"{t('Geri alma kaydı yazılamadı; sonraki ayarlar uygulanmadı:', 'Could not write undo journal; later settings were not applied:')} {exc}"})
            break
        try:
            item_status = "in_progress"
            item["fix"]()
            if ACTIVE_ITEM["values"]:
                item_status = "complete"
                results.append({"level": "success", "message": f"[{index}] {UI['applied']} {item['name']}"})
            else:
                ACTIVE_CHANGE["changes"].remove(ACTIVE_ITEM)
                item_status = "complete"
                results.append({"level": "info", "message": f"[{index}] {UI['not_fixable']} {item['name']}"})
        except Exception as exc:
            results.append({"level": "error", "message": f"[{index}] {UI['err']} {item['name']} ({exc})"})
            item_status = "needs_recovery"
            restored = []
            for entry in reversed(ACTIVE_ITEM["values"]):
                try:
                    if restore_registry_entry(entry):
                        restored.append(entry)
                    else:
                        results.append({"level": "warning", "message": f"{t('Otomatik geri alma atlandı; değer doğrulanamadı:', 'Automatic rollback skipped; value could not be verified:')} {entry['name']}"})
                except Exception as rollback_error:
                    results.append({"level": "error", "message": f"{t('Otomatik geri alma hatası:', 'Automatic rollback failed:')} {entry['name']} ({rollback_error})"})
            for entry in restored:
                ACTIVE_ITEM["values"].remove(entry)
            if not ACTIVE_ITEM["values"]:
                ACTIVE_CHANGE["changes"].remove(ACTIVE_ITEM)
        finally:
            try:
                end_item_change(item_status)
            except OSError as exc:
                results.append({"level": "error", "message": f"{t('Geri alma kaydı güncellenemedi:', 'Could not update undo journal:')} {exc}"})
    return results


def rollback_history(selection=None, interactive=True):
    global ACTIVE_CHANGE
    ACTIVE_CHANGE = _load_history()
    changes = ACTIVE_CHANGE["changes"]
    if not changes:
        message = t("Geri alınacak kayıtlı değişiklik yok.", "No recorded changes to undo.")
        if interactive:
            print(f"{YELLOW}{message}{RESET}")
        return [{"level": "info", "message": message}]

    indexed = list(enumerate(reversed(changes), 1))
    if interactive:
        for display_id, change in indexed:
            recovery_label = (
                t(" - kurtarma gerekli", " - recovery needed")
                if change.get("status") in {"in_progress", "needs_recovery"} else ""
            )
            print(f"  {display_id}. [{change['id']}] {change['name']} ({change['created_at']}){recovery_label}")

    if selection is None:
        if not interactive:
            return []
        raw = input(t("Geri alınacak numaraları girin (all = tümü, Enter = iptal): ",
                      "Enter item numbers to undo (all = everything, Enter = cancel): ")).strip().lower()
        if not raw:
            return []
        if raw in ("all", "a", "hepsi", "tümü"):
            chosen = {change["id"] for _, change in indexed}
        else:
            selected_numbers, valid = parse_selection(
                raw, {display_id for display_id, _ in indexed},
                {display_id for display_id, _ in indexed},
            )
            if not valid:
                if interactive:
                    print(f"{RED}{UI['invalid']}{RESET}")
                return [{"level": "error", "message": UI["invalid"]}]
            chosen = {
                change["id"]
                for display_id, change in indexed
                if display_id in selected_numbers
            }
    else:
        chosen = set(selection)

    results = []
    for display_id, change in indexed:
        if change["id"] not in chosen:
            continue
        unresolved = []
        restored = []
        for entry in reversed(change["values"]):
            try:
                if restore_registry_entry(entry):
                    results.append({"level": "success", "message": f"[{display_id}] {t('Geri alındı:', 'Restored:')} {entry['name']}"})
                    restored.append(entry)
                else:
                    unresolved.append(entry["name"])
            except Exception as exc:
                unresolved.append(f"{entry['name']} ({exc})")
        for entry in restored:
            change["values"].remove(entry)
        if unresolved:
            change["status"] = "needs_recovery"
            results.append({"level": "warning", "message": f"[{display_id}] {t('Atlandı; mevcut değer değişmiş veya doğrulanamıyor:', 'Skipped; current value changed or cannot be verified:')} {', '.join(unresolved)}"})
        else:
            ACTIVE_CHANGE["changes"].remove(change)

    ACTIVE_CHANGE["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    _save_history()
    if interactive:
        for result in results:
            color = GREEN if result["level"] == "success" else YELLOW if result["level"] in ("info", "warning") else RED
            print(f"{color}{result['message']}{RESET}")
    return results


def recover_interrupted_changes(interactive=False):
    entries = get_undo_entries()
    interrupted = {
        entry["id"]
        for entry in entries
        if entry["status"] in {"in_progress", "needs_recovery"}
    }
    if not interrupted:
        return [{"level": "info", "message": t("Yarım kalmış işlem bulunamadı.", "No interrupted operation found.")}]
    return rollback_history(interrupted, interactive=interactive)


def classify_gpu_device(device):
    name = str(device.get("Name") or "").casefold()
    adapter = str(device.get("AdapterCompatibility") or "").casefold()
    pnp_id = str(device.get("PNPDeviceID") or "").casefold()
    if "nvidia" in name or "nvidia" in adapter or "ven_10de" in pnp_id:
        return "discrete"
    if "intel" in name or "intel" in adapter or "ven_8086" in pnp_id:
        if "arc" in name and re.search(r"\b[ab]\d{3}\b", name):
            return "discrete"
        if any(token in name for token in ("uhd", "iris", "xe graphics")):
            return "integrated"
        if "arc" in name:
            if re.search(r"\b[ab]\s*\d{3,4}\b", name):
                return "discrete"
            return "unknown"
        return "unknown"
    if any(token in name or token in adapter for token in ("amd", "advanced micro devices")) or "ven_1002" in pnp_id:
        if re.search(r"\brx\s*\d{3,4}\b", name):
            return "discrete"
        if (
            "radeon(tm) graphics" in name
            or "vega" in name
            or re.search(r"\b\d{3,4}m\b", name)
        ):
            return "integrated"
        return "unknown"
    return "unknown"


def parse_gpu_devices(output):
    data = json.loads(output)
    if data is None:
        return []
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or any(not isinstance(item, dict) for item in data):
        raise ValueError("GPU query returned an unexpected data shape.")
    return data


def describe_gpu_devices(devices):
    if not devices:
        return t("GPU bağdaştırıcısı bildirilmedi", "No GPU adapters were reported")
    classified = [(item, classify_gpu_device(item)) for item in devices]
    has_integrated = any(kind == "integrated" for _, kind in classified)
    has_discrete = any(kind == "discrete" for _, kind in classified)
    if has_integrated and has_discrete:
        headline = t("Hibrit GPU'lar algılandı", "Hybrid graphics detected")
    elif has_discrete:
        headline = t("Harici GPU algılandı; iGPU raporlanmadı", "Discrete GPU detected; no iGPU reported")
    elif has_integrated:
        headline = t("Entegre GPU algılandı", "Integrated GPU detected")
    else:
        headline = t("GPU rolü belirlenemedi", "GPU role could not be determined")
    details = [
        f"{item.get('Name') or t('Ad bilinmiyor', 'Unknown name')} "
        f"({t('entegre', 'integrated') if kind == 'integrated' else t('harici', 'discrete') if kind == 'discrete' else t('rol bilinmiyor', 'role unknown')})"
        for item, kind in classified
    ]
    return f"{headline}: {', '.join(details)}"


class _POINTL(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class _DEVMODEW(ctypes.Structure):
    _fields_ = [
        ("dmDeviceName", wintypes.WCHAR * 32),
        ("dmSpecVersion", wintypes.WORD),
        ("dmDriverVersion", wintypes.WORD),
        ("dmSize", wintypes.WORD),
        ("dmDriverExtra", wintypes.WORD),
        ("dmFields", wintypes.DWORD),
        ("dmPosition", _POINTL),
        ("dmDisplayOrientation", wintypes.DWORD),
        ("dmDisplayFixedOutput", wintypes.DWORD),
        ("dmColor", wintypes.SHORT),
        ("dmDuplex", wintypes.SHORT),
        ("dmYResolution", wintypes.SHORT),
        ("dmTTOption", wintypes.SHORT),
        ("dmCollate", wintypes.SHORT),
        ("dmFormName", wintypes.WCHAR * 32),
        ("dmLogPixels", wintypes.WORD),
        ("dmBitsPerPel", wintypes.DWORD),
        ("dmPelsWidth", wintypes.DWORD),
        ("dmPelsHeight", wintypes.DWORD),
        ("dmDisplayFlags", wintypes.DWORD),
        ("dmDisplayFrequency", wintypes.DWORD),
        ("dmICMMethod", wintypes.DWORD),
        ("dmICMIntent", wintypes.DWORD),
        ("dmMediaType", wintypes.DWORD),
        ("dmDitherType", wintypes.DWORD),
        ("dmReserved1", wintypes.DWORD),
        ("dmReserved2", wintypes.DWORD),
        ("dmPanningWidth", wintypes.DWORD),
        ("dmPanningHeight", wintypes.DWORD),
    ]


class _DISPLAY_DEVICEW(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("DeviceName", wintypes.WCHAR * 32),
        ("DeviceString", wintypes.WCHAR * 128),
        ("StateFlags", wintypes.DWORD),
        ("DeviceID", wintypes.WCHAR * 128),
        ("DeviceKey", wintypes.WCHAR * 128),
    ]


def query_display_refresh_rates():
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        enum_devices = user32.EnumDisplayDevicesW
        enum_devices.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(_DISPLAY_DEVICEW), wintypes.DWORD]
        enum_devices.restype = wintypes.BOOL
        enum_settings = user32.EnumDisplaySettingsW
        enum_settings.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(_DEVMODEW)]
        enum_settings.restype = wintypes.BOOL

        displays = []
        index = 0
        while True:
            device = _DISPLAY_DEVICEW()
            device.cb = ctypes.sizeof(device)
            if not enum_devices(None, index, ctypes.byref(device), 0):
                break
            index += 1
            if not device.StateFlags & 0x1:
                continue
            mode = _DEVMODEW()
            mode.dmSize = ctypes.sizeof(mode)
            if enum_settings(device.DeviceName, 0xFFFFFFFF, ctypes.byref(mode)):
                frequency = int(mode.dmDisplayFrequency)
                if 20 <= frequency <= 1000:
                    displays.append({"name": device.DeviceName, "refresh_hz": frequency})
        if not displays:
            return CommandResult(error="No active display modes could be read.")
        return CommandResult(0, json.dumps(displays))
    except (AttributeError, OSError, TypeError, ValueError, ctypes.ArgumentError) as exc:
        return CommandResult(error=str(exc))


def parse_dynamic_tick_output(output):
    match = re.search(r"(?im)^\s*disabledynamictick\s+([^\s,;]+)", output)
    if not match:
        return None
    value = match.group(1).strip().lower().rstrip(".")
    if value in {"yes", "y", "true", "1", "evet", "ja", "oui", "sí", "si"}:
        return True
    if value in {"no", "n", "false", "0", "hayır", "hayir", "nein", "non"}:
        return False
    return None


def describe_dynamic_tick(result):
    if not result.succeeded:
        return t("Bilinmiyor (komut başarısız)", "Unknown (command failed)") + f": {result.failure_message}"
    disabled = parse_dynamic_tick_output(result.stdout)
    if disabled is None:
        return t("Durum bilinmiyor; ayar çıktıda bulunamadı", "Status unknown; setting not found in output")
    return t("Devre dışı (BCD yapılandırması)", "Disabled (BCD configuration)") if disabled else t(
        "Etkin (BCD yapılandırması)", "Enabled (BCD configuration)"
    )


def describe_ntfs_last_access(result):
    if result.state != "value":
        return registry_unknown_text(result)
    mode = result.value & 0x3
    labels = {
        0: t("Kullanıcı yönetimli; güncellemeler açık", "User-managed; updates enabled"),
        1: t("Kullanıcı yönetimli; güncellemeler kapalı", "User-managed; updates disabled"),
        2: t("Sistem yönetimli; güncellemeler açık", "System-managed; updates enabled"),
        3: t("Sistem yönetimli; güncellemeler kapalı", "System-managed; updates disabled"),
    }
    return labels[mode]


def describe_ntfs_8dot3(result):
    if result.state != "value":
        return registry_unknown_text(result)
    labels = {
        0: t("Tüm birimlerde etkin", "Enabled on all volumes"),
        1: t("Tüm birimlerde devre dışı", "Disabled on all volumes"),
        2: t("Birim başına yapılandırma; birim durumu ayrıca belirlenmedi", "Per-volume configuration; volume state not queried"),
        3: t("Sistem birimi dışında devre dışı", "Disabled except on the system volume"),
    }
    return labels.get(result.value, t(f"Bilinmeyen mod: {result.value}", f"Unknown mode: {result.value}"))


def describe_ntfs_memory_usage(result):
    if result.state != "value":
        return registry_unknown_text(result)
    if result.value == 1:
        return t("Varsayılan (1)", "Default (1)")
    if result.value == 2:
        return t("Artırılmış (2)", "Increased (2)")
    return t(f"Bilinmeyen değer: {result.value}", f"Unknown value: {result.value}")


def parse_network_adapters(output):
    data = json.loads(output)
    if data is None:
        return []
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or any(not isinstance(item, dict) for item in data):
        raise ValueError("Network adapter query returned an unexpected data shape.")
    return data


def describe_nagle_settings(adapters):
    if not adapters:
        return t("Etkin ağ bağdaştırıcısı bulunamadı", "No active network adapters found")
    failures = []
    details = []
    fully_disabled = True
    for adapter in adapters:
        name = str(adapter.get("Name") or adapter.get("InterfaceGuid") or t("Bilinmeyen", "Unknown"))
        ack = adapter["TcpAckFrequency"]
        no_delay = adapter["TCPNoDelay"]
        if ack.state == "error" or no_delay.state == "error":
            failures.append(name)
            fully_disabled = False
            continue
        if ack.state != "value" or no_delay.state != "value":
            details.append(f"{name}: {t('değer eksik', 'value missing')}")
            fully_disabled = False
            continue
        details.append(f"{name}: TcpAckFrequency={ack.value}, TCPNoDelay={no_delay.value}")
        if ack.value != 1 or no_delay.value != 1:
            fully_disabled = False
    if failures:
        return t(
            "Kayıt değerleri okunamadı: " + ", ".join(failures),
            "Could not read registry values: " + ", ".join(failures),
        )
    if fully_disabled:
        return t(
            "Her etkin bağdaştırıcıda TcpAckFrequency=1 ve TCPNoDelay=1",
            "TcpAckFrequency=1 and TCPNoDelay=1 on every active adapter",
        )
    return t(
        "Değerler (Nagle kapalı olduğu doğrulanmadı): " + "; ".join(details),
        "Values (Nagle disablement not confirmed): " + "; ".join(details),
    )


def query_active_network_adapters():
    command = (
        "$adapters = @(Get-NetAdapter -ErrorAction Stop | "
        "Where-Object { $_.Status -eq 'Up' } | "
        "ForEach-Object { [PSCustomObject]@{Name=$_.Name; InterfaceGuid=$_.InterfaceGuid.ToString()} }); "
        "ConvertTo-Json -InputObject $adapters -Compress"
    )
    result = run_ps(command)
    if not result.succeeded:
        return result, []
    try:
        return result, parse_network_adapters(result.stdout)
    except (TypeError, ValueError) as exc:
        return CommandResult(error=f"Invalid network adapter output: {exc}"), []


def query_gpu_devices():
    command = (
        "$devices = @(Get-CimInstance Win32_VideoController -ErrorAction Stop | "
        "Select-Object Name,AdapterCompatibility,PNPDeviceID); "
        "ConvertTo-Json -InputObject $devices -Compress"
    )
    result = run_ps(command)
    if not result.succeeded:
        return result
    try:
        devices = parse_gpu_devices(result.stdout)
    except (TypeError, ValueError) as exc:
        return CommandResult(error=f"Invalid GPU query output: {exc}")
    return CommandResult(0, json.dumps(devices))


def query_widgets_presence():
    return run_ps(
        "$package = Get-AppxPackage -Name '*WebExperience*' -ErrorAction Stop; "
        "if ($null -eq $package) { 'absent' } else { 'present' }"
    )


def detect_hardware_info():
    command = (
        "$cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name);"
        "$gpu=(Get-CimInstance Win32_VideoController | ForEach-Object Name) -join ', ';"
        "$ram=[math]::Round((Get-CimInstance Win32_PhysicalMemory | "
        "Measure-Object -Property Capacity -Sum).Sum / 1GB, 1);"
        "$os=Get-CimInstance Win32_OperatingSystem;"
        "[PSCustomObject]@{CPU=$cpu;GPU=$gpu;RAM_GB=$ram;Windows=$os.Caption;Build=$os.BuildNumber} "
        "| ConvertTo-Json -Compress"
    )
    result = run_ps(command)
    if not result.succeeded:
        return {"error": result.failure_message}
    try:
        info = json.loads(result.stdout)
    except (TypeError, ValueError) as exc:
        return {"error": f"Invalid hardware query output: {exc}"}
    if not isinstance(info, dict):
        return {"error": "Hardware query returned an unexpected data shape."}
    if not any(info.get(key) for key in ("CPU", "GPU", "RAM_GB", "Windows", "Build")):
        return {"error": "Hardware query returned no system details."}
    return info


def detect_hardware_summary():
    info = detect_hardware_info()
    if info.get("error"):
        return [f"{t('Sistem bilgisi alınamadı', 'System information unavailable')}: {info['error']}"]
    if not info:
        return []
    return [
        f"CPU: {info.get('CPU') or 'N/A'}",
        f"GPU: {info.get('GPU') or 'N/A'}",
        f"RAM: {info.get('RAM_GB') or 'N/A'} GB",
        f"Windows: {info.get('Windows') or 'N/A'} (build {info.get('Build') or 'N/A'})",
    ]


def detect_cs2_path():
    steam_roots = set()
    steam_keys = (
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam"),
    )
    for root, key in steam_keys:
        steam_path = get_sz(root, key, "SteamPath")
        if steam_path.state == "value" and steam_path.value:
            steam_roots.add(os.path.expandvars(steam_path.value))
        steam_exe = get_sz(root, key, "SteamExe")
        if steam_exe.state == "value" and steam_exe.value:
            steam_roots.add(os.path.dirname(os.path.expandvars(steam_exe.value)))

    roots = set(steam_roots)
    for steam_root in steam_roots:
        library_file = os.path.join(steam_root, "steamapps", "libraryfolders.vdf")
        try:
            with open(library_file, "r", encoding="utf-8") as file:
                data = file.read()
        except OSError:
            continue
        roots.update(re.findall(r'"path"\s*"([^"]+)"', data, re.IGNORECASE))

    candidates = []
    for root in roots:
        root = os.path.expandvars(root.replace("\\\\", "\\"))
        for game_folder in ("Counter-Strike Global Offensive", "Counter-Strike 2"):
            candidates.append(os.path.join(root, "steamapps", "common", game_folder,
                                           "game", "bin", "win64", "cs2.exe"))
    return next((os.path.normpath(path) for path in candidates if os.path.isfile(path)), None)


def read_chrome_hardware_acceleration(local_app_data=None):
    local_app_data = local_app_data if local_app_data is not None else os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return RegistryRead("error", error="LOCALAPPDATA is not defined")
    path = os.path.join(local_app_data, "Google", "Chrome", "User Data", "Local State")
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return RegistryRead("missing")
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return RegistryRead("error", error=str(exc))

    if not isinstance(data, dict):
        return RegistryRead("error", error="Chrome Local State has an unexpected data shape")
    acceleration = data.get("hardware_acceleration_mode")
    if not isinstance(acceleration, dict) or "enabled" not in acceleration:
        return RegistryRead("missing")
    enabled = acceleration["enabled"]
    if type(enabled) is not bool:
        return RegistryRead("error", error="Chrome hardware acceleration value is not a boolean")
    return RegistryRead("value", enabled)


def describe_chrome_hardware_acceleration(result):
    if result.state != "value":
        return t("Bilinmiyor", "Unknown") + (
            t(" (Chrome ayarı bulunamadı)", " (Chrome setting not found)")
            if result.state == "missing" else
            t(f" (Chrome ayarı okunamadı: {result.error})", f" (Chrome setting could not be read: {result.error})")
        )
    return t("Açık", "Enabled") if result.value else t("Kapalı", "Disabled")


def collect_checks():
    items = []
    active_power_scheme = get_active_power_scheme()
    ac_pwr = get_all_power_ac(active_power_scheme)
    service_result, services = query_service_statuses()

    def add(cat, name, status, state, fix=None, key=None, description=None):
        items.append({
            "cat": cat,
            "name": name,
            "status": str(status),
            "state": state,
            "fix": fix,
            "description": description,
            "key": key or f"setting-{len(items) + 1}",
        })

    # === 1. DISPLAY & GPU ===
    c1 = UI["cat_gpu"]
    gpu_result = query_gpu_devices()
    gpu_devices = []
    if gpu_result.succeeded:
        try:
            gpu_devices = parse_gpu_devices(gpu_result.stdout)
            gpu_summary = describe_gpu_devices(gpu_devices)
        except (TypeError, ValueError) as exc:
            gpu_summary = t(f"GPU bilgisi çözümlenemedi: {exc}", f"Could not parse GPU information: {exc}")
    else:
        gpu_summary = t("GPU bilgisi alınamadı", "GPU information unavailable") + f": {gpu_result.failure_message}"
    has_dgpu = any(classify_gpu_device(device) == "discrete" for device in gpu_devices)
    add(c1, t("GPU Yapılandırması", "GPU Configuration"), gpu_summary, "info")

    refresh_result = query_display_refresh_rates()
    if refresh_result.succeeded:
        try:
            displays = json.loads(refresh_result.stdout)
            if not isinstance(displays, list) or not displays or any(
                not isinstance(display, dict)
                or not isinstance(display.get("name"), str)
                or not isinstance(display.get("refresh_hz"), int)
                for display in displays
            ):
                raise ValueError("Unexpected display mode data.")
            refresh_status = "; ".join(
                f"{display['name']}: {display['refresh_hz']} Hz" for display in displays
            )
        except (TypeError, ValueError) as exc:
            refresh_status = t(f"Ekran bilgisi çözümlenemedi: {exc}", f"Could not parse display information: {exc}")
    else:
        refresh_status = t("Yenileme hızı okunamadı", "Refresh rates unavailable") + f": {refresh_result.failure_message}"
    add(c1, t("Etkin Ekran Yenileme Hızları", "Active Display Refresh Rates"), refresh_status, "info")

    hags = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "HwSchMode")
    add(c1, t("Donanım Hızlandırmalı GPU Zamanlaması (HAGS)", "Hardware-Accelerated GPU Scheduling (HAGS)"),
        describe_registry_value(hags, lambda value: (
            t("Açık", "Enabled") if value == 2 else
            t("Kapalı", "Disabled") if value == 1 else
            t(f"Değer: {value}", f"Value: {value}")
        )),
        "info", None)

    gpu_preferences = get_sz(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\DirectX\UserGpuPreferences",
        "DirectXUserGlobalGPUPreferences",
    )
    gpu_preferences_text = gpu_preferences.value if gpu_preferences.state == "value" else ""
    parsed_gpu_preferences = parse_gpu_preferences(gpu_preferences_text)
    windowed_enabled = parsed_gpu_preferences.get("swapeffectupgrade") == "1"
    vrr_enabled = parsed_gpu_preferences.get("vrroptimizeenable") == "1"
    if gpu_preferences.state == "error":
        gpu_preferences_status = registry_unknown_text(gpu_preferences)
        gpu_preferences_state = "info"
        gpu_preferences_fix = None
    elif windowed_enabled and vrr_enabled:
        gpu_preferences_status = t(
            "İki tercih de kayıtlı; performans etkisi garanti edilmez",
            "Both preferences configured; performance impact is not guaranteed",
        )
        gpu_preferences_state = "ok"
        gpu_preferences_fix = None
    else:
        missing_preferences = []
        if not windowed_enabled:
            missing_preferences.append("SwapEffectUpgrade")
        if not vrr_enabled:
            missing_preferences.append("VRROptimizeEnable")
        gpu_preferences_status = t(
            "Açıkça yapılandırılmamış: " + ", ".join(missing_preferences),
            "Not explicitly configured: " + ", ".join(missing_preferences),
        )
        gpu_preferences_state = "warn"
        gpu_preferences_fix = lambda: apply_gpu_preference_updates(
            "DirectXUserGlobalGPUPreferences",
            {
                "SwapEffectUpgrade": "1",
                "VRROptimizeEnable": "1",
            },
        )
    add(
        c1,
        t("Pencere İçi Oyun / VRR Tercihleri", "Windowed Game / VRR Preferences"),
        gpu_preferences_status,
        gpu_preferences_state,
        gpu_preferences_fix,
        key="windowed-vrr-preferences",
        description=t(
            "İsteğe bağlı Windows grafik tercihleri. Etkileri GPU, ekran, sürücü ve oyuna bağlıdır; FPS veya gecikme artışı garanti edilmez. İşaretler birleştirilirken diğer kayıtlar korunur.",
            "Optional Windows graphics preferences. Effects depend on GPU, display, driver, and game; no FPS or latency improvement is guaranteed. Other entries are preserved when these flags are merged.",
        ),
    )

    mpo = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\Dwm", "OverlayTestMode")
    add(c1, t("Multi-Plane Overlay (MPO - Tarayıcı Takılma Önleyici)", "Multi-Plane Overlay (MPO Stutter Fix)"),
        describe_registry_value(mpo, lambda value: (
            t("Devre Dışı", "Disabled") if value == 5 else
            t(f"Değer: {value}", f"Value: {value}")
        )),
        "info", None)

    cs2_path = detect_cs2_path()
    targets = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    if cs2_path and has_dgpu:
        cs2_gpu_preference = get_sz(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", cs2_path
        )
        cs2_assigned = (
            cs2_gpu_preference.state == "value"
            and parse_gpu_preferences(cs2_gpu_preference.value).get("gpupreference") == "2"
        )
        if cs2_gpu_preference.state == "error":
            cs2_status = registry_unknown_text(cs2_gpu_preference)
            cs2_state = "info"
            cs2_fix = None
        else:
            cs2_status = t("Atanmış", "Assigned") if cs2_assigned else t("Atanmamış", "Not assigned")
            cs2_state = "ok" if cs2_assigned else "warn"
            cs2_fix = lambda: apply_gpu_preference_updates(
                cs2_path, {"GpuPreference": "2"}
            )
        add(c1, t("CS2 Yüksek Performans GPU Tercihi", "CS2 High-Performance GPU Preference"),
            cs2_status, cs2_state, cs2_fix,
            key="cs2-high-performance-gpu")
    else:
        add(c1, t("CS2 Yüksek Performans GPU Tercihi", "CS2 High-Performance GPU Preference"),
            t("CS2 veya harici GPU bulunamadı", "CS2 or a discrete GPU was not found"), "info",
            key="cs2-high-performance-gpu")

    browser_targets = [path for path in targets if os.path.exists(path)]
    browser_preferences = [
        get_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", path)
        for path in browser_targets
    ]
    browsers_assigned = bool(browser_preferences) and all(
        result.state == "value"
        and parse_gpu_preferences(result.value).get("gpupreference") == "2"
        for result in browser_preferences
    )
    browsers_unknown = any(result.state == "error" for result in browser_preferences)

    add(c1, t("Tarayıcı Yüksek Performans GPU Tercihi", "Browser High-Performance GPU Preference"),
        t("Tarayıcı bulunamadı", "Browsers not found") if not browser_targets else
        registry_unknown_text(next(result for result in browser_preferences if result.state == "error"))
        if browsers_unknown else
        (t("Atanmış", "Assigned") if browsers_assigned else t("Atanmamış", "Not assigned")),
        "info", None)

    chrome_hw = read_chrome_hardware_acceleration()
    add(c1, t("Chrome Donanım Hızlandırma", "Chrome Hardware Acceleration"),
        describe_chrome_hardware_acceleration(chrome_hw), "info")

    local_app_data = os.environ.get("LOCALAPPDATA")
    cache_dirs = [
        os.environ.get("TEMP"),
        os.path.join(local_app_data, "NVIDIA", "DXCache") if local_app_data else None,
    ]

    add(c1, t("TEMP ve DirectX/NVIDIA Shader Önbelleği", "TEMP & DirectX/NVIDIA Shader Cache"),
        describe_cache_directory_sizes(cache_dirs), "info", None,
        description=t(
            "Yalnızca klasör boyutlarını ölçer; hiçbir dosya temizlemez veya silmez.",
            "Measures directory sizes only; it does not clean or delete any files.",
        ))

    # === 2. POWER & CPU ===
    c2 = UI["cat_cpu"]
    add(c2, t("Windows Güç Planı", "Windows Power Plan"),
        power_scheme_label(active_power_scheme),
        "info", None)

    cpu_min = ac_pwr["893dee8e-2bef-41e0-89c6-b55d0929964c"]
    add(c2, t("İşlemci Minimum Durumu (Prizde)", "Minimum Processor State (Plugged In)"),
        describe_power_value(cpu_min, lambda value: f"{value}%"),
        "info", None)

    cpu_max = ac_pwr["bc5038f7-23e0-4960-96da-33abaf5935ec"]
    add(c2, t("İşlemci Maksimum Durumu (Prizde)", "Maximum Processor State (Plugged In)"),
        describe_power_value(cpu_max, lambda value: f"{value}%"),
        "info", None)

    core_park = ac_pwr["0cc5b647-c1df-4637-891a-dec35c318583"]
    add(c2, t("CPU Çekirdek Park Etme (Core Parking)", "CPU Core Parking (Plugged In)"),
        describe_power_value(core_park, lambda value: f"{value}%"),
        "info", None)

    boost_mode = ac_pwr["be337238-0d82-4146-a960-4f3749d470c7"]
    add(c2, t("İşlemci Performans Artırma (Turbo Boost)", "Processor Performance Boost Mode"),
        describe_power_value(boost_mode, lambda value: f"Mode index: {value}"),
        "info", None)

    cool_pol = ac_pwr["94d3a615-a899-4ac5-ae2b-e4d8f634367f"]
    add(c2, t("Sistem Soğutma İlkesi (Prizde)", "System Cooling Policy (Plugged In)"),
        describe_power_value(cool_pol, lambda value: (
            t("Etkin", "Active") if value == 1 else
            t("Pasif", "Passive") if value == 0 else
            t(f"Değer: {value}", f"Value: {value}")
        )),
        "info", None)

    usb_susp = ac_pwr["48e6b7a6-50f5-4782-a5d4-53bb8f07e226"]
    add(c2, t("USB Seçmeli Askıya Alma (Prizde)", "USB Selective Suspend (Plugged In)"),
        describe_power_value(usb_susp, lambda value: (
            t("Etkin", "Enabled") if value == 1 else
            t("Devre dışı", "Disabled") if value == 0 else
            t(f"Değer: {value}", f"Value: {value}")
        )),
        "info", None)

    w32_prio = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\PriorityControl", "Win32PrioritySeparation")
    add(c2, t("Ön Plan Uygulama Önceliği (Win32PrioritySeparation)", "Foreground Priority Separation"),
        describe_registry_value(w32_prio, lambda value: f"{value} (0x{value:X})"), "info", None)

    pwr_throt = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling", "PowerThrottlingOff")
    add(c2, t("Windows Güç Kısma (Power Throttling)", "Windows Power Throttling"),
        describe_binary_registry_value(pwr_throt, enabled_value=0),
        "info", None)

    sys_resp = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "SystemResponsiveness")
    add(c2, t("Multimedya Sistem Tepkiselliği", "Multimedia System Responsiveness"),
        describe_registry_value(sys_resp, lambda value: f"{value}%"), "info", None)

    # === 3. GAMING & MULTIMEDIA ===
    c3 = UI["cat_game"]
    dvr = get_dword(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_Enabled")
    dvr_known = dvr.state == "value" and dvr.value in (0, 1)
    dvr_enabled = dvr_known and dvr.value == 1
    add(c3, t("Arka Plan GameDVR Kaydı", "Background GameDVR Recording"),
        describe_binary_registry_value(dvr), "warn" if dvr_enabled else ("ok" if dvr_known else "info"),
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_Enabled", 0)
        if dvr_enabled else None,
        key="disable-gamedvr")

    app_cap = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled")
    app_cap_known = app_cap.state == "value" and app_cap.value in (0, 1)
    app_cap_enabled = app_cap_known and app_cap.value == 1
    add(c3, t("Xbox Game Bar Yakalama Katmanı", "Xbox Game Bar Capture Overlay"),
        describe_binary_registry_value(app_cap), "warn" if app_cap_enabled else ("ok" if app_cap_known else "info"),
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", 0)
        if app_cap_enabled else None,
        key="disable-xbox-capture")

    fse = get_dword(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_FSEBehaviorMode")
    add(c3, t("Tam Ekran İyileştirmeleri Politikası", "Fullscreen Optimizations Policy"),
        describe_registry_value(fse, lambda value: (
            t("Optimize edilmiş", "Optimized") if value == 2 else
            t("Varsayılan", "Default") if value == 0 else
            t(f"Değer: {value}", f"Value: {value}")
        )), "info", None)

    games_key = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"
    gpu_prio = get_dword(winreg.HKEY_LOCAL_MACHINE, games_key, "GPU Priority")
    add(c3, t("MMCSS Oyun GPU Önceliği", "MMCSS Games GPU Priority"),
        str(gpu_prio), "info", None)

    cpu_prio = get_dword(winreg.HKEY_LOCAL_MACHINE, games_key, "Priority")
    add(c3, t("MMCSS Oyun CPU Önceliği", "MMCSS Games CPU Priority"),
        str(cpu_prio), "info", None)

    sched_cat = get_sz(winreg.HKEY_LOCAL_MACHINE, games_key, "Scheduling Category")
    add(c3, t("MMCSS Zamanlama Kategorisi", "MMCSS Scheduling Category"),
        str(sched_cat), "info", None)

    sfio_prio = get_sz(winreg.HKEY_LOCAL_MACHINE, games_key, "SFIO Priority")
    add(c3, t("MMCSS Disk/Giriş Önceliği (SFIO)", "MMCSS I/O Priority (SFIO)"),
        str(sfio_prio), "info", None)

    # === 4. INPUT & TIMER LATENCY ===
    c4 = UI["cat_input"]
    m_spd = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Mouse", "MouseSpeed")

    add(c4, t("Fare İvmesi (İşaretçi Hassasiyetini Artır)", "Mouse Acceleration (Enhance Pointer Precision)"),
        describe_registry_value(m_spd, lambda value: (
            t("Kapalı (1:1 Raw)", "Disabled (1:1 Raw)") if value == "0" else
            t("Açık", "Enabled") if value == "1" else
            t(f"Değer: {value}", f"Value: {value}")
        )),
        "info", None)

    m_q = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\mouclass\Parameters", "MouseDataQueueSize")
    add(c4, t("Fare Veri Kuyruğu Boyutu", "Mouse Data Queue Size"),
        str(m_q), "info", None)

    k_q = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\kbdclass\Parameters", "KeyboardDataQueueSize")
    add(c4, t("Klavye Veri Kuyruğu Boyutu", "Keyboard Data Queue Size"),
        str(k_q), "info", None)

    sk_flags = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\StickyKeys", "Flags")
    add(c4, t("Yapışkan Tuşlar Kısayolu (5x Shift)", "Sticky Keys Shortcut (5x Shift)"),
        describe_registry_value(sk_flags, lambda value: (
            t("Kapalı", "Disabled") if value == "506" else
            t("Aktif", "Active") if value == "510" else
            t(f"Değer: {value}", f"Value: {value}")
        )), "info", None)

    fk_flags = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\Keyboard Response", "Flags")
    add(c4, t("Filtre Tuşlar Kısayolu (Sağ Shift)", "Filter Keys Shortcut (Right Shift)"),
        describe_registry_value(fk_flags, lambda value: (
            t("Kapalı", "Disabled") if value == "122" else
            t("Aktif", "Active") if value == "126" else
            t(f"Değer: {value}", f"Value: {value}")
        )), "info", None)

    tk_flags = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\ToggleKeys", "Flags")
    add(c4, t("Geçiş Tuşları Kısayolu (NumLock)", "Toggle Keys Shortcut (NumLock)"),
        describe_registry_value(tk_flags, lambda value: (
            t("Kapalı", "Disabled") if value == "58" else
            t("Aktif", "Active") if value == "62" else
            t(f"Değer: {value}", f"Value: {value}")
        )), "info", None)

    t_res = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\kernel", "GlobalTimerResolutionRequests")
    add(c4, t("Global Zamanlayıcı Çözünürlüğü (0.5ms/1ms)", "Global Timer Resolution Requests"),
        describe_registry_value(t_res, lambda value: (
            t("Açık", "Enabled") if value == 1 else
            t("Varsayılan", "Default") if value == 0 else
            t(f"Değer: {value}", f"Value: {value}")
        )), "info", None)

    bcd_result = run_cmd("bcdedit /enum {current}")
    add(c4, t("Dinamik Zamanlayıcı Kesmesi (Dynamic Tick)", "Dynamic Tick Timer Interrupt"),
        describe_dynamic_tick(bcd_result),
        "info", None)

    # === 5. NETWORK LATENCY ===
    c5 = UI["cat_net"]
    adapters_result, network_adapters = query_active_network_adapters()
    if not adapters_result.succeeded:
        nagle_status = t("Ağ bağdaştırıcıları okunamadı", "Could not read network adapters") + f": {adapters_result.failure_message}"
    else:
        for adapter in network_adapters:
            guid = str(adapter.get("InterfaceGuid") or "").strip("{}")
            try:
                uuid.UUID(guid)
                path = rf"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces\{{{guid}}}"
                adapter["TcpAckFrequency"] = get_dword(winreg.HKEY_LOCAL_MACHINE, path, "TcpAckFrequency")
                adapter["TCPNoDelay"] = get_dword(winreg.HKEY_LOCAL_MACHINE, path, "TCPNoDelay")
            except ValueError:
                adapter["TcpAckFrequency"] = RegistryRead("error", error="Invalid interface GUID")
                adapter["TCPNoDelay"] = RegistryRead("error", error="Invalid interface GUID")
        nagle_status = describe_nagle_settings(network_adapters)
    add(c5, t("Nagle Ayarları (TcpAckFrequency / TCPNoDelay)", "Nagle Settings (TcpAckFrequency / TCPNoDelay)"),
        nagle_status, "info", None)

    net_throt = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "NetworkThrottlingIndex")
    add(c5, t("Windows Ağ Kısma Sınırı (NetworkThrottlingIndex)", "Windows Network Throttling Index"),
        describe_registry_value(net_throt, lambda value: (
            t("Sınırsız", "Unlimited") if value == 0xFFFFFFFF else str(value)
        )),
        "info", None)

    do_mode = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\DeliveryOptimization\Config", "DODownloadMode")
    add(c5, t("Teslim İyileştirme P2P Bant Genişliği", "Delivery Optimization P2P Bandwidth"),
        describe_registry_value(do_mode, lambda value: f"Mode index: {value}"),
        "info", None)

    wifi_ps = ac_pwr["12bbebe6-58d6-4636-95bb-3217ef867c1a"]
    add(c5, t("Wi-Fi Bağdaştırıcısı Güç Tasarrufu (Prizde)", "Wi-Fi Adapter Power Saving (Plugged In)"),
        describe_power_value(wifi_ps, lambda value: f"Mode index: {value}"),
        "info", None)

    dns_neg = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\Dnscache\Parameters", "MaxNegativeCacheTtl")
    add(c5, t("Negatif DNS Önbelleği Süresi", "Negative DNS Cache TTL"),
        describe_registry_value(dns_neg, lambda value: f"{value}s"), "info", None)

    eee_result = run_ps(
        "$properties = @(Get-NetAdapterAdvancedProperty -RegistryKeyword '*EEE' -ErrorAction Stop | "
        "Select-Object Name,RegistryValue,DisplayValue); "
        "ConvertTo-Json -InputObject $properties -Compress"
    )
    if not eee_result.succeeded:
        eee_status = t("EEE ayarları okunamadı", "EEE settings unavailable") + f": {eee_result.failure_message}"
    else:
        try:
            eee_properties = parse_network_adapters(eee_result.stdout)
            eee_status = (
                t("Bağdaştırıcılarda EEE ayarı sunulmuyor", "Adapters do not expose an EEE setting")
                if not eee_properties else
                "; ".join(
                    f"{item.get('Name') or t('Bilinmeyen', 'Unknown')}: "
                    f"RegistryValue={item.get('RegistryValue')!r}, DisplayValue={item.get('DisplayValue')!r}"
                    for item in eee_properties
                )
            )
        except (TypeError, ValueError) as exc:
            eee_status = t(f"EEE çıktısı çözümlenemedi: {exc}", f"Could not parse EEE output: {exc}")
    add(c5, t("Enerji Verimli Ethernet (EEE)", "Energy-Efficient Ethernet (EEE)"),
        eee_status,
        "info", None)

    # === 6. STORAGE & MEMORY ===
    c6 = UI["cat_mem"]
    sysmain = describe_service_status(service_result, services, "SysMain")
    add(c6, t("SysMain (Superfetch) Hizmeti", "SysMain (Superfetch) Service"),
        sysmain,
        "info", None)

    la_value = get_dword(
        winreg.HKEY_LOCAL_MACHINE,
        r"SYSTEM\CurrentControlSet\Control\FileSystem",
        "NtfsDisableLastAccessUpdate",
    )
    add(c6, t("NTFS Son Erişim Zaman Damgası", "NTFS Last Access Timestamp"),
        describe_ntfs_last_access(la_value),
        "info", None)

    d83_mode = get_dword(
        winreg.HKEY_LOCAL_MACHINE,
        r"SYSTEM\CurrentControlSet\Control\FileSystem",
        "NtfsDisable8dot3NameCreation",
    )
    add(c6, t("NTFS 8.3 Kısa Dosya Adı Oluşturma", "NTFS 8.3 Short Filename Creation"),
        describe_ntfs_8dot3(d83_mode),
        "info", None)

    ntfs_memory = get_dword(
        winreg.HKEY_LOCAL_MACHINE,
        r"SYSTEM\CurrentControlSet\Control\FileSystem",
        "NtfsMemoryUsage",
    )
    add(c6, t("NTFS Dosya Sistemi Bellek Havuzu", "NTFS File System Memory Pool"),
        describe_ntfs_memory_usage(ntfs_memory),
        "info", None)

    hib_boot = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Power", "HiberbootEnabled")
    add(c6, t("Hızlı Başlatma (Fast Startup)", "Windows Fast Startup"),
        describe_binary_registry_value(hib_boot),
        "info", None)

    ss_on = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\StorageSense\Parameters\StoragePolicy", "01")
    add(c6, t("Akıllı Depolama (Storage Sense)", "Storage Sense Auto-Cleanup"),
        describe_binary_registry_value(ss_on),
        "info", None)

    hib_reg = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power", "HibernateEnabled")
    if hib_reg.state == "value":
        hib_status = t("Mevcut", "Present") if os.path.exists(r"C:\hiberfil.sys") and hib_reg.value != 0 else t("Kapalı", "Disabled")
    else:
        hib_status = registry_unknown_text(hib_reg)
    add(c6, t("Hazırda Bekletme Dosyası (hiberfil.sys)", "Hibernation File (hiberfil.sys)"),
        hib_status,
        "info", None)

    # === 7. DESKTOP & VISUAL EFFECTS ===
    c7 = UI["cat_ui"]
    transp = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency")
    add(c7, t("Windows Saydamlık Efektleri", "Windows Transparency Effects"),
        describe_binary_registry_value(transp),
        "info", None)

    vfx = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting")
    add(c7, t("Görsel Efektler Performans Modu", "Visual Effects Performance Mode"),
        describe_registry_value(vfx, lambda value: (
            t("En İyi Performans", "Best Performance") if value == 2 else
            t("Varsayılan / Görünüm", "Default / Appearance") if value in (0, 1) else
            t(f"Değer: {value}", f"Value: {value}")
        )),
        "info", None)

    min_anim = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop\WindowMetrics", "MinAnimate")
    add(c7, t("Pencere Küçültme/Büyütme Animasyonu", "Window Minimize/Maximize Animation"),
        describe_registry_value(min_anim, lambda value: (
            t("Kapalı", "Disabled") if value == "0" else
            t("Açık", "Enabled") if value == "1" else
            t(f"Değer: {value}", f"Value: {value}")
        )),
        "info", None)

    widgets_result = query_widgets_presence()
    if not widgets_result.succeeded:
        widgets_status = t("Widgets durumu alınamadı", "Could not read Widgets status") + f": {widgets_result.failure_message}"
    elif widgets_result.stdout.casefold() == "present":
        widgets_status = t("Geçerli kullanıcı için kurulu", "Installed for the current user")
    elif widgets_result.stdout.casefold() == "absent":
        widgets_status = t("Geçerli kullanıcı için kurulu değil", "Not installed for the current user")
    else:
        widgets_status = t("Widgets durumu bilinmiyor", "Widgets status unknown")
    add(c7, t("Görev Çubuğu Araçları (Widgets / WebView2)", "Taskbar Widgets (WebView2)"),
        widgets_status,
        "info", None)

    menu_delay = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "MenuShowDelay")
    add(c7, t("Menü Açılış Gecikmesi (MenuShowDelay)", "Menu Show Delay"),
        describe_registry_value(menu_delay, lambda value: f"{value} ms"), "info", None)

    drag_full = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "DragFullWindows")
    add(c7, t("Pencere Sürüklerken İçerik Gösterimi", "Show Window Contents While Dragging"),
        describe_registry_value(drag_full, lambda value: (
            t("Kapalı", "Disabled") if value == "0" else
            t("Açık", "Enabled") if value == "1" else
            t(f"Değer: {value}", f"Value: {value}")
        )),
        "info", None)

    # === 8. BACKGROUND, TELEMETRY & SECURITY ===
    c8 = UI["cat_bg"]
    bg_apps = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications", "GlobalUserDisabled")
    add(c8, t("Arka Plan UWP/Mağaza Uygulamaları", "Background UWP/Store Apps"),
        describe_binary_registry_value(bg_apps, enabled_value=0),
        "info", None)

    diag = describe_service_status(service_result, services, "DiagTrack")
    add(c8, t("Telemetri Hizmeti (DiagTrack)", "Connected User Experiences & Telemetry (DiagTrack)"),
        diag,
        "info", None)

    wap = describe_service_status(service_result, services, "dmwappushservice")
    add(c8, t("WAP Push Mesaj Yönlendirme Hizmeti", "WAP Push Message Routing Service"),
        wap,
        "info", None)

    wer = describe_service_status(service_result, services, "WerSvc")
    add(c8, t("Windows Hata Raporlama Hizmeti (WerSvc)", "Windows Error Reporting Service (WerSvc)"),
        wer,
        "info", None)

    wsearch = describe_service_status(service_result, services, "WSearch")
    add(c8, t("Windows Arama Dizin Oluşturucu (WSearch)", "Windows Search Indexer (WSearch)"),
        wsearch,
        "info", None)

    tailored = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Privacy", "TailoredExperiencesWithDiagnosticDataEnabled")
    ad_id = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled")

    privacy_status = (
        t("Kapalı", "Disabled")
        if tailored.state == "value" and ad_id.state == "value" and tailored.value == 0 and ad_id.value == 0
        else t("Açık", "Enabled")
        if tailored.state == "value" and ad_id.state == "value" and tailored.value == 1 and ad_id.value == 1
        else t("Ayarlar kısmen veya tamamen bilinmiyor", "One or both values are unknown")
        if tailored.state != "value" or ad_id.state != "value"
        else t("Değerler: {0}, {1}".format(tailored.value, ad_id.value), "Values: {0}, {1}".format(tailored.value, ad_id.value))
    )
    add(c8, t("Reklam Kimliği ve Tanılama Önerileri", "Advertising ID & Tailored Experiences"),
        privacy_status, "info", None)

    vbs = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\DeviceGuard", "EnableVirtualizationBasedSecurity")
    hvci = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity", "Enabled")

    add(c8, t("VBS / Bellek Bütünlüğü (FACEIT/Vanguard kullanıyorsan seçme!)", "VBS / Memory Integrity (Skip if playing FACEIT/Valorant!)"),
        t("Aktif", "Enabled")
        if (vbs.state == "value" and vbs.value == 1) or (hvci.state == "value" and hvci.value == 1)
        else t("Kapalı", "Disabled")
        if vbs.state == "value" and hvci.state == "value" and vbs.value == 0 and hvci.value == 0
        else t("Durum bilinmiyor", "Status unknown"),
        "info", None)

    startup_result = run_ps(
        "$count = @(Get-CimInstance Win32_StartupCommand -ErrorAction Stop).Count; "
        "[Console]::Out.Write($count)"
    )
    if not startup_result.succeeded:
        startup_status = t("Başlangıç uygulaması sayısı okunamadı", "Could not read startup application count") + f": {startup_result.failure_message}"
    elif startup_result.stdout.isdigit():
        startup_status = f"{startup_result.stdout} " + t("uygulama", "apps")
    else:
        startup_status = t("Başlangıç sayısı geçersiz çıktı", "Invalid startup count output") + f": {startup_result.stdout!r}"
    add(c8, t("Başlangıç Uygulamaları Sayısı", "Startup Applications Count"),
        startup_status, "info")

    return items


def parse_selection(raw, all_ids, fixable_ids):
    s = raw.strip().lower()
    if s in ("s", "safe", "y", "yes", "evet", "all", "hepsi"):
        return sorted(fixable_ids), True
    if s in ("n", "no", "hayir", "hayır", "q", "quit", "exit", "hicbiri", "hiçbiri"):
        return [], True

    tokens = [tok for tok in re.split(r"[,\s]+", s) if tok]
    if not tokens:
        return [], False

    chosen = []
    for tok in tokens:
        if "-" in tok:
            parts = tok.split("-")
            if len(parts) != 2 or not all(part.isdigit() for part in parts):
                return [], False
            start, end = (int(part) for part in parts)
            if start > end:
                return [], False
            chosen.extend(range(start, end + 1))
        elif tok.isdigit():
            chosen.append(int(tok))
        else:
            return [], False

    if not chosen or any(n not in all_ids for n in chosen):
        return [], False

    return list(dict.fromkeys(chosen)), True


def main():
    if "--version" in sys.argv:
        print(APP_VERSION)
        return 0
    if "--silent" in sys.argv:
        return 0

    print(f"\n{CYAN}{BOLD}{UI['title']}{RESET}")
    print(f"{DIM}{UI['scanning']}{RESET}")

    hardware = detect_hardware_summary()
    if hardware:
        print(f"\n{CYAN}{BOLD}{t('Algılanan Donanım', 'Detected Hardware')}{RESET}")
        for line in hardware:
            print(f"  {line}")

    items = collect_checks()
    item_map = {idx: it for idx, it in enumerate(items, 1)}
    fixable_ids = {idx for idx, it in item_map.items() if it["state"] == "warn" and it["fix"] is not None}

    current_cat = None
    ok_cnt = warn_cnt = info_cnt = 0

    for idx, item in item_map.items():
        if item["cat"] != current_cat:
            current_cat = item["cat"]
            print(f"\n{CYAN}{BOLD}{current_cat}{RESET}")

        if item["state"] == "ok":
            badge = f"{GREEN}[OK]{RESET}"
            ok_cnt += 1
        elif item["state"] == "warn":
            badge = f"{RED}[ !]{RESET}"
            warn_cnt += 1
        else:
            badge = f"{YELLOW}[ i]{RESET}"
            info_cnt += 1

        print(f"  {idx:2d}. {badge} {BOLD}{item['name']}{RESET} -> {item['status']}")

    print("\n" + "=" * 72)
    print(f"{BOLD}{UI['summary'].format(total=len(items), actionable=len(fixable_ids), warn=warn_cnt, ok=ok_cnt, info=info_cnt)}{RESET}")
    print("=" * 72 + "\n")

    try:
        has_history = bool(_load_history()["changes"])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"{RED}{t('Geri alma geçmişi okunamadı:', 'Could not read undo history:')} {exc}{RESET}")
        has_history = False

    if not fixable_ids and not has_history:
        print(f"{GREEN}{UI['no_fix']}{RESET}")
        return

    print(f"{BOLD}{UI['select_title']}{RESET}")
    print(f"{GREEN}{UI['opt_y']}{RESET}")
    print(f"{RED}{UI['opt_n']}{RESET}")
    print(f"{CYAN}{UI['opt_num']}{RESET}")
    print(f"{YELLOW}{UI['opt_r']}{RESET}\n")

    while True:
        raw = input(f"{BOLD}{UI['prompt']}{RESET}").strip()
        if raw.lower() == "u":
            try:
                results = rollback_history()
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                print(f"{RED}{t('Geri alma geçmişi kullanılamıyor:', 'Undo history is unavailable:')} {exc}{RESET}")
                return 1
            return 1 if any(result["level"] in ("error", "warning") for result in results) else 0
        selected, valid = parse_selection(raw, set(item_map.keys()), fixable_ids)
        if valid:
            break
        print(f"{RED}{UI['invalid']}{RESET}")

    if not selected:
        print(f"\n{YELLOW}{UI['cancelled']}{RESET}\n")
        return

    print(f"{CYAN}{UI['applying'].format(count=len(selected))}{RESET}")
    results = apply_selected(items, set(selected))
    for result in results:
        color = GREEN if result["level"] == "success" else YELLOW if result["level"] in ("info", "warning") else RED
        print(f"{color}{result['message']}{RESET}")

    print(f"\n{GREEN}{BOLD}{UI['done']}{RESET}\n")
    return 1 if any(result["level"] == "error" for result in results) else 0


if __name__ == "__main__":
    sys.exit(main() or 0)
