# Windows & Gaming Performance Optimizer

[Türkçe Dokümantasyon (README.tr.md)](README.tr.md)

A lightweight, zero-dependency, single-file Python CLI utility that audits **61 Windows 10/11 performance, latency, network, and gaming settings**, lets you apply fixes all at once or selectively by item number, automatically creates a Registry backup, and preserves your chosen tweaks across reboots.

## Features

- **Zero External Dependencies:** Uses only the Python standard library (`ctypes`, `winreg`, `subprocess`, `json`, `re`).
- **Auto Language Detection:** Automatically runs in **English** or **Turkish** based on your Windows UI language, or force a language with `--lang en` / `--lang tr`.
- **61 Audited Tweaks Across 8 Categories:**
  1. **Display & GPU:** MUX/dGPU status, Refresh Rate, HAGS, Windowed Game Optimizations, VRR Optimization, MPO stutter fix, High-Performance GPU app assignments, Chrome Hardware Acceleration, TEMP & Shader Cache cleanup.
  2. **Power & CPU Management:** Power plan check, Min/Max Processor State, Core Parking, Turbo Boost mode, Cooling Policy, USB Selective Suspend, `Win32PrioritySeparation`, Power Throttling, System Responsiveness.
  3. **Gaming & Multimedia Priority:** Background GameDVR, Xbox Game Bar capture overlay, Fullscreen Optimizations policy, MMCSS GPU/CPU/SFIO priorities.
  4. **Mouse, Keyboard & Input Latency:** 1:1 Raw Mouse input (disables pointer acceleration), Mouse & Keyboard data queue sizes, Sticky/Filter/Toggle Keys hotkeys, Global Timer Resolution (`0.5ms/1ms`), Dynamic Tick disable.
  5. **Network & Online Latency:** Nagle's Algorithm (`TcpAckFrequency` / `TCPNoDelay`), `NetworkThrottlingIndex`, Delivery Optimization P2P disable, Wi-Fi power saving disable, Negative DNS Cache TTL, Energy-Efficient Ethernet (EEE).
  6. **Storage, Memory & File System:** `SysMain` (Superfetch), NTFS Last Access timestamp, NTFS 8.3 short names, NTFS memory pool, Fast Startup, Storage Sense, Hibernation (`hiberfil.sys`).
  7. **Desktop & Visual Effects:** Transparency effects, Best Performance visual mode, Minimize/Maximize animations, Taskbar Widgets (WebView2), Menu Show Delay, Drag Full Windows.
  8. **Background Apps, Telemetry & Security:** Background UWP apps, `DiagTrack`, `dmwappushservice`, `WerSvc`, `WSearch`, Advertising ID, VBS / Memory Integrity (with anti-cheat warning for FACEIT/Valorant).
- **Safe & Persistent:** Exports a `.reg` backup to your Desktop before making changes and registers a silent logon task (`WinOptimizer_Persist`) so OEM control centers cannot reset your applied tweaks.

## Quick Start

1. **Option A (One-Click Launcher):** Double-click `run.bat` — it automatically requests Administrator privileges and launches the scanner.
2. **Option B (Terminal):** Open Command Prompt or PowerShell **as Administrator** and run:
   ```bash
   python win_optimizer.py
   ```

### Interactive Selection Commands

After scanning, enter one of the following:
- `y` — Apply **all** fixable `[!]` optimizations and enable boot persistence.
- `n` — Exit without making any changes.
- `3-6-17` or `3, 6, 17-20` — Apply **only** the specified item numbers or ranges.
- `r` — Remove the startup persistence task (`WinOptimizer_Persist`).

### CLI Flags

```bash
python win_optimizer.py --lang en   # Force English UI
python win_optimizer.py --lang tr   # Force Turkish UI
python win_optimizer.py --silent    # Re-apply saved profile silently (used by Scheduled Task)
```

## Notes & Safety

- **Anti-Cheat Compatibility:** If you play games requiring kernel-level anti-cheat with HVCI enabled (such as **FACEIT** or **Valorant**), skip the VBS / Memory Integrity tweak or keep Memory Integrity enabled in Windows Security.
- **Restore Changes:** Double-click the `WinOptimizer_Backup_YYYYMMDD_HHMMSS.reg` file saved on your Desktop to restore user registry settings, and run the script with `r` to remove startup persistence.

## License

MIT License — see [LICENSE](LICENSE) for details.
