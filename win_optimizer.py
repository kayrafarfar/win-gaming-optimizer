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

PROFILE_DIR = os.path.join(os.environ.get("PROGRAMDATA", r"C:\ProgramData"), "WinOptimizer")
PROFILE_PATH = os.path.join(PROFILE_DIR, "profile.json")
TASK_NAME = "WinOptimizer_Persist"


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
        "admin_err": "[HATA] Lütfen terminali YÖNETİCİ OLARAK çalıştırın.",
        "title": "=== WINDOWS & OYUN PERFORMANS OPTİMİZASYON ARACI ===",
        "scanning": "Sistem ayarları taranıyor...",
        "summary": "Özet -> Toplam: {total} | Optimum: {ok} | Düzeltilebilir [!]: {warn} | Bilgi [i]: {info}",
        "no_fix": "Düzeltilecek bir ayar bulunamadı, sistem zaten optimum!",
        "select_title": "Seçim Yapın:",
        "opt_y": "  y          -> Düzeltilebilir [!] tüm ayarları uygula ve açılışta koru",
        "opt_n": "  n          -> Hiçbirini uygulama ve çık",
        "opt_num": "  1-2-3      -> Sadece seçtiğin numaraları uygula (örn: 3-6-17 veya 3, 6, 17-20)",
        "opt_r": "  r          -> Açılışta otomatik koruma görevini kaldır",
        "prompt": "Seçiminiz (y / n / r / 1-2-3): ",
        "invalid": "[!] Geçersiz giriş.",
        "backup_ok": "[+] Kayıt defteri yedeği masaüstüne alındı:",
        "persist_ok": "[+] Açılış koruması aktif (yeniden başlatmada ayarlar sıfırlanmaz).",
        "persist_del": "[+] Açılış koruması görevi kaldırıldı.",
        "applying": "\nSeçilen {count} ayar uygulanıyor...\n",
        "applied": "[+] Uygulandı:",
        "not_fixable": "[i] Atlandı (zaten optimum veya donanım yönetimli):",
        "err": "[-] Hata:",
        "cancelled": "İşlem iptal edildi.",
        "done": "Tamamlandı! Değişikliklerin tam geçerli olması için bilgisayarı yeniden başlatın.",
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
        "admin_err": "[ERROR] Please run the terminal AS ADMINISTRATOR.",
        "title": "=== WINDOWS & GAMING PERFORMANCE OPTIMIZER ===",
        "scanning": "Scanning system settings...",
        "summary": "Summary -> Total: {total} | Optimal: {ok} | Fixable [!]: {warn} | Info [i]: {info}",
        "no_fix": "No fixable issues found, system is already optimal!",
        "select_title": "Choose Action:",
        "opt_y": "  y          -> Apply ALL fixable [!] settings & persist on boot",
        "opt_n": "  n          -> Apply none and exit",
        "opt_num": "  1-2-3      -> Apply ONLY selected numbers (e.g. 3-6-17 or 3, 6, 17-20)",
        "opt_r": "  r          -> Remove startup persistence task",
        "prompt": "Your choice (y / n / r / 1-2-3): ",
        "invalid": "[!] Invalid input.",
        "backup_ok": "[+] Registry backup saved to Desktop:",
        "persist_ok": "[+] Startup persistence enabled (settings won't reset after reboot).",
        "persist_del": "[+] Startup persistence task removed.",
        "applying": "\nApplying {count} selected setting(s)...\n",
        "applied": "[+] Applied:",
        "not_fixable": "[i] Skipped (already optimal or hardware-managed):",
        "err": "[-] Error:",
        "cancelled": "Cancelled.",
        "done": "Done! Restart your PC for all changes to take full effect.",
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


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def run_cmd(cmd):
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
        return p.stdout.strip()
    except Exception:
        return ""


def run_ps(cmd):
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
        return p.stdout.strip()
    except Exception:
        return ""


def get_dword(root, path, name, default=None):
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as k:
            val, _ = winreg.QueryValueEx(k, name)
            return int(val)
    except Exception:
        return default


def set_dword(root, path, name, value):
    with winreg.CreateKey(root, path) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(value))


def get_sz(root, path, name, default=None):
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as k:
            val, _ = winreg.QueryValueEx(k, name)
            return str(val)
    except Exception:
        return default


def set_sz(root, path, name, value):
    with winreg.CreateKey(root, path) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_SZ, str(value))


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


def set_power_ac(sub_guid, set_guid, val):
    run_cmd(f"powercfg -attributes {sub_guid} {set_guid} -ATTRIB_HIDE")
    run_cmd(f"powercfg /setacvalueindex SCHEME_CURRENT {sub_guid} {set_guid} {val}")
    run_cmd("powercfg /setactive SCHEME_CURRENT")


