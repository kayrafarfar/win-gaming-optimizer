import ctypes
import datetime
import json
import locale
import os
import re
import subprocess
import sys
import winreg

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
ACTIVE_CHANGE = None
ACTIVE_ITEM = None
RESTORABLE_REGISTRY_VALUES = {
    r"Software\Microsoft\DirectX\UserGpuPreferences": None,
    r"System\GameConfigStore": {"GameDVR_Enabled"},
    r"Software\Microsoft\Windows\CurrentVersion\GameDVR": {"AppCaptureEnabled"},
}
PROFILE_PRESETS = {
    "default": set(),
    "balanced": {"disable-gamedvr"},
    "gaming": {
        "windowed-optimizations",
        "vrr-optimization",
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
        "title": "=== WINDOWS & OYUN PERFORMANS OPTİMİZASYON ARACI ===",
        "scanning": "Sistem ayarları taranıyor...",
        "summary": "Özet -> Toplam: {total} | Optimum: {ok} | Düzeltilebilir [!]: {warn} | Bilgi [i]: {info}",
        "no_fix": "Güvenle otomatik uygulanabilecek bir ayar bulunamadı.",
        "select_title": "Seçim Yapın:",
        "opt_y": "  s          -> Kullanılabilir, geri alınabilir ayarları uygula",
        "opt_n": "  n          -> Hiçbirini uygulama ve çık",
        "opt_num": "  1-2-3      -> Sadece seçtiğin numaraları uygula (örn: 3-6-17 veya 3, 6, 17-20)",
        "opt_r": "  u          -> Önceki bir değişikliği geri al",
        "prompt": "Seçiminiz (s / n / u / 1-2-3): ",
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
        "title": "=== WINDOWS & GAMING PERFORMANCE OPTIMIZER ===",
        "scanning": "Scanning system settings...",
        "summary": "Summary -> Total: {total} | Optimal: {ok} | Fixable [!]: {warn} | Info [i]: {info}",
        "no_fix": "No broadly safe automatic changes are available.",
        "select_title": "Choose Action:",
        "opt_y": "  s          -> Apply available, reversible settings",
        "opt_n": "  n          -> Apply none and exit",
        "opt_num": "  1-2-3      -> Apply ONLY selected numbers (e.g. 3-6-17 or 3, 6, 17-20)",
        "opt_r": "  u          -> Undo a previous change",
        "prompt": "Your choice (s / n / u / 1-2-3): ",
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
        )
        if check and p.returncode != 0:
            raise RuntimeError(p.stderr.strip() or f"Command failed with exit code {p.returncode}: {cmd}")
        return p.stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        if check:
            raise RuntimeError(f"Could not run command: {cmd}") from exc
        return ""


def run_ps(cmd, check=False):
    try:
        full_cmd = f"[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; {cmd}"
        p = subprocess.run(
            ["powershell", "-NoProfile", "-Command", full_cmd],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        if check and p.returncode != 0:
            raise RuntimeError(p.stderr.strip() or f"PowerShell command failed with exit code {p.returncode}")
        return p.stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        if check:
            raise RuntimeError(f"Could not run PowerShell command: {cmd}") from exc
        return ""


def get_dword(root, path, name, default=None):
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as k:
            val, _ = winreg.QueryValueEx(k, name)
            return int(val)
    except Exception:
        return default


def set_dword(root, path, name, value):
    tracked = record_registry_before(root, path, name)
    with winreg.CreateKey(root, path) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(value))
    record_registry_after(tracked, root, path, name)


def get_sz(root, path, name, default=None):
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as k:
            val, _ = winreg.QueryValueEx(k, name)
            return str(val)
    except Exception:
        return default


def set_sz(root, path, name, value):
    tracked = record_registry_before(root, path, name)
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
        if (not isinstance(change, dict) or not isinstance(change.get("id"), int)
                or not isinstance(change.get("name"), str) or not isinstance(change.get("created_at"), str)
                or not isinstance(change.get("values"), list)):
            raise ValueError("Invalid change entry in undo history.")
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


def record_registry_before(root, path, name):
    if ACTIVE_CHANGE is None or ACTIVE_ITEM is None:
        return None
    root_name = _registry_root_name(root)
    if not _is_restorable_registry_target(root_name, path, name):
        raise ValueError(f"Registry value is not enabled for reversible changes: {path}\\{name}")
    for entry in ACTIVE_ITEM["values"]:
        if entry["root"] == root_name and entry["path"] == path and entry["name"] == name:
            return entry
    entry = {
        "root": root_name,
        "path": path,
        "name": name,
        "before": _read_registry_state(root_name, path, name),
        "after": None,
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


def get_all_power_ac():
    out = run_cmd("powercfg /q SCHEME_CURRENT")
    ac_map = {}
    cur_guid = None
    for line in out.splitlines():
        m_guid = re.search(r"Power Setting GUID:\s*([0-9a-fA-F-]+)", line)
        if m_guid:
            cur_guid = m_guid.group(1).lower()
        m_ac = re.search(r"Current AC Power Setting Index:\s*0x([0-9a-fA-F]+)", line)
        if m_ac and cur_guid:
            ac_map[cur_guid] = int(m_ac.group(1), 16)
    return ac_map


def get_service_start(svc):
    return get_dword(winreg.HKEY_LOCAL_MACHINE, rf"SYSTEM\CurrentControlSet\Services\{svc}", "Start", None)


def get_dir_size_mb(dirs):
    total = 0
    for d in dirs:
        if not d or not os.path.exists(d):
            continue
        for root, _, files in os.walk(d):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except Exception:
                    pass
    return round(total / (1024 * 1024), 1)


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


def get_undo_entries():
    changes = _load_history()["changes"]
    return [
        {
            "display_id": display_id,
            "id": change["id"],
            "name": change["name"],
            "created_at": change["created_at"],
            "value_count": len(change["values"]),
        }
        for display_id, change in enumerate(reversed(changes), 1)
    ]


def begin_item_change(item_id, name):
    global ACTIVE_ITEM
    ACTIVE_ITEM = {
        "id": item_id,
        "name": name,
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "values": [],
    }
    ACTIVE_CHANGE["changes"].append(ACTIVE_ITEM)
    _save_history()


def end_item_change():
    global ACTIVE_ITEM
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
            begin_item_change(index, item["name"])
        except (OSError, ValueError) as exc:
            results.append({"level": "error", "message": f"{t('Geri alma kaydı yazılamadı; sonraki ayarlar uygulanmadı:', 'Could not write undo journal; later settings were not applied:')} {exc}"})
            break
        try:
            item["fix"]()
            if ACTIVE_ITEM["values"]:
                results.append({"level": "success", "message": f"[{index}] {UI['applied']} {item['name']}"})
            else:
                ACTIVE_CHANGE["changes"].remove(ACTIVE_ITEM)
                results.append({"level": "info", "message": f"[{index}] {UI['not_fixable']} {item['name']}"})
        except Exception as exc:
            results.append({"level": "error", "message": f"[{index}] {UI['err']} {item['name']} ({exc})"})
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
                end_item_change()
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
            print(f"  {display_id}. [{change['id']}] {change['name']} ({change['created_at']})")

    if selection is None:
        if not interactive:
            return []
        raw = input(t("Geri alınacak numaraları girin (all = tümü, Enter = iptal): ",
                      "Enter item numbers to undo (all = everything, Enter = cancel): ")).strip().lower()
        if not raw:
            return []
        if raw in ("all", "a", "hepsi", "tümü"):
            chosen = {display_id for display_id, _ in indexed}
        else:
            chosen, valid = parse_selection(raw, {display_id for display_id, _ in indexed},
                                            {display_id for display_id, _ in indexed})
            if not valid:
                if interactive:
                    print(f"{RED}{UI['invalid']}{RESET}")
                return [{"level": "error", "message": UI["invalid"]}]
    else:
        chosen = selection

    results = []
    for display_id, change in indexed:
        if display_id not in chosen:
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
    try:
        info = json.loads(run_ps(command))
    except (TypeError, ValueError):
        return {}
    return info if isinstance(info, dict) else {}


def detect_hardware_summary():
    info = detect_hardware_info()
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
        steam_path = get_sz(root, key, "SteamPath", "")
        if steam_path:
            steam_roots.add(os.path.expandvars(steam_path))
        steam_exe = get_sz(root, key, "SteamExe", "")
        if steam_exe:
            steam_roots.add(os.path.dirname(os.path.expandvars(steam_exe)))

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


def collect_checks():
    items = []
    ac_pwr = get_all_power_ac()

    def add(cat, name, status, state, fix=None, key=None):
        items.append({
            "cat": cat,
            "name": name,
            "status": status,
            "state": state,
            "fix": fix,
            "key": key or f"setting-{len(items) + 1}",
        })

    # === 1. DISPLAY & GPU ===
    c1 = UI["cat_gpu"]
    gpus = run_ps("(Get-CimInstance Win32_VideoController).Name")
    has_igpu = any(x in gpus for x in ("Intel", "Radeon(TM) Graphics"))
    has_dgpu = any(x in gpus for x in ("NVIDIA", "RX "))
    if has_dgpu and not has_igpu:
        add(c1, t("MUX / Harici GPU Modu", "MUX / Discrete GPU Mode"), t("Sadece dGPU Aktif", "dGPU Only Active"), "ok")
    elif has_dgpu and has_igpu:
        add(c1, t("MUX / Harici GPU Modu", "MUX / Discrete GPU Mode"), t("Hibrit Mod (Control Center'dan dGPU seç)", "Hybrid Mode (Set dGPU in Control Center)"), "info")
    else:
        add(c1, t("GPU Yapılandırması", "GPU Configuration"), gpus.replace("\n", " + ") or "N/A", "info")

    hz_out = run_ps("(Get-CimInstance Win32_VideoController | Select-Object -First 1 -ExpandProperty CurrentRefreshRate)")
    hz_nums = [int(x) for x in hz_out.splitlines() if x.strip().isdigit()]
    hz = hz_nums[-1] if hz_nums else 0
    add(c1, t("Ekran Yenileme Hızı", "Display Refresh Rate"), f"{hz} Hz", "ok" if hz >= 120 else "info")

    hags = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "HwSchMode", 1)
    add(c1, t("Donanım Hızlandırmalı GPU Zamanlaması (HAGS)", "Hardware-Accelerated GPU Scheduling (HAGS)"),
        t("Açık", "Enabled") if hags == 2 else t("Kapalı", "Disabled"),
        "info", None)

    g_pref = get_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", "DirectXUserGlobalGPUPreferences", "")
    w_opt = "SwapEffectUpgrade=1" in g_pref
    add(c1, t("Pencere İçi Oyun Optimizasyonu", "Optimizations for Windowed Games"),
        t("Açık", "Enabled") if w_opt else t("Kapalı", "Disabled"),
        "ok" if w_opt else "warn",
        lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", "DirectXUserGlobalGPUPreferences", "SwapEffectUpgrade=1;VRROptimizeEnable=1;"),
        key="windowed-optimizations")

    vrr_opt = "VRROptimizeEnable=1" in g_pref
    add(c1, t("Değişken Yenileme Hızı (VRR) Optimizasyonu", "Variable Refresh Rate (VRR) Optimization"),
        t("Açık", "Enabled") if vrr_opt else t("Kapalı", "Disabled"),
        "ok" if vrr_opt else "warn",
        lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", "DirectXUserGlobalGPUPreferences", "SwapEffectUpgrade=1;VRROptimizeEnable=1;"),
        key="vrr-optimization")

    mpo = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\Dwm", "OverlayTestMode", 0)
    add(c1, t("Multi-Plane Overlay (MPO - Tarayıcı Takılma Önleyici)", "Multi-Plane Overlay (MPO Stutter Fix)"),
        t("Devre Dışı (Önerilen)", "Disabled (Recommended)") if mpo == 5 else t("Aktif (Stutter yapabilir)", "Active (May stutter)"),
        "info", None)

    cs2_path = detect_cs2_path()
    targets = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    if cs2_path and has_dgpu:
        cs2_assigned = "GpuPreference=2" in get_sz(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", cs2_path, ""
        )
        add(c1, t("CS2 Yüksek Performans GPU Tercihi", "CS2 High-Performance GPU Preference"),
            t("Atanmış", "Assigned") if cs2_assigned else t("Varsayılan / Eksik", "Default / Missing"),
            "ok" if cs2_assigned else "warn",
            lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences",
                           cs2_path, "GpuPreference=2;"),
            key="cs2-high-performance-gpu")
    else:
        add(c1, t("CS2 Yüksek Performans GPU Tercihi", "CS2 High-Performance GPU Preference"),
            t("CS2 veya harici GPU bulunamadı", "CS2 or a discrete GPU was not found"), "info",
            key="cs2-high-performance-gpu")

    browser_targets = [path for path in targets if os.path.exists(path)]
    browsers_assigned = bool(browser_targets) and all(
        "GpuPreference=2" in get_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", path, "")
        for path in browser_targets
    )

    add(c1, t("Tarayıcı Yüksek Performans GPU Tercihi", "Browser High-Performance GPU Preference"),
        t("Tarayıcı bulunamadı", "Browsers not found") if not browser_targets else
        (t("Atanmış", "Assigned") if browsers_assigned else t("Varsayılan / Eksik", "Default / Missing")),
        "info", None)

    ch_path = os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Local State")
    ch_hw = True
    if os.path.exists(ch_path):
        try:
            with open(ch_path, "r", encoding="utf-8") as f:
                ch_hw = json.load(f).get("hardware_acceleration_mode", {}).get("enabled", True)
        except Exception:
            pass
    add(c1, t("Chrome Donanım Hızlandırma", "Chrome Hardware Acceleration"),
        t("Açık", "Enabled") if ch_hw else t("Kapalı", "Disabled"), "ok" if ch_hw else "info")

    cache_dirs = [os.environ.get("TEMP"), os.path.expandvars(r"%LOCALAPPDATA%\NVIDIA\DXCache")]
    cache_mb = get_dir_size_mb(cache_dirs)

    add(c1, t("TEMP ve DirectX/NVIDIA Shader Önbelleği", "TEMP & DirectX/NVIDIA Shader Cache"),
        f"{cache_mb} MB", "info", None)

    # === 2. POWER & CPU ===
    c2 = UI["cat_cpu"]
    pwr = run_cmd("powercfg /getactivescheme")
    pwr_ok = any(k in pwr.lower() for k in ("8c5e7fda", "e9a42b02", "high", "ultimate", "a9932169"))

    add(c2, t("Windows Güç Planı", "Windows Power Plan"),
        t("Yüksek / Nihai Performans", "High / Ultimate Performance") if pwr_ok else t("OEM / Dengeli Yönetimli", "OEM / Balanced Managed"),
        "info", None)

    cpu_min = ac_pwr.get("893dee8e-2bef-41e0-89c6-b55d0929964c")
    add(c2, t("İşlemci Minimum Durumu (Prizde)", "Minimum Processor State (Plugged In)"),
        f"{cpu_min}%" if cpu_min is not None else t("Donanım Yönetimli (S0)", "Hardware Managed (S0)"),
        "info", None)

    cpu_max = ac_pwr.get("bc5038f7-23e0-4960-96da-33abaf5935ec")
    add(c2, t("İşlemci Maksimum Durumu (Prizde)", "Maximum Processor State (Plugged In)"),
        f"{cpu_max}%" if cpu_max is not None else t("Donanım Yönetimli (S0)", "Hardware Managed (S0)"),
        "info", None)

    core_park = ac_pwr.get("0cc5b647-c1df-4637-891a-dec35c318583")
    add(c2, t("CPU Çekirdek Park Etme (Core Parking)", "CPU Core Parking (Plugged In)"),
        f"{core_park}% " + t("aktif", "active") if core_park is not None else t("Hibrit CPU / S0 Yönetimli", "Hybrid CPU / S0 Managed"),
        "info", None)

    boost_mode = ac_pwr.get("be337238-0d82-4146-a960-4f3749d470c7")
    add(c2, t("İşlemci Performans Artırma (Turbo Boost)", "Processor Performance Boost Mode"),
        t("Agresif / Açık", "Aggressive / Enabled") if boost_mode in (2, None) else f"Mod={boost_mode}",
        "info", None)

    cool_pol = ac_pwr.get("94d3a615-a899-4ac5-ae2b-e4d8f634367f")
    add(c2, t("Sistem Soğutma İlkesi (Prizde)", "System Cooling Policy (Plugged In)"),
        t("Etkin (Tam Fan)", "Active (Full Fan)") if cool_pol in (1, None) else t("Pasif (Hız Kısma)", "Passive (Throttling)"),
        "info", None)

    usb_susp = ac_pwr.get("48e6b7a6-50f5-4782-a5d4-53bb8f07e226")
    add(c2, t("USB Seçmeli Askıya Alma (Prizde)", "USB Selective Suspend (Plugged In)"),
        t("Devre Dışı", "Disabled") if usb_susp in (0, None) else t("Etkin", "Enabled"),
        "info", None)

    w32_prio = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\PriorityControl", "Win32PrioritySeparation", 2)
    add(c2, t("Ön Plan Uygulama Önceliği (Win32PrioritySeparation)", "Foreground Priority Separation"),
        f"{w32_prio} (0x{w32_prio:X})", "info", None)

    pwr_throt = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling", "PowerThrottlingOff", 0)
    add(c2, t("Windows Güç Kısma (Power Throttling)", "Windows Power Throttling"),
        t("Kapalı", "Disabled") if pwr_throt == 1 else t("Açık", "Enabled"),
        "info", None)

    sys_resp = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "SystemResponsiveness", 20)
    add(c2, t("Multimedya Sistem Tepkiselliği", "Multimedia System Responsiveness"),
        f"{sys_resp}%", "info", None)

    # === 3. GAMING & MULTIMEDIA ===
    c3 = UI["cat_game"]
    dvr = get_dword(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_Enabled", 1)
    add(c3, t("Arka Plan GameDVR Kaydı", "Background GameDVR Recording"),
        t("Kapalı", "Disabled") if dvr == 0 else t("Açık", "Enabled"), "ok" if dvr == 0 else "warn",
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_Enabled", 0),
        key="disable-gamedvr")

    app_cap = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", 1)
    add(c3, t("Xbox Game Bar Yakalama Katmanı", "Xbox Game Bar Capture Overlay"),
        t("Kapalı", "Disabled") if app_cap == 0 else t("Açık", "Enabled"), "ok" if app_cap == 0 else "warn",
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", 0),
        key="disable-xbox-capture")

    fse = get_dword(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_FSEBehaviorMode", 0)
    add(c3, t("Tam Ekran İyileştirmeleri Politikası", "Fullscreen Optimizations Policy"),
        t("Optimize Edilmiş", "Optimized") if fse == 2 else t("Varsayılan", "Default"), "info", None)

    games_key = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"
    gpu_prio = get_dword(winreg.HKEY_LOCAL_MACHINE, games_key, "GPU Priority", 2)
    add(c3, t("MMCSS Oyun GPU Önceliği", "MMCSS Games GPU Priority"),
        str(gpu_prio), "info", None)

    cpu_prio = get_dword(winreg.HKEY_LOCAL_MACHINE, games_key, "Priority", 2)
    add(c3, t("MMCSS Oyun CPU Önceliği", "MMCSS Games CPU Priority"),
        str(cpu_prio), "info", None)

    sched_cat = get_sz(winreg.HKEY_LOCAL_MACHINE, games_key, "Scheduling Category", "Medium")
    add(c3, t("MMCSS Zamanlama Kategorisi", "MMCSS Scheduling Category"),
        sched_cat, "info", None)

    sfio_prio = get_sz(winreg.HKEY_LOCAL_MACHINE, games_key, "SFIO Priority", "Normal")
    add(c3, t("MMCSS Disk/Giriş Önceliği (SFIO)", "MMCSS I/O Priority (SFIO)"),
        sfio_prio, "info", None)

    # === 4. INPUT & TIMER LATENCY ===
    c4 = UI["cat_input"]
    m_spd = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Mouse", "MouseSpeed", "1")

    add(c4, t("Fare İvmesi (İşaretçi Hassasiyetini Artır)", "Mouse Acceleration (Enhance Pointer Precision)"),
        t("Kapalı (1:1 Raw)", "Disabled (1:1 Raw)") if m_spd == "0" else t("Açık", "Enabled"),
        "info", None)

    m_q = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\mouclass\Parameters", "MouseDataQueueSize", 100)
    add(c4, t("Fare Veri Kuyruğu Boyutu", "Mouse Data Queue Size"),
        str(m_q), "info", None)

    k_q = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\kbdclass\Parameters", "KeyboardDataQueueSize", 100)
    add(c4, t("Klavye Veri Kuyruğu Boyutu", "Keyboard Data Queue Size"),
        str(k_q), "info", None)

    sk_flags = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\StickyKeys", "Flags", "510")
    add(c4, t("Yapışkan Tuşlar Kısayolu (5x Shift)", "Sticky Keys Shortcut (5x Shift)"),
        t("Kapalı", "Disabled") if sk_flags == "506" else t("Aktif", "Active"), "info", None)

    fk_flags = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\Keyboard Response", "Flags", "126")
    add(c4, t("Filtre Tuşlar Kısayolu (Sağ Shift)", "Filter Keys Shortcut (Right Shift)"),
        t("Kapalı", "Disabled") if fk_flags == "122" else t("Aktif", "Active"), "info", None)

    tk_flags = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\ToggleKeys", "Flags", "62")
    add(c4, t("Geçiş Tuşları Kısayolu (NumLock)", "Toggle Keys Shortcut (NumLock)"),
        t("Kapalı", "Disabled") if tk_flags == "58" else t("Aktif", "Active"), "info", None)

    t_res = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\kernel", "GlobalTimerResolutionRequests", 0)
    add(c4, t("Global Zamanlayıcı Çözünürlüğü (0.5ms/1ms)", "Global Timer Resolution Requests"),
        t("Açık", "Enabled") if t_res == 1 else t("Varsayılan", "Default"), "info", None)

    bcd_out = run_cmd("bcdedit /enum {current}")
    dtick_off = bool(re.search(r"disabledynamictick\s+yes", bcd_out, re.I))
    add(c4, t("Dinamik Zamanlayıcı Kesmesi (Dynamic Tick)", "Dynamic Tick Timer Interrupt"),
        t("Devre Dışı (Düşük Gecikme)", "Disabled (Low Latency)") if dtick_off else t("Aktif", "Active"),
        "info", None)

    # === 5. NETWORK LATENCY ===
    c5 = UI["cat_net"]
    nagle_out = run_ps(
        "Get-NetAdapter | Where-Object {$_.Status -eq 'Up'} | ForEach-Object {"
        "$p='HKLM:\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters\\Interfaces\\' + $_.InterfaceGuid;"
        "Get-ItemProperty -Path $p -Name TcpAckFrequency -ErrorAction SilentlyContinue | Select-Object -ExpandProperty TcpAckFrequency"
        "}"
    )
    nagle_vals = [x.strip() for x in nagle_out.splitlines() if x.strip().isdigit()]
    nagle_ok = len(nagle_vals) > 0 and all(v == "1" for v in nagle_vals)

    add(c5, t("Nagle Algoritması (TcpAckFrequency / TCPNoDelay)", "Nagle's Algorithm (TcpAckFrequency / TCPNoDelay)"),
        t("Devre Dışı", "Disabled") if nagle_ok else t("Varsayılan (Paket Bekletme Açık)", "Default (Packet Coalescing On)"),
        "info", None)

    net_throt = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "NetworkThrottlingIndex", 10)
    add(c5, t("Windows Ağ Kısma Sınırı (NetworkThrottlingIndex)", "Windows Network Throttling Index"),
        t("Sınırsız", "Unlimited") if net_throt == 0xFFFFFFFF else str(net_throt),
        "info", None)

    do_mode = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\DeliveryOptimization\Config", "DODownloadMode", 1)
    add(c5, t("Teslim İyileştirme P2P Bant Genişliği", "Delivery Optimization P2P Bandwidth"),
        t("Kapalı", "Off") if do_mode == 0 else t("Aktif (Ping yapabilir)", "Active (May spike ping)"),
        "info", None)

    wifi_ps = ac_pwr.get("12bbebe6-58d6-4636-95bb-3217ef867c1a")
    add(c5, t("Wi-Fi Bağdaştırıcısı Güç Tasarrufu (Prizde)", "Wi-Fi Adapter Power Saving (Plugged In)"),
        t("Maksimum Performans", "Maximum Performance") if wifi_ps in (0, None) else t("Güç Tasarrufu Açık", "Power Saving Enabled"),
        "info", None)

    dns_neg = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\Dnscache\Parameters", "MaxNegativeCacheTtl", 5)
    add(c5, t("Negatif DNS Önbelleği Süresi", "Negative DNS Cache TTL"),
        f"{dns_neg}s", "info", None)

    eee_out = run_ps("Get-NetAdapterAdvancedProperty -RegistryKeyword '*EEE' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty RegistryValue")
    eee_on = "1" in eee_out
    add(c5, t("Enerji Verimli Ethernet (EEE)", "Energy-Efficient Ethernet (EEE)"),
        t("Aktif", "Enabled") if eee_on else t("Kapalı / Desteklenmiyor", "Disabled / N/A"),
        "info", None)

    # === 6. STORAGE & MEMORY ===
    c6 = UI["cat_mem"]
    sysmain = get_service_start("SysMain")
    add(c6, t("SysMain (Superfetch) Hizmeti", "SysMain (Superfetch) Service"),
        t("Devre Dışı", "Disabled") if sysmain == 4 else t("Aktif", "Active"),
        "info", None)

    la_out = run_cmd("fsutil behavior query disablelastaccess")
    la_m = re.search(r"=\s*(\d+)", la_out)
    la_val = int(la_m.group(1)) if la_m else 0
    add(c6, t("NTFS Son Erişim Zaman Damgası", "NTFS Last Access Timestamp"),
        t("Devre Dışı", "Disabled") if la_val in (1, 3) else t("Aktif", "Enabled"),
        "info", None)

    d83_out = run_cmd("fsutil 8dot3name query C:")
    d83_off = "disabled" in d83_out.lower() or "1" in re.findall(r"state is:\s*(\d+)", d83_out.lower())
    add(c6, t("NTFS 8.3 Kısa Dosya Adı Oluşturma", "NTFS 8.3 Short Filename Creation"),
        t("Devre Dışı", "Disabled") if d83_off else t("Aktif", "Enabled"),
        "info", None)

    mu_out = run_cmd("fsutil behavior query memoryusage")
    mu_m = re.search(r"=\s*(\d+)", mu_out)
    mu_val = int(mu_m.group(1)) if mu_m else 1
    add(c6, t("NTFS Dosya Sistemi Bellek Havuzu", "NTFS File System Memory Pool"),
        t("Artırılmış (2)", "Raised (2)") if mu_val == 2 else t("Varsayılan (1)", "Default (1)"),
        "info", None)

    hib_boot = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Power", "HiberbootEnabled", 1)
    add(c6, t("Hızlı Başlatma (Fast Startup)", "Windows Fast Startup"),
        t("Kapalı (Temiz Açılış)", "Disabled (Clean Boot)") if hib_boot == 0 else t("Açık", "Enabled"),
        "info", None)

    ss_on = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\StorageSense\Parameters\StoragePolicy", "01", 0)
    add(c6, t("Akıllı Depolama (Storage Sense)", "Storage Sense Auto-Cleanup"),
        t("Açık", "Enabled") if ss_on == 1 else t("Kapalı", "Disabled"),
        "info", None)

    hib_reg = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power", "HibernateEnabled", 1)
    hib_exists = os.path.exists(r"C:\hiberfil.sys") and (hib_reg != 0)

    add(c6, t("Hazırda Bekletme Dosyası (hiberfil.sys)", "Hibernation File (hiberfil.sys)"),
        t("Mevcut", "Present") if hib_exists else t("Kapalı", "Disabled"),
        "info", None)

    # === 7. DESKTOP & VISUAL EFFECTS ===
    c7 = UI["cat_ui"]
    transp = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", 1)
    add(c7, t("Windows Saydamlık Efektleri", "Windows Transparency Effects"),
        t("Kapalı", "Disabled") if transp == 0 else t("Açık", "Enabled"),
        "info", None)

    vfx = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting", 0)
    add(c7, t("Görsel Efektler Performans Modu", "Visual Effects Performance Mode"),
        t("En İyi Performans", "Best Performance") if vfx == 2 else t("Varsayılan / Görünüm", "Default / Appearance"),
        "info", None)

    min_anim = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop\WindowMetrics", "MinAnimate", "1")
    add(c7, t("Pencere Küçültme/Büyütme Animasyonu", "Window Minimize/Maximize Animation"),
        t("Kapalı", "Disabled") if min_anim == "0" else t("Açık", "Enabled"),
        "info", None)

    w_pkg = run_ps("(Get-AppxPackage *WebExperience*).Name")
    widgets_off = (w_pkg == "")

    add(c7, t("Görev Çubuğu Araçları (Widgets / WebView2)", "Taskbar Widgets (WebView2)"),
        t("Kaldırıldı / Kapalı", "Removed / Disabled") if widgets_off else t("Aktif", "Active"),
        "info", None)

    menu_delay = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "MenuShowDelay", "400")
    add(c7, t("Menü Açılış Gecikmesi (MenuShowDelay)", "Menu Show Delay"),
        f"{menu_delay} ms", "info", None)

    drag_full = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "DragFullWindows", "1")
    add(c7, t("Pencere Sürüklerken İçerik Gösterimi", "Show Window Contents While Dragging"),
        t("Kapalı", "Disabled") if drag_full == "0" else t("Açık", "Enabled"),
        "info", None)

    # === 8. BACKGROUND, TELEMETRY & SECURITY ===
    c8 = UI["cat_bg"]
    bg_apps = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications", "GlobalUserDisabled", 0)
    add(c8, t("Arka Plan UWP/Mağaza Uygulamaları", "Background UWP/Store Apps"),
        t("Kapalı", "Disabled") if bg_apps == 1 else t("Açık", "Enabled"),
        "info", None)

    diag = get_service_start("DiagTrack")
    add(c8, t("Telemetri Hizmeti (DiagTrack)", "Connected User Experiences & Telemetry (DiagTrack)"),
        t("Devre Dışı", "Disabled") if diag == 4 else t("Aktif", "Active"),
        "info", None)

    wap = get_service_start("dmwappushservice")
    add(c8, t("WAP Push Mesaj Yönlendirme Hizmeti", "WAP Push Message Routing Service"),
        t("Devre Dışı", "Disabled") if wap == 4 else t("Aktif", "Active"),
        "info", None)

    wer = get_service_start("WerSvc")
    add(c8, t("Windows Hata Raporlama Hizmeti (WerSvc)", "Windows Error Reporting Service (WerSvc)"),
        t("Devre Dışı", "Disabled") if wer == 4 else t("Aktif", "Active"),
        "info", None)

    wsearch = get_service_start("WSearch")
    add(c8, t("Windows Arama Dizin Oluşturucu (WSearch)", "Windows Search Indexer (WSearch)"),
        t("Devre Dışı", "Disabled") if wsearch == 4 else t("Aktif (Arka plan disk yükü)", "Active (Background disk load)"),
        "info", None)

    tailored = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Privacy", "TailoredExperiencesWithDiagnosticDataEnabled", 1)
    ad_id = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", 1)

    add(c8, t("Reklam Kimliği ve Tanılama Önerileri", "Advertising ID & Tailored Experiences"),
        t("Kapalı", "Disabled") if (tailored == 0 and ad_id == 0) else t("Açık", "Enabled"),
        "info", None)

    vbs = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\DeviceGuard", "EnableVirtualizationBasedSecurity", 0)
    hvci = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity", "Enabled", 0)
    vbs_on = (vbs == 1) or (hvci == 1)

    add(c8, t("VBS / Bellek Bütünlüğü (FACEIT/Vanguard kullanıyorsan seçme!)", "VBS / Memory Integrity (Skip if playing FACEIT/Valorant!)"),
        t("Aktif (FPS düşürür)", "Active (Lowers FPS)") if vbs_on else t("Kapalı", "Disabled"),
        "info", None)

    st_cnt = run_ps("(Get-CimInstance Win32_StartupCommand).Count")
    add(c8, t("Başlangıç Uygulamaları Sayısı", "Startup Applications Count"),
        f"{st_cnt or '?'} " + t("uygulama", "apps"), "info")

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
            parts = [p for p in tok.split("-") if p != ""]
            if not parts or not all(p.isdigit() for p in parts):
                return [], False
            nums = [int(p) for p in parts]
            if len(nums) == 2 and nums[0] < nums[1]:
                chosen.extend(range(nums[0], nums[1] + 1))
            else:
                chosen.extend(nums)
        elif tok.isdigit():
            chosen.append(int(tok))
        else:
            return [], False

    if not chosen or any(n not in all_ids for n in chosen):
        return [], False

    return list(dict.fromkeys(chosen)), True


def main():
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
    print(f"{BOLD}{UI['summary'].format(total=len(items), ok=ok_cnt, warn=warn_cnt, info=info_cnt)}{RESET}")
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
