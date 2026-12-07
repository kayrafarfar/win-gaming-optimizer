# Windows & Gaming Performance Optimizer v1.0.0

[Türkçe Dokümantasyon (README.tr.md)](README.tr.md)

**Application version: 1.0.0**

A zero-dependency Windows desktop app and CLI that audits **61 Windows 10/11 performance, latency, network, and gaming settings**. An audit check is not necessarily an optimization: only rows marked selectable have an available reversible change, and that count varies with the detected system state. The app detects basic hardware details, reports settings with uncertain or hardware-dependent effects without changing them, and supports profiles, selective application, and rollback of reversible registry changes.

## Features

- **Zero External Dependencies:** Uses only the Python standard library (`ctypes`, `winreg`, `subprocess`, `json`, `re`).
- **Auto Language Detection:** Automatically runs in **English** or **Turkish** based on your Windows UI language, or force a language with `--lang en` / `--lang tr`.
- **61 Audit Checks Across 8 Categories:** These are diagnostic checks; only the currently applicable, explicitly selected rows are changeable. The number of actionable changes is smaller and varies by system.
  1. **Display & GPU:** MUX/dGPU status, refresh rates, HAGS, combined Windowed Game / VRR preferences, MPO status, High-Performance GPU app assignments, Chrome Hardware Acceleration, TEMP and shader-cache size (measurement only; no files are removed).
  2. **Power & CPU Management:** Power plan check, Min/Max Processor State, Core Parking, Turbo Boost mode, Cooling Policy, USB Selective Suspend, `Win32PrioritySeparation`, Power Throttling, System Responsiveness.
  3. **Gaming & Multimedia Priority:** Background GameDVR, Xbox Game Bar capture overlay, Fullscreen Optimizations policy, MMCSS GPU/CPU/SFIO priorities.
  4. **Mouse, Keyboard & Input Latency:** Mouse acceleration state, Mouse & Keyboard data queue sizes, Sticky/Filter/Toggle Keys hotkeys, Global Timer Resolution request status (`0.5ms/1ms`), Dynamic Tick boot configuration.
  5. **Network & Online Latency:** Nagle-related registry values (`TcpAckFrequency` / `TCPNoDelay`), `NetworkThrottlingIndex`, Delivery Optimization P2P mode, Wi-Fi power-saving mode, Negative DNS Cache TTL, Energy-Efficient Ethernet (EEE).
  6. **Storage, Memory & File System:** `SysMain` (Superfetch), NTFS Last Access timestamp, NTFS 8.3 short names, NTFS memory pool, Fast Startup, Storage Sense, Hibernation (`hiberfil.sys`) status.
  7. **Desktop & Visual Effects:** Transparency effects, Best Performance visual mode, Minimize/Maximize animations, Taskbar Widgets (WebView2), Menu Show Delay, Drag Full Windows.
  8. **Background Apps, Telemetry & Security:** Background UWP app setting, `DiagTrack`, `dmwappushservice`, `WerSvc`, `WSearch` startup type and current service state, Advertising ID, VBS / Memory Integrity (with anti-cheat warning for FACEIT/Valorant).
- **Hardware-aware reporting:** Shows CPU, GPU, RAM, Windows version, and searches Steam library folders for the CS2 executable.
- **Locale-independent power checks:** Reads active power-plan GUIDs and AC values through the Windows Power Profile API instead of parsing localized `powercfg` output. Registry read errors, missing values, and actual values are reported separately.
- **Reversible changes:** Saves exact prior registry values in `%LOCALAPPDATA%\WinOptimizer\changes.json`. Undo checks that the current value still matches the optimizer's applied value before restoring it.
- **Service reporting:** Shows startup type separately from current runtime state; unavailable service queries remain unknown.
- **Cache reporting:** TEMP and shader-cache entries report directory size only. They do not delete or clean files.
- **No forced startup behavior:** The tool does not create an elevated scheduled task or silently reapply settings after sign-in. The launcher no longer requests administrator access.
- **Conservative defaults:** Power limits, core parking, USB suspend, MMCSS, Nagle/TCP, DNS, timer, security, service, and file-system changes are informational only because their benefits are workload-dependent, uncertain, or potentially disruptive.
- **Profiles:** Default, Balanced, Gaming, Competitive Gaming, and CS2 preselect documented reversible settings. Nothing is changed until you click Apply; profiles do not force timer, network, CPU, or security tweaks.
- **Performance comparison:** Captures system CPU and memory load before/after. Import PresentMon or CapFrameX CSV files to compare average FPS and average/P95 frame time; the app never invents or estimates frame data.
- **Modern GUI and CLI:** `run.bat` launches the GUI; `run.bat cli` or `python win_optimizer.py` opens the command-line scanner.
- **Optional single-file EXE:** Install the build dependency and run `build_exe.bat` to create `dist\WinGamingOptimizer.exe`.
- **Version metadata:** Version `1.0.0` is shown in the GUI and CLI and embedded in the EXE's Windows file properties.
- **GPU guidance:** See [profiles/GPU_Ayarlari_Rehberi.md](profiles/GPU_Ayarlari_Rehberi.md) for per-game laptop GPU advice. Driver settings are not changed automatically.

## Quick Start

1. **GUI:** Double-click `run.bat`.
2. **CLI:** Run:
   ```bash
   python win_optimizer.py
   ```
3. **Optional EXE build:** Install `requirements-build.txt`, then run `build_exe.bat` on Windows.

### Profiles

- **Default:** No changes selected.
- **Balanced:** Selects background GameDVR recording disablement.
- **Gaming:** Selects the combined optional Windowed Game / VRR preference, detected CS2 high-performance GPU preference, and background capture disablement.
- **Competitive Gaming:** Selects CS2 high-performance GPU preference and capture disablement; it avoids unverified network and timer tweaks.
- **CS2:** Selects only the detected CS2 high-performance GPU preference.

These are convenience presets, not promises of higher FPS. Windowed Game / VRR effects depend on the GPU, display, driver, and game; the two flags share one registry value and are applied together only after explicit selection. Review the selected rows and apply them explicitly.

### Performance comparison

Capture a 5-second system sample before and after applying a profile. For FPS and frame-time comparison, import matching PresentMon/CapFrameX CSV captures for both runs; the CSV must include an `Application` column and a supported frame-time column such as `MsBetweenDisplayChange` or `MsBetweenPresents`. Use the same game, scene, settings, and capture duration for a meaningful comparison.

### Interactive Selection Commands

After scanning, enter one of the following:
- `s` — Apply all currently available reversible settings.
- `n` — Exit without making any changes.
- `3, 6, 17-20` — Apply **only** the specified item numbers or ranges.
- `u` — Review and undo one or all previous optimizer changes.

### CLI Flags

```bash
python win_optimizer.py --lang en   # Force English UI
python win_optimizer.py --lang tr   # Force Turkish UI
python win_optimizer.py --version   # Print application version
```

## Notes & Safety

- **Startup behavior:** Settings are never applied automatically at sign-in; changes require explicit user selection.
- **Undo scope:** Rollback covers allowlisted registry values changed through this tool. It does not reverse deleted files or packages, or changes made by another application after optimization.
- **Safety:** Keep VBS / Memory Integrity enabled unless you have a separate, well-understood reason to change it; anti-cheat compatibility can depend on these protections.
- **Benchmark interpretation:** CPU and memory samples describe whole-system load, not game-specific performance. FPS/frame-time results come only from the imported capture files.

## License

MIT License — see [LICENSE](LICENSE) for details.