def get_service_start(svc):
    return get_dword(winreg.HKEY_LOCAL_MACHINE, rf"SYSTEM\CurrentControlSet\Services\{svc}", "Start", None)


def disable_service(svc):
    run_cmd(f"sc stop {svc}")
    run_cmd(f"sc config {svc} start= disabled")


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


def backup_registry():
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    if not os.path.exists(desktop):
        desktop = os.path.expanduser("~")
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_file = os.path.join(desktop, f"WinOptimizer_Backup_{ts}.reg")
    run_cmd(f'reg export "HKCU\\Software\\Microsoft" "{out_file}" /y')
    print(f"{GREEN}{UI['backup_ok']} {out_file}{RESET}")


def setup_persistence(selected_ids):
    os.makedirs(PROFILE_DIR, exist_ok=True)
    existing = []
    if os.path.exists(PROFILE_PATH):
        try:
            with open(PROFILE_PATH, "r", encoding="utf-8") as f:
                existing = json.load(f).get("ids", [])
        except Exception:
            existing = []
    merged = sorted(set(existing) | set(selected_ids))
    with open(PROFILE_PATH, "w", encoding="utf-8") as f:
        json.dump({"ids": merged}, f)

    script_path = os.path.abspath(__file__)
    py_exe = sys.executable
    pyw_exe = py_exe.replace("python.exe", "pythonw.exe")
    runner = pyw_exe if os.path.exists(pyw_exe) else py_exe
    tr_cmd = f'"{runner}" "{script_path}" --silent'
    run_cmd(f'schtasks /create /tn "{TASK_NAME}" /tr "{tr_cmd}" /sc onlogon /delay 0000:35 /rl highest /f')
    print(f"{GREEN}{UI['persist_ok']}{RESET}")


def remove_persistence():
    run_cmd(f'schtasks /delete /tn "{TASK_NAME}" /f')
    if os.path.exists(PROFILE_PATH):
        try:
            os.remove(PROFILE_PATH)
        except Exception:
            pass
    print(f"{GREEN}{UI['persist_del']}{RESET}")


