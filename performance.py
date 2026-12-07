import csv
import ctypes
import datetime
import math
import os
import statistics
import time
from ctypes import wintypes


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _filetime_value(value):
    return (value.dwHighDateTime << 32) | value.dwLowDateTime


def _system_times():
    if os.name != "nt":
        raise OSError("System performance sampling is available only on Windows.")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    get_system_times = kernel32.GetSystemTimes
    get_system_times.argtypes = [
        ctypes.POINTER(wintypes.FILETIME),
        ctypes.POINTER(wintypes.FILETIME),
        ctypes.POINTER(wintypes.FILETIME),
    ]
    get_system_times.restype = wintypes.BOOL
    idle, kernel, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
    if not get_system_times(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        raise ctypes.WinError(ctypes.get_last_error())
    return _filetime_value(idle), _filetime_value(kernel), _filetime_value(user)


def _memory_status():
    if os.name != "nt":
        raise OSError("System performance sampling is available only on Windows.")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    status = _MemoryStatusEx()
    status.dwLength = ctypes.sizeof(status)
    get_memory_status = kernel32.GlobalMemoryStatusEx
    get_memory_status.argtypes = [ctypes.POINTER(_MemoryStatusEx)]
    get_memory_status.restype = wintypes.BOOL
    if not get_memory_status(ctypes.byref(status)):
        raise ctypes.WinError(ctypes.get_last_error())
    total_gb = status.ullTotalPhys / (1024 ** 3)
    available_gb = status.ullAvailPhys / (1024 ** 3)
    return {
        "memory_load_percent": float(status.dwMemoryLoad),
        "memory_used_gb": round(total_gb - available_gb, 2),
        "memory_total_gb": round(total_gb, 2),
    }


def capture_system_snapshot(duration_seconds=5, interval_seconds=0.25):
    if not 1 <= duration_seconds <= 60:
        raise ValueError("Sampling duration must be between 1 and 60 seconds.")
    if not 0.05 <= interval_seconds <= duration_seconds:
        raise ValueError("Sampling interval must be between 0.05 seconds and the duration.")

    start = _system_times()
    started_at = time.monotonic()
    while time.monotonic() - started_at < duration_seconds:
        remaining = duration_seconds - (time.monotonic() - started_at)
        time.sleep(min(interval_seconds, remaining))
    end = _system_times()

    idle_delta = end[0] - start[0]
    total_delta = (end[1] - start[1]) + (end[2] - start[2])
    if total_delta <= 0 or idle_delta < 0:
        raise RuntimeError("Windows returned invalid CPU time counters.")

    result = {
        "captured_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "cpu_usage_percent": round(max(0.0, min(100.0, 100.0 * (total_delta - idle_delta) / total_delta)), 1),
        "sample_seconds": round(time.monotonic() - started_at, 2),
    }
    result.update(_memory_status())
    return result


def summarize_presentmon_csv(path, application=None):
    frame_times = []
    matched_application = None
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames:
            raise ValueError("The CSV has no header row.")
        columns = {name.strip().lower(): name for name in reader.fieldnames if name}
        frame_column = next(
            (columns[name] for name in (
                "msbetweendisplaychange", "msbetweenpresents", "frametime_ms", "frametime"
            ) if name in columns),
            None,
        )
        if frame_column is None:
            raise ValueError("No supported frame-time column was found in the CSV.")
        app_column = columns.get("application")
        requested_app = os.path.basename(application).casefold() if application else None
        if requested_app and not app_column:
            raise ValueError("The CSV has no Application column for filtering the selected game.")
        for row in reader:
            if app_column:
                row_application = (row.get(app_column) or "").strip()
                if requested_app and os.path.basename(row_application).casefold() != requested_app:
                    continue
                if row_application:
                    matched_application = row_application
            try:
                value = float(row.get(frame_column, ""))
            except (TypeError, ValueError):
                continue
            if math.isfinite(value) and value > 0:
                frame_times.append(value)

    if not frame_times:
        raise ValueError("No valid frame-time samples matched the selected application.")

    ordered = sorted(frame_times)
    average_frame_time = statistics.fmean(frame_times)
    percentile_index = min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1)
    return {
        "application": matched_application or application or "",
        "sample_count": len(frame_times),
        "average_fps": round(1000.0 / average_frame_time, 2),
        "average_frame_time_ms": round(average_frame_time, 3),
        "p95_frame_time_ms": round(ordered[percentile_index], 3),
        "source_file": os.path.basename(path),
    }


def compare_snapshots(before, after):
    comparison = {}
    for metric, label in (
        ("average_fps", "fps"),
        ("average_frame_time_ms", "frame_time_ms"),
        ("p95_frame_time_ms", "p95_frame_time_ms"),
        ("cpu_usage_percent", "cpu_usage_percent"),
        ("memory_load_percent", "memory_load_percent"),
    ):
        if metric not in before or metric not in after:
            continue
        baseline = float(before[metric])
        current = float(after[metric])
        comparison[label] = {
            "before": baseline,
            "after": current,
            "delta": round(current - baseline, 3),
            "delta_percent": round((current - baseline) * 100.0 / baseline, 2) if baseline else None,
        }
    return comparison