def collect_checks():
    items = []
    ac_pwr = get_all_power_ac()

    def add(cat, name, status, state, fix=None):
        items.append({"cat": cat, "name": name, "status": status, "state": state, "fix": fix})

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
        "ok" if hags == 2 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "HwSchMode", 2))

    g_pref = get_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", "DirectXUserGlobalGPUPreferences", "")
    w_opt = "SwapEffectUpgrade=1" in g_pref
    add(c1, t("Pencere İçi Oyun Optimizasyonu", "Optimizations for Windowed Games"),
        t("Açık", "Enabled") if w_opt else t("Kapalı", "Disabled"),
        "ok" if w_opt else "warn",
        lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", "DirectXUserGlobalGPUPreferences", "SwapEffectUpgrade=1;VRROptimizeEnable=1;"))

    vrr_opt = "VRROptimizeEnable=1" in g_pref
    add(c1, t("Değişken Yenileme Hızı (VRR) Optimizasyonu", "Variable Refresh Rate (VRR) Optimization"),
        t("Açık", "Enabled") if vrr_opt else t("Kapalı", "Disabled"),
        "ok" if vrr_opt else "warn",
        lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", "DirectXUserGlobalGPUPreferences", "SwapEffectUpgrade=1;VRROptimizeEnable=1;"))

    mpo = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\Dwm", "OverlayTestMode", 0)
    add(c1, t("Multi-Plane Overlay (MPO - Tarayıcı Takılma Önleyici)", "Multi-Plane Overlay (MPO Stutter Fix)"),
        t("Devre Dışı (Önerilen)", "Disabled (Recommended)") if mpo == 5 else t("Aktif (Stutter yapabilir)", "Active (May stutter)"),
        "ok" if mpo == 5 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\Dwm", "OverlayTestMode", 5))

    targets = [
        r"C:\Program Files (x86)\Steam\steamapps\common\Counter-Strike Global Offensive\game\bin\win64\cs2.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    existing_targets = [p for p in targets if os.path.exists(p)]
    all_assigned = all(
        "GpuPreference=2" in get_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", p, "")
        for p in existing_targets
    ) if existing_targets else True

    def fix_gpu_apps():
        for p in existing_targets:
            set_sz(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences", p, "GpuPreference=2;")

    add(c1, t("CS2 ve Tarayıcı Yüksek Performans GPU Tercihi", "CS2 & Browser High-Performance GPU Preference"),
        t("Atanmış", "Assigned") if all_assigned else t("Varsayılan / Eksik", "Default / Missing"),
        "ok" if all_assigned else "warn",
        fix_gpu_apps if existing_targets else None)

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

    def fix_caches():
        for d in cache_dirs:
            if d and os.path.exists(d):
                run_cmd(f'del /q /f /s "{d}\\*"')

    add(c1, t("TEMP ve DirectX/NVIDIA Shader Önbelleği", "TEMP & DirectX/NVIDIA Shader Cache"),
        f"{cache_mb} MB", "warn" if cache_mb > 500 else "ok", fix_caches)

    # === 2. POWER & CPU ===
    c2 = UI["cat_cpu"]
    pwr = run_cmd("powercfg /getactivescheme")
    pwr_ok = any(k in pwr.lower() for k in ("8c5e7fda", "e9a42b02", "high", "ultimate", "a9932169"))

    def fix_pwr():
        run_cmd("powercfg -duplicatescheme e9a42b02-d5df-448d-aa00-03f14749eb61")
        r = subprocess.run("powercfg /setactive e9a42b02-d5df-448d-aa00-03f14749eb61", shell=True, capture_output=True)
        if r.returncode != 0:
            run_cmd("powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c")

    add(c2, t("Windows Güç Planı", "Windows Power Plan"),
        t("Yüksek / Nihai Performans", "High / Ultimate Performance") if pwr_ok else t("OEM / Dengeli Yönetimli", "OEM / Balanced Managed"),
        "ok" if pwr_ok else "info", fix_pwr)

    cpu_min = ac_pwr.get("893dee8e-2bef-41e0-89c6-b55d0929964c")
    add(c2, t("İşlemci Minimum Durumu (Prizde)", "Minimum Processor State (Plugged In)"),
        f"{cpu_min}%" if cpu_min is not None else t("Donanım Yönetimli (S0)", "Hardware Managed (S0)"),
        "ok" if cpu_min == 100 else ("info" if cpu_min is None else "warn"),
        lambda: set_power_ac("SUB_PROCESSOR", "PROCTHROTTLEMIN", 100))

    cpu_max = ac_pwr.get("bc5038f7-23e0-4960-96da-33abaf5935ec")
    add(c2, t("İşlemci Maksimum Durumu (Prizde)", "Maximum Processor State (Plugged In)"),
        f"{cpu_max}%" if cpu_max is not None else t("Donanım Yönetimli (S0)", "Hardware Managed (S0)"),
        "ok" if cpu_max == 100 else ("info" if cpu_max is None else "warn"),
        lambda: set_power_ac("SUB_PROCESSOR", "PROCTHROTTLEMAX", 100))

    core_park = ac_pwr.get("0cc5b647-c1df-4637-891a-dec35c318583")
    add(c2, t("CPU Çekirdek Park Etme (Core Parking)", "CPU Core Parking (Plugged In)"),
        f"{core_park}% " + t("aktif", "active") if core_park is not None else t("Hibrit CPU / S0 Yönetimli", "Hybrid CPU / S0 Managed"),
        "ok" if core_park == 100 else ("info" if core_park is None else "warn"),
        lambda: set_power_ac("SUB_PROCESSOR", "CPMINCORES", 100))

    boost_mode = ac_pwr.get("be337238-0d82-4146-a960-4f3749d470c7")
    add(c2, t("İşlemci Performans Artırma (Turbo Boost)", "Processor Performance Boost Mode"),
        t("Agresif / Açık", "Aggressive / Enabled") if boost_mode in (2, None) else f"Mod={boost_mode}",
        "ok" if boost_mode in (2, None) else "warn",
        lambda: set_power_ac("SUB_PROCESSOR", "PERFBOOSTMODE", 2))

    cool_pol = ac_pwr.get("94d3a615-a899-4ac5-ae2b-e4d8f634367f")
    add(c2, t("Sistem Soğutma İlkesi (Prizde)", "System Cooling Policy (Plugged In)"),
        t("Etkin (Tam Fan)", "Active (Full Fan)") if cool_pol in (1, None) else t("Pasif (Hız Kısma)", "Passive (Throttling)"),
        "ok" if cool_pol in (1, None) else "warn",
        lambda: set_power_ac("SUB_PROCESSOR", "SYSCOOLPOL", 1))

    usb_susp = ac_pwr.get("48e6b7a6-50f5-4782-a5d4-53bb8f07e226")
    add(c2, t("USB Seçmeli Askıya Alma (Prizde)", "USB Selective Suspend (Plugged In)"),
        t("Devre Dışı", "Disabled") if usb_susp in (0, None) else t("Etkin", "Enabled"),
        "ok" if usb_susp in (0, None) else "warn",
        lambda: set_power_ac("2a737441-1930-4402-8d77-b2bebba308a3", "48e6b7a6-50f5-4782-a5d4-53bb8f07e226", 0))

    w32_prio = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\PriorityControl", "Win32PrioritySeparation", 2)
    add(c2, t("Ön Plan Uygulama Önceliği (Win32PrioritySeparation)", "Foreground Priority Separation"),
        f"{w32_prio} (0x{w32_prio:X})", "ok" if w32_prio in (38, 40) else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\PriorityControl", "Win32PrioritySeparation", 38))

    pwr_throt = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling", "PowerThrottlingOff", 0)
    add(c2, t("Windows Güç Kısma (Power Throttling)", "Windows Power Throttling"),
        t("Kapalı", "Disabled") if pwr_throt == 1 else t("Açık", "Enabled"),
        "ok" if pwr_throt == 1 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling", "PowerThrottlingOff", 1))

    sys_resp = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "SystemResponsiveness", 20)
    add(c2, t("Multimedya Sistem Tepkiselliği", "Multimedia System Responsiveness"),
        f"{sys_resp}%", "ok" if sys_resp <= 10 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "SystemResponsiveness", 10))

    # === 3. GAMING & MULTIMEDIA ===
    c3 = UI["cat_game"]
    dvr = get_dword(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_Enabled", 1)
    add(c3, t("Arka Plan GameDVR Kaydı", "Background GameDVR Recording"),
        t("Kapalı", "Disabled") if dvr == 0 else t("Açık", "Enabled"), "ok" if dvr == 0 else "warn",
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_Enabled", 0))

    app_cap = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", 1)
    add(c3, t("Xbox Game Bar Yakalama Katmanı", "Xbox Game Bar Capture Overlay"),
        t("Kapalı", "Disabled") if app_cap == 0 else t("Açık", "Enabled"), "ok" if app_cap == 0 else "warn",
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", 0))

    fse = get_dword(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_FSEBehaviorMode", 0)
    add(c3, t("Tam Ekran İyileştirmeleri Politikası", "Fullscreen Optimizations Policy"),
        t("Optimize Edilmiş", "Optimized") if fse == 2 else t("Varsayılan", "Default"), "ok" if fse == 2 else "warn",
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_FSEBehaviorMode", 2))

    games_key = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"
    gpu_prio = get_dword(winreg.HKEY_LOCAL_MACHINE, games_key, "GPU Priority", 2)
    add(c3, t("MMCSS Oyun GPU Önceliği", "MMCSS Games GPU Priority"),
        str(gpu_prio), "ok" if gpu_prio == 8 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, games_key, "GPU Priority", 8))

    cpu_prio = get_dword(winreg.HKEY_LOCAL_MACHINE, games_key, "Priority", 2)
    add(c3, t("MMCSS Oyun CPU Önceliği", "MMCSS Games CPU Priority"),
        str(cpu_prio), "ok" if cpu_prio == 6 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, games_key, "Priority", 6))

    sched_cat = get_sz(winreg.HKEY_LOCAL_MACHINE, games_key, "Scheduling Category", "Medium")
    add(c3, t("MMCSS Zamanlama Kategorisi", "MMCSS Scheduling Category"),
        sched_cat, "ok" if sched_cat == "High" else "warn",
        lambda: set_sz(winreg.HKEY_LOCAL_MACHINE, games_key, "Scheduling Category", "High"))

    sfio_prio = get_sz(winreg.HKEY_LOCAL_MACHINE, games_key, "SFIO Priority", "Normal")
    add(c3, t("MMCSS Disk/Giriş Önceliği (SFIO)", "MMCSS I/O Priority (SFIO)"),
        sfio_prio, "ok" if sfio_prio == "High" else "warn",
        lambda: set_sz(winreg.HKEY_LOCAL_MACHINE, games_key, "SFIO Priority", "High"))

    # === 4. INPUT & TIMER LATENCY ===
    c4 = UI["cat_input"]
    m_spd = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Mouse", "MouseSpeed", "1")

    def fix_mouse_accel():
        set_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Mouse", "MouseSpeed", "0")
        set_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Mouse", "MouseThreshold1", "0")
        set_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Mouse", "MouseThreshold2", "0")

    add(c4, t("Fare İvmesi (İşaretçi Hassasiyetini Artır)", "Mouse Acceleration (Enhance Pointer Precision)"),
        t("Kapalı (1:1 Raw)", "Disabled (1:1 Raw)") if m_spd == "0" else t("Açık", "Enabled"),
        "ok" if m_spd == "0" else "warn", fix_mouse_accel)

    m_q = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\mouclass\Parameters", "MouseDataQueueSize", 100)
    add(c4, t("Fare Veri Kuyruğu Boyutu", "Mouse Data Queue Size"),
        str(m_q), "ok" if m_q <= 50 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\mouclass\Parameters", "MouseDataQueueSize", 50))

    k_q = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\kbdclass\Parameters", "KeyboardDataQueueSize", 100)
    add(c4, t("Klavye Veri Kuyruğu Boyutu", "Keyboard Data Queue Size"),
        str(k_q), "ok" if k_q <= 50 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\kbdclass\Parameters", "KeyboardDataQueueSize", 50))

    sk_flags = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\StickyKeys", "Flags", "510")
    add(c4, t("Yapışkan Tuşlar Kısayolu (5x Shift)", "Sticky Keys Shortcut (5x Shift)"),
        t("Kapalı", "Disabled") if sk_flags == "506" else t("Aktif", "Active"), "ok" if sk_flags == "506" else "warn",
        lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\StickyKeys", "Flags", "506"))

    fk_flags = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\Keyboard Response", "Flags", "126")
    add(c4, t("Filtre Tuşlar Kısayolu (Sağ Shift)", "Filter Keys Shortcut (Right Shift)"),
        t("Kapalı", "Disabled") if fk_flags == "122" else t("Aktif", "Active"), "ok" if fk_flags == "122" else "warn",
        lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\Keyboard Response", "Flags", "122"))

    tk_flags = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\ToggleKeys", "Flags", "62")
    add(c4, t("Geçiş Tuşları Kısayolu (NumLock)", "Toggle Keys Shortcut (NumLock)"),
        t("Kapalı", "Disabled") if tk_flags == "58" else t("Aktif", "Active"), "ok" if tk_flags == "58" else "warn",
        lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\ToggleKeys", "Flags", "58"))

    t_res = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\kernel", "GlobalTimerResolutionRequests", 0)
    add(c4, t("Global Zamanlayıcı Çözünürlüğü (0.5ms/1ms)", "Global Timer Resolution Requests"),
        t("Açık", "Enabled") if t_res == 1 else t("Varsayılan", "Default"), "ok" if t_res == 1 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\kernel", "GlobalTimerResolutionRequests", 1))

    bcd_out = run_cmd("bcdedit /enum {current}")
    dtick_off = bool(re.search(r"disabledynamictick\s+yes", bcd_out, re.I))
    add(c4, t("Dinamik Zamanlayıcı Kesmesi (Dynamic Tick)", "Dynamic Tick Timer Interrupt"),
        t("Devre Dışı (Düşük Gecikme)", "Disabled (Low Latency)") if dtick_off else t("Aktif", "Active"),
        "ok" if dtick_off else "warn",
        lambda: run_cmd("bcdedit /set disabledynamictick yes"))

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

    def fix_nagle():
        run_ps(
            "Get-NetAdapter | Where-Object {$_.Status -eq 'Up'} | ForEach-Object {"
            "$p='HKLM:\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters\\Interfaces\\' + $_.InterfaceGuid;"
            "if (Test-Path $p) {"
            "New-ItemProperty -Path $p -Name TcpAckFrequency -Value 1 -PropertyType DWord -Force | Out-Null;"
            "New-ItemProperty -Path $p -Name TCPNoDelay -Value 1 -PropertyType DWord -Force | Out-Null;"
            "}}"
        )

    add(c5, t("Nagle Algoritması (TcpAckFrequency / TCPNoDelay)", "Nagle's Algorithm (TcpAckFrequency / TCPNoDelay)"),
        t("Devre Dışı", "Disabled") if nagle_ok else t("Varsayılan (Paket Bekletme Açık)", "Default (Packet Coalescing On)"),
        "ok" if nagle_ok else "warn", fix_nagle)

    net_throt = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "NetworkThrottlingIndex", 10)
    add(c5, t("Windows Ağ Kısma Sınırı (NetworkThrottlingIndex)", "Windows Network Throttling Index"),
        t("Sınırsız", "Unlimited") if net_throt == 0xFFFFFFFF else str(net_throt),
        "ok" if net_throt == 0xFFFFFFFF else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "NetworkThrottlingIndex", 0xFFFFFFFF))

    do_mode = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\DeliveryOptimization\Config", "DODownloadMode", 1)
    add(c5, t("Teslim İyileştirme P2P Bant Genişliği", "Delivery Optimization P2P Bandwidth"),
        t("Kapalı", "Off") if do_mode == 0 else t("Aktif (Ping yapabilir)", "Active (May spike ping)"),
        "ok" if do_mode == 0 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\DeliveryOptimization\Config", "DODownloadMode", 0))

    wifi_ps = ac_pwr.get("12bbebe6-58d6-4636-95bb-3217ef867c1a")
    add(c5, t("Wi-Fi Bağdaştırıcısı Güç Tasarrufu (Prizde)", "Wi-Fi Adapter Power Saving (Plugged In)"),
        t("Maksimum Performans", "Maximum Performance") if wifi_ps in (0, None) else t("Güç Tasarrufu Açık", "Power Saving Enabled"),
        "ok" if wifi_ps in (0, None) else "warn",
        lambda: set_power_ac("19cbb8fa-5279-450e-9fac-8a3d5fedd0c1", "12bbebe6-58d6-4636-95bb-3217ef867c1a", 0))

    dns_neg = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\Dnscache\Parameters", "MaxNegativeCacheTtl", 5)
    add(c5, t("Negatif DNS Önbelleği Süresi", "Negative DNS Cache TTL"),
        f"{dns_neg}s", "ok" if dns_neg == 0 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\Dnscache\Parameters", "MaxNegativeCacheTtl", 0))

    eee_out = run_ps("Get-NetAdapterAdvancedProperty -RegistryKeyword '*EEE' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty RegistryValue")
    eee_on = "1" in eee_out
    add(c5, t("Enerji Verimli Ethernet (EEE)", "Energy-Efficient Ethernet (EEE)"),
        t("Aktif", "Enabled") if eee_on else t("Kapalı / Desteklenmiyor", "Disabled / N/A"),
        "warn" if eee_on else "ok",
        lambda: run_ps("Get-NetAdapterAdvancedProperty -RegistryKeyword '*EEE' -ErrorAction SilentlyContinue | Set-NetAdapterAdvancedProperty -RegistryValue 0"))

    # === 6. STORAGE & MEMORY ===
    c6 = UI["cat_mem"]
    sysmain = get_service_start("SysMain")
    add(c6, t("SysMain (Superfetch) Hizmeti", "SysMain (Superfetch) Service"),
        t("Devre Dışı", "Disabled") if sysmain == 4 else t("Aktif", "Active"),
        "ok" if sysmain == 4 else "warn", lambda: disable_service("SysMain"))

    la_out = run_cmd("fsutil behavior query disablelastaccess")
    la_m = re.search(r"=\s*(\d+)", la_out)
    la_val = int(la_m.group(1)) if la_m else 0
    add(c6, t("NTFS Son Erişim Zaman Damgası", "NTFS Last Access Timestamp"),
        t("Devre Dışı", "Disabled") if la_val in (1, 3) else t("Aktif", "Enabled"),
        "ok" if la_val in (1, 3) else "warn",
        lambda: run_cmd("fsutil behavior set disablelastaccess 1"))

    d83_out = run_cmd("fsutil 8dot3name query C:")
    d83_off = "disabled" in d83_out.lower() or "1" in re.findall(r"state is:\s*(\d+)", d83_out.lower())
    add(c6, t("NTFS 8.3 Kısa Dosya Adı Oluşturma", "NTFS 8.3 Short Filename Creation"),
        t("Devre Dışı", "Disabled") if d83_off else t("Aktif", "Enabled"),
        "ok" if d83_off else "warn",
        lambda: run_cmd("fsutil 8dot3name set 1"))

    mu_out = run_cmd("fsutil behavior query memoryusage")
    mu_m = re.search(r"=\s*(\d+)", mu_out)
    mu_val = int(mu_m.group(1)) if mu_m else 1
    add(c6, t("NTFS Dosya Sistemi Bellek Havuzu", "NTFS File System Memory Pool"),
        t("Artırılmış (2)", "Raised (2)") if mu_val == 2 else t("Varsayılan (1)", "Default (1)"),
        "ok" if mu_val == 2 else "warn",
        lambda: run_cmd("fsutil behavior set memoryusage 2"))

    hib_boot = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Power", "HiberbootEnabled", 1)
    add(c6, t("Hızlı Başlatma (Fast Startup)", "Windows Fast Startup"),
        t("Kapalı (Temiz Açılış)", "Disabled (Clean Boot)") if hib_boot == 0 else t("Açık", "Enabled"),
        "ok" if hib_boot == 0 else "warn",
        lambda: set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Power", "HiberbootEnabled", 0))

    ss_on = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\StorageSense\Parameters\StoragePolicy", "01", 0)
    add(c6, t("Akıllı Depolama (Storage Sense)", "Storage Sense Auto-Cleanup"),
        t("Açık", "Enabled") if ss_on == 1 else t("Kapalı", "Disabled"),
        "ok" if ss_on == 1 else "warn",
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\StorageSense\Parameters\StoragePolicy", "01", 1))

    hib_reg = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power", "HibernateEnabled", 1)
    hib_exists = os.path.exists(r"C:\hiberfil.sys") and (hib_reg != 0)

    def fix_hib():
        run_cmd("powercfg -h off")
        set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power", "HibernateEnabled", 0)
        set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Power", "HibernateEnabledDefault", 0)

    add(c6, t("Hazırda Bekletme Dosyası (hiberfil.sys)", "Hibernation File (hiberfil.sys)"),
        t("Mevcut", "Present") if hib_exists else t("Kapalı", "Disabled"),
        "warn" if hib_exists else "ok", fix_hib)

    # === 7. DESKTOP & VISUAL EFFECTS ===
    c7 = UI["cat_ui"]
    transp = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", 1)
    add(c7, t("Windows Saydamlık Efektleri", "Windows Transparency Effects"),
        t("Kapalı", "Disabled") if transp == 0 else t("Açık", "Enabled"),
        "ok" if transp == 0 else "warn",
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", 0))

    vfx = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting", 0)
    add(c7, t("Görsel Efektler Performans Modu", "Visual Effects Performance Mode"),
        t("En İyi Performans", "Best Performance") if vfx == 2 else t("Varsayılan / Görünüm", "Default / Appearance"),
        "ok" if vfx == 2 else "warn",
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting", 2))

    min_anim = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop\WindowMetrics", "MinAnimate", "1")
    add(c7, t("Pencere Küçültme/Büyütme Animasyonu", "Window Minimize/Maximize Animation"),
        t("Kapalı", "Disabled") if min_anim == "0" else t("Açık", "Enabled"),
        "ok" if min_anim == "0" else "warn",
        lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop\WindowMetrics", "MinAnimate", "0"))

    w_pkg = run_ps("(Get-AppxPackage *WebExperience*).Name")
    widgets_off = (w_pkg == "")

    def fix_widgets():
        run_ps("Get-AppxPackage *WebExperience* | Remove-AppxPackage -ErrorAction SilentlyContinue")

    add(c7, t("Görev Çubuğu Araçları (Widgets / WebView2)", "Taskbar Widgets (WebView2)"),
        t("Kaldırıldı / Kapalı", "Removed / Disabled") if widgets_off else t("Aktif", "Active"),
        "ok" if widgets_off else "warn", fix_widgets)

    menu_delay = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "MenuShowDelay", "400")
    add(c7, t("Menü Açılış Gecikmesi (MenuShowDelay)", "Menu Show Delay"),
        f"{menu_delay} ms", "ok" if int(menu_delay) <= 20 else "warn",
        lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "MenuShowDelay", "10"))

    drag_full = get_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "DragFullWindows", "1")
    add(c7, t("Pencere Sürüklerken İçerik Gösterimi", "Show Window Contents While Dragging"),
        t("Kapalı", "Disabled") if drag_full == "0" else t("Açık", "Enabled"),
        "ok" if drag_full == "0" else "warn",
        lambda: set_sz(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "DragFullWindows", "0"))

    # === 8. BACKGROUND, TELEMETRY & SECURITY ===
    c8 = UI["cat_bg"]
    bg_apps = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications", "GlobalUserDisabled", 0)
    add(c8, t("Arka Plan UWP/Mağaza Uygulamaları", "Background UWP/Store Apps"),
        t("Kapalı", "Disabled") if bg_apps == 1 else t("Açık", "Enabled"),
        "ok" if bg_apps == 1 else "warn",
        lambda: set_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications", "GlobalUserDisabled", 1))

    diag = get_service_start("DiagTrack")
    add(c8, t("Telemetri Hizmeti (DiagTrack)", "Connected User Experiences & Telemetry (DiagTrack)"),
        t("Devre Dışı", "Disabled") if diag == 4 else t("Aktif", "Active"),
        "ok" if diag == 4 else "warn", lambda: disable_service("DiagTrack"))

    wap = get_service_start("dmwappushservice")
    add(c8, t("WAP Push Mesaj Yönlendirme Hizmeti", "WAP Push Message Routing Service"),
        t("Devre Dışı", "Disabled") if wap == 4 else t("Aktif", "Active"),
        "ok" if wap == 4 else "warn", lambda: disable_service("dmwappushservice"))

    wer = get_service_start("WerSvc")
    add(c8, t("Windows Hata Raporlama Hizmeti (WerSvc)", "Windows Error Reporting Service (WerSvc)"),
        t("Devre Dışı", "Disabled") if wer == 4 else t("Aktif", "Active"),
        "ok" if wer == 4 else "warn", lambda: disable_service("WerSvc"))

    wsearch = get_service_start("WSearch")
    add(c8, t("Windows Arama Dizin Oluşturucu (WSearch)", "Windows Search Indexer (WSearch)"),
        t("Devre Dışı", "Disabled") if wsearch == 4 else t("Aktif (Arka plan disk yükü)", "Active (Background disk load)"),
        "ok" if wsearch == 4 else "warn", lambda: disable_service("WSearch"))

    tailored = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Privacy", "TailoredExperiencesWithDiagnosticDataEnabled", 1)
    ad_id = get_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", 1)

    def fix_privacy():
        set_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Privacy", "TailoredExperiencesWithDiagnosticDataEnabled", 0)
        set_dword(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", 0)

    add(c8, t("Reklam Kimliği ve Tanılama Önerileri", "Advertising ID & Tailored Experiences"),
        t("Kapalı", "Disabled") if (tailored == 0 and ad_id == 0) else t("Açık", "Enabled"),
        "ok" if (tailored == 0 and ad_id == 0) else "warn", fix_privacy)

    vbs = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\DeviceGuard", "EnableVirtualizationBasedSecurity", 0)
    hvci = get_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity", "Enabled", 0)
    vbs_on = (vbs == 1) or (hvci == 1)

    def fix_vbs():
        set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\DeviceGuard", "EnableVirtualizationBasedSecurity", 0)
        set_dword(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity", "Enabled", 0)

    add(c8, t("VBS / Bellek Bütünlüğü (FACEIT/Vanguard kullanıyorsan seçme!)", "VBS / Memory Integrity (Skip if playing FACEIT/Valorant!)"),
        t("Aktif (FPS düşürür)", "Active (Lowers FPS)") if vbs_on else t("Kapalı", "Disabled"),
        "warn" if vbs_on else "ok", fix_vbs)

    st_cnt = run_ps("(Get-CimInstance Win32_StartupCommand).Count")
    add(c8, t("Başlangıç Uygulamaları Sayısı", "Startup Applications Count"),
        f"{st_cnt or '?'} " + t("uygulama", "apps"), "info")

    return items


def parse_selection(raw, all_ids, fixable_ids):
    s = raw.strip().lower()
    if s in ("y", "yes", "evet", "all", "hepsi"):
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


def run_silent():
    if not os.path.exists(PROFILE_PATH):
        return
    try:
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            saved_ids = json.load(f).get("ids", [])
    except Exception:
        return
    items = collect_checks()
    item_map = {idx: it for idx, it in enumerate(items, 1)}
    for idx in saved_ids:
        it = item_map.get(idx)
        if it and it["fix"] is not None:
            try:
                it["fix"]()
            except Exception:
                pass


def main():
    if not is_admin():
        print(f"{RED}{UI['admin_err']}{RESET}")
        sys.exit(1)

    if "--silent" in sys.argv:
        run_silent()
        return

    print(f"\n{CYAN}{BOLD}{UI['title']}{RESET}")
    print(f"{DIM}{UI['scanning']}{RESET}")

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

    if not fixable_ids:
        print(f"{GREEN}{UI['no_fix']}{RESET}")
        return

    print(f"{BOLD}{UI['select_title']}{RESET}")
    print(f"{GREEN}{UI['opt_y']}{RESET}")
    print(f"{RED}{UI['opt_n']}{RESET}")
    print(f"{CYAN}{UI['opt_num']}{RESET}")
    print(f"{YELLOW}{UI['opt_r']}{RESET}\n")

    while True:
        raw = input(f"{BOLD}{UI['prompt']}{RESET}").strip()
        if raw.lower() == "r":
            remove_persistence()
            return
        selected, valid = parse_selection(raw, set(item_map.keys()), fixable_ids)
        if valid:
            break
        print(f"{RED}{UI['invalid']}{RESET}")

    if not selected:
        print(f"\n{YELLOW}{UI['cancelled']}{RESET}\n")
        return

    backup_registry()
    print(f"{CYAN}{UI['applying'].format(count=len(selected))}{RESET}")

    applied_ids = []
    for idx in selected:
        it = item_map[idx]
        if it["fix"] is None:
            print(f"  {YELLOW}[{idx}] {UI['not_fixable']} {it['name']}{RESET}")
            continue
        try:
            it["fix"]()
            applied_ids.append(idx)
            print(f"  {GREEN}[{idx}] {UI['applied']} {it['name']}{RESET}")
        except Exception as e:
            print(f"  {RED}[{idx}] {UI['err']} {it['name']} ({e}){RESET}")

    if applied_ids:
        setup_persistence(applied_ids)

    print(f"\n{GREEN}{BOLD}{UI['done']}{RESET}\n")


if __name__ == "__main__":
    main()
