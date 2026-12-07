import json
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import performance
import win_optimizer


IS_TURKISH = win_optimizer.LANG == "tr"
PROFILE_OPTIONS = [
    ("default", "Varsayılan" if IS_TURKISH else "Default"),
    ("balanced", "Dengeli" if IS_TURKISH else "Balanced"),
    ("gaming", "Oyun" if IS_TURKISH else "Gaming"),
    ("competitive", "Rekabetçi Oyun" if IS_TURKISH else "Competitive Gaming"),
    ("cs2", "CS2" if IS_TURKISH else "CS2"),
]
PROFILE_DESCRIPTIONS = {
    "default": "Hiçbir değişiklik seçmez." if IS_TURKISH else "Selects no changes.",
    "balanced": "Yalnızca arka plan GameDVR kaydını kapatmayı seçer." if IS_TURKISH
    else "Selects only background GameDVR recording disablement.",
    "gaming": "İsteğe bağlı pencere/VRR tercihini, algılanan CS2 GPU tercihini ve yakalama ayarlarını seçer; performans artışı garanti değildir." if IS_TURKISH
    else "Selects optional windowed/VRR preferences, the detected CS2 GPU preference, and capture settings; performance gains are not guaranteed.",
    "competitive": "CS2 GPU tercihi ve arka plan yakalama kapatma seçeneklerini seçer; ağ/zamanlayıcı hilesi uygulamaz." if IS_TURKISH
    else "Selects the CS2 GPU preference and capture disablement; applies no network or timer tweaks.",
    "cs2": "Yalnızca CS2 için harici GPU tercihini seçer." if IS_TURKISH
    else "Selects only the discrete-GPU preference for CS2.",
}
PERFORMANCE_DIR = os.path.join(win_optimizer.APP_DATA_DIR, "performance")


def _text(english, turkish):
    return turkish if IS_TURKISH else english


class OptimizerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{_text('Windows Gaming Optimizer', 'Windows Oyun Optimizasyonu')} v{win_optimizer.APP_VERSION}")
        self.geometry("1080x760")
        self.minsize(900, 640)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.configure(bg="#0b1220")

        self.items = []
        self.hardware = {}
        self.job_queue = queue.Queue()
        self.busy = False
        self.performance_before = {}
        self.performance_after = {}

        self._configure_style()
        self._build_header()
        self._build_tabs()
        self._load_saved_performance()
        self.refresh_scan()
        self.after(100, self._poll_jobs)

    def _on_close(self):
        if self.busy:
            messagebox.showwarning(
                _text("Operation in progress", "İşlem sürüyor"),
                _text(
                    "Wait for the current operation to finish before closing.",
                    "Kapatmadan önce devam eden işlemin bitmesini bekleyin.",
                ),
            )
            return
        self.destroy()

    def _configure_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background="#111b2e", foreground="#e6edf7", font=("Segoe UI", 10))
        style.configure("TFrame", background="#0b1220")
        style.configure("Card.TFrame", background="#111b2e")
        style.configure("TLabel", background="#0b1220", foreground="#e6edf7")
        style.configure("Card.TLabel", background="#111b2e", foreground="#e6edf7")
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 21), foreground="#ffffff")
        style.configure("Subtitle.TLabel", foreground="#9fb0c9")
        style.configure("TButton", padding=(12, 8), background="#243450", foreground="#f2f6fc")
        style.map("TButton", background=[("active", "#304666"), ("disabled", "#1a2639")])
        style.configure("Accent.TButton", background="#3478f6", foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#4b8cff")])
        style.configure("TCombobox", fieldbackground="#17243a", background="#17243a", foreground="#ffffff")
        style.map("TCombobox", fieldbackground=[("readonly", "#17243a")], foreground=[("readonly", "#ffffff")])
        style.configure("TNotebook", background="#0b1220", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(16, 9), background="#162238", foreground="#c9d6e8")
        style.map("TNotebook.Tab", background=[("selected", "#223453")], foreground=[("selected", "#ffffff")])
        style.configure(
            "Treeview",
            background="#101a2b",
            fieldbackground="#101a2b",
            foreground="#e6edf7",
            rowheight=29,
            borderwidth=0,
        )
        style.configure("Treeview.Heading", background="#1c2a42", foreground="#dce8f8", padding=8)
        style.map("Treeview", background=[("selected", "#24477d")])

    def _build_header(self):
        header = ttk.Frame(self, padding=(24, 18, 24, 12))
        header.pack(fill="x")
        ttk.Label(
            header,
            text=f"{_text('Gaming Optimizer', 'Oyun Optimizasyonu')} v{win_optimizer.APP_VERSION}",
            style="Title.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            header,
            text=_text(
                "Hardware-aware, reversible settings. No forced startup tasks or security-disabling tweaks.",
                "Donanıma duyarlı ve geri alınabilir ayarlar. Zorunlu başlangıç görevi veya güvenlik kapatma yok.",
            ),
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(3, 10))
        self.hardware_label = ttk.Label(header, text=_text("Detecting hardware...", "Donanım algılanıyor..."), style="Subtitle.TLabel")
        self.hardware_label.pack(anchor="w")
        self.status_label = ttk.Label(header, text=_text("Ready", "Hazır"), style="Subtitle.TLabel")
        self.status_label.pack(anchor="e")

    def _build_tabs(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.overview_tab = ttk.Frame(self.notebook, padding=16)
        self.performance_tab = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(self.overview_tab, text=_text("Optimizer", "Optimizasyon"))
        self.notebook.add(self.performance_tab, text=_text("Performance comparison", "Performans karşılaştırması"))
        self._build_overview_tab()
        self._build_performance_tab()

    def _build_overview_tab(self):
        profile_card = ttk.Frame(self.overview_tab, style="Card.TFrame", padding=16)
        profile_card.pack(fill="x", pady=(0, 12))
        ttk.Label(profile_card, text=_text("Optimization profile", "Optimizasyon profili"),
                  style="Card.TLabel").grid(row=0, column=0, sticky="w")
        self.profile_var = tk.StringVar(value=PROFILE_OPTIONS[0][1])
        self.profile_combo = ttk.Combobox(
            profile_card,
            textvariable=self.profile_var,
            values=[label for _, label in PROFILE_OPTIONS],
            state="readonly",
            width=28,
        )
        self.profile_combo.grid(row=0, column=1, padx=(14, 0), sticky="w")
        self.profile_combo.bind("<<ComboboxSelected>>", self._profile_changed)
        self.profile_description = ttk.Label(
            profile_card, text=PROFILE_DESCRIPTIONS["default"], style="Card.TLabel"
        )
        self.profile_description.grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Label(
            profile_card,
            text=_text(
                "Profiles only preselect listed reversible settings; nothing changes until Apply is clicked.",
                "Profiller yalnızca geri alınabilir ayarları seçer; Uygula'ya basılmadan değişiklik yapılmaz.",
            ),
            style="Card.TLabel",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(5, 0))
        self.settings_help = ttk.Label(
            profile_card,
            text="",
            style="Card.TLabel",
            wraplength=1000,
            justify="left",
        )
        self.settings_help.grid(row=3, column=0, columnspan=2, sticky="w", pady=(5, 0))

        settings_card = ttk.Frame(self.overview_tab, style="Card.TFrame", padding=12)
        settings_card.pack(fill="both", expand=True, pady=(0, 12))
        ttk.Label(settings_card, text=_text("Audited settings", "Taranan ayarlar"),
                  style="Card.TLabel").pack(anchor="w", padx=4, pady=(0, 8))
        columns = ("category", "setting", "status", "state")
        self.settings_tree = ttk.Treeview(settings_card, columns=columns, show="headings", selectmode="extended")
        self.settings_tree.heading("category", text=_text("Category", "Kategori"))
        self.settings_tree.heading("setting", text=_text("Setting", "Ayar"))
        self.settings_tree.heading("status", text=_text("Current state", "Mevcut durum"))
        self.settings_tree.heading("state", text=_text("Action", "İşlem"))
        self.settings_tree.column("category", width=190, stretch=False)
        self.settings_tree.column("setting", width=360)
        self.settings_tree.column("status", width=240)
        self.settings_tree.column("state", width=150, stretch=False)
        scrollbar = ttk.Scrollbar(settings_card, orient="vertical", command=self.settings_tree.yview)
        self.settings_tree.configure(yscrollcommand=scrollbar.set)
        self.settings_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.settings_tree.bind("<<TreeviewSelect>>", self._selection_changed)

        action_row = ttk.Frame(self.overview_tab)
        action_row.pack(fill="x", pady=(0, 12))
        self.refresh_button = ttk.Button(action_row, text=_text("Refresh scan", "Taramayı yenile"), command=self.refresh_scan)
        self.refresh_button.pack(side="left")
        self.apply_button = ttk.Button(
            action_row, text=_text("Apply selected", "Seçileni uygula"), style="Accent.TButton",
            command=self.apply_selected,
        )
        self.apply_button.pack(side="left", padx=8)
        ttk.Label(
            action_row,
            text=_text("Only the current Windows user’s reversible settings are changed.", "Yalnızca mevcut kullanıcının geri alınabilir ayarları değiştirilir."),
            style="Subtitle.TLabel",
        ).pack(side="right")

        history_card = ttk.Frame(self.overview_tab, style="Card.TFrame", padding=12)
        history_card.pack(fill="x")
        ttk.Label(history_card, text=_text("Undo history", "Geri alma geçmişi"),
                  style="Card.TLabel").pack(anchor="w", padx=4, pady=(0, 6))
        self.history_list = tk.Listbox(
            history_card, height=4, selectmode="extended",
            bg="#101a2b", fg="#e6edf7", selectbackground="#24477d",
            relief="flat", highlightthickness=0, font=("Segoe UI", 9),
        )
        self.history_list.pack(side="left", fill="x", expand=True)
        history_actions = ttk.Frame(history_card, style="Card.TFrame")
        history_actions.pack(side="right", padx=(10, 0), fill="y")
        self.recovery_button = ttk.Button(
            history_actions,
            text=_text("Recover interrupted", "Yarım kalanı kurtar"),
            command=self.recover_interrupted,
            state="disabled",
        )
        self.recovery_button.pack(fill="x", pady=(0, 6))
        ttk.Button(history_actions, text=_text("Undo selected", "Seçileni geri al"),
                   command=self.undo_selected).pack(fill="x", pady=(0, 6))
        ttk.Button(history_actions, text=_text("Undo all", "Tümünü geri al"),
                   command=self.undo_all).pack(fill="x")

    def _build_performance_tab(self):
        ttk.Label(
            self.performance_tab,
            text=_text(
                "Capture comparable system samples before and after a profile. Import PresentMon/CapFrameX CSV files for FPS and frame-time metrics.",
                "Bir profilden önce ve sonra karşılaştırılabilir sistem örnekleri alın. FPS ve frametime için PresentMon/CapFrameX CSV dosyalarını içe aktarın.",
            ),
            style="Subtitle.TLabel",
            wraplength=900,
        ).pack(anchor="w", pady=(0, 14))

        capture_card = ttk.Frame(self.performance_tab, style="Card.TFrame", padding=16)
        capture_card.pack(fill="x", pady=(0, 12))
        ttk.Label(capture_card, text=_text("System metrics | 5-second sample", "Sistem ölçümleri | 5 saniyelik örnek"),
                  style="Card.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        ttk.Button(capture_card, text=_text("Capture baseline", "Önce ölç"),
                   command=lambda: self.capture_system("before")).grid(row=1, column=0, sticky="w")
        ttk.Button(capture_card, text=_text("Capture after", "Sonra ölç"),
                   command=lambda: self.capture_system("after")).grid(row=1, column=1, sticky="w", padx=8)
        self.system_metrics_label = ttk.Label(capture_card, text="", style="Card.TLabel")
        self.system_metrics_label.grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 0))

        frame_card = ttk.Frame(self.performance_tab, style="Card.TFrame", padding=16)
        frame_card.pack(fill="x", pady=(0, 12))
        ttk.Label(frame_card, text=_text("Game frame metrics | import CSV", "Oyun kare ölçümleri | CSV içe aktar"),
                  style="Card.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        ttk.Label(frame_card, text=_text("Application", "Uygulama"), style="Card.TLabel").grid(row=1, column=0, sticky="w")
        self.application_var = tk.StringVar(value="cs2.exe")
        ttk.Entry(frame_card, textvariable=self.application_var, width=22).grid(row=1, column=1, sticky="w", padx=8)
        ttk.Button(frame_card, text=_text("Import baseline CSV", "Önce CSV içe aktar"),
                   command=lambda: self.import_frame_csv("before")).grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Button(frame_card, text=_text("Import after CSV", "Sonra CSV içe aktar"),
                   command=lambda: self.import_frame_csv("after")).grid(row=2, column=1, sticky="w", pady=(10, 0))
        self.frame_metrics_label = ttk.Label(frame_card, text="", style="Card.TLabel")
        self.frame_metrics_label.grid(row=3, column=0, columnspan=3, sticky="w", pady=(10, 0))

        compare_card = ttk.Frame(self.performance_tab, style="Card.TFrame", padding=16)
        compare_card.pack(fill="both", expand=True)
        ttk.Label(compare_card, text=_text("Before / after", "Önce / sonra"),
                  style="Card.TLabel").pack(anchor="w")
        self.comparison_text = tk.Text(
            compare_card, height=8, wrap="word", bg="#101a2b", fg="#e6edf7",
            insertbackground="#ffffff", relief="flat", padx=10, pady=10,
        )
        self.comparison_text.pack(fill="both", expand=True, pady=(8, 0))
        self.comparison_text.configure(state="disabled")
        self._render_performance()

    def _start_worker(self, operation, function):
        if self.busy:
            return
        self.busy = True
        if hasattr(self, "recovery_button"):
            self.recovery_button.configure(state="disabled")
        self.status_label.configure(text=_text("Working...", "İşleniyor..."))

        def run():
            try:
                self.job_queue.put((operation, function(), None))
            except Exception as exc:
                self.job_queue.put((operation, None, str(exc)))

        threading.Thread(target=run, daemon=True).start()

    def _poll_jobs(self):
        try:
            while True:
                operation, result, error = self.job_queue.get_nowait()
                self.busy = False
                self._update_recovery_button()
                if error:
                    self.status_label.configure(text=_text("Action failed", "İşlem başarısız"))
                    messagebox.showerror(_text("Operation failed", "İşlem başarısız"), error)
                    continue
                self._handle_result(operation, result)
        except queue.Empty:
            pass
        self.after(100, self._poll_jobs)

    def _handle_result(self, operation, result):
        self.status_label.configure(text=_text("Ready", "Hazır"))
        if operation == "scan":
            self.hardware, self.items = result
            if self.hardware.get("error"):
                self.hardware_label.configure(
                    text=f"{_text('System information unavailable', 'Sistem bilgisi alınamadı')}: {self.hardware['error']}"
                )
            else:
                hardware_text = "  |  ".join(
                    str(self.hardware.get(key) or _text("Unknown", "Bilinmiyor")) for key in ("CPU", "GPU")
                )
                memory = self.hardware.get("RAM_GB")
                windows = self.hardware.get("Windows") or _text("Unknown", "Bilinmiyor")
                build = self.hardware.get("Build") or _text("Unknown", "Bilinmiyor")
                self.hardware_label.configure(
                    text=f"{hardware_text}  |  {memory or _text('Unknown', 'Bilinmiyor')} GB RAM  |  {windows} (build {build})"
                )
            self._render_settings()
            self.refresh_history()
        elif operation == "apply":
            self.refresh_scan()
            lines = [result_item["message"] for result_item in result]
            messagebox.showinfo(_text("Apply results", "Uygulama sonucu"), "\n".join(lines) or _text("No settings selected.", "Ayar seçilmedi."))
        elif operation in ("undo", "recover"):
            self.refresh_history()
            self.refresh_scan()
            title = _text("Recovery results", "Kurtarma sonucu") if operation == "recover" else _text("Undo results", "Geri alma sonucu")
            empty = _text("No interrupted changes were recovered.", "Yarım kalmış değişiklik kurtarılmadı.") if operation == "recover" else _text("No changes restored.", "Değişiklik geri alınmadı.")
            messagebox.showinfo(title, "\n".join(item["message"] for item in result) or empty)
        elif operation in ("before", "after"):
            data = getattr(self, f"performance_{operation}")
            data["system"] = result
            self._save_performance(operation, data)
            self._render_performance()

    def refresh_scan(self):
        self._start_worker(
            "scan",
            lambda: (win_optimizer.detect_hardware_info(), win_optimizer.collect_checks()),
        )

    def _render_settings(self):
        self.settings_tree.delete(*self.settings_tree.get_children())
        for index, item in enumerate(self.items, 1):
            actionable = item["state"] == "warn" and item["fix"] is not None
            action_text = _text("Selectable", "Seçilebilir") if actionable else _text("Info only", "Bilgi")
            self.settings_tree.insert(
                "", "end", iid=str(index),
                values=(item["cat"], item["name"], item["status"], action_text),
                tags=("actionable" if actionable else "informational",),
            )
        self.settings_tree.tag_configure("actionable", foreground="#f8d46a")
        self.settings_tree.tag_configure("informational", foreground="#9fb0c9")
        self._profile_changed()

    def _profile_key(self):
        label = self.profile_var.get()
        return next((key for key, name in PROFILE_OPTIONS if name == label), "default")

    def _profile_changed(self, _event=None):
        profile = self._profile_key()
        self.profile_description.configure(text=PROFILE_DESCRIPTIONS[profile])
        selected = {str(index) for index in win_optimizer.get_profile_selection(self.items, profile)}
        self.settings_tree.selection_remove(self.settings_tree.selection())
        if selected:
            self.settings_tree.selection_set(*selected)
        self._selection_changed()

    def _selection_changed(self, _event=None):
        fixable = {
            str(index) for index, item in enumerate(self.items, 1)
            if item["state"] == "warn" and item["fix"] is not None
        }
        selected = set(self.settings_tree.selection()) & fixable
        state = "normal" if selected and not self.busy else "disabled"
        self.apply_button.configure(state=state)
        descriptions = [
            self.items[int(index) - 1].get("description")
            for index in self.settings_tree.selection()
            if index.isdigit() and self.items[int(index) - 1].get("description")
        ]
        self.settings_help.configure(text="\n".join(descriptions))

    def apply_selected(self):
        selected = {
            int(item_id) for item_id in self.settings_tree.selection()
            if item_id.isdigit()
        }
        selected = {
            index for index in selected
            if self.items[index - 1]["state"] == "warn" and self.items[index - 1]["fix"] is not None
        }
        if not selected:
            messagebox.showinfo(_text("Nothing selected", "Seçim yok"), _text("Select at least one actionable setting.", "En az bir uygulanabilir ayar seçin."))
            return
        if not self.busy:
            self._start_worker("apply", lambda: win_optimizer.apply_selected(self.items, selected))

    def refresh_history(self):
        self.history_list.delete(0, "end")
        try:
            entries = win_optimizer.get_undo_entries()
            self.undo_entries = entries
            recovery_needed = False
            for entry in entries:
                status = (
                    _text(" | Recovery needed", " | Kurtarma gerekli")
                    if entry["status"] in ("in_progress", "needs_recovery") else ""
                )
                recovery_needed = recovery_needed or bool(status)
                self.history_list.insert(
                    "end",
                    f"#{entry['display_id']} | {entry['name']} | {entry['created_at']} | "
                    f"{entry['value_count']} value(s){status}",
                )
            self.recovery_button.configure(
                state="normal" if recovery_needed and not self.busy else "disabled"
            )
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self.undo_entries = []
            self.history_list.insert("end", f"{_text('Undo history unavailable', 'Geri alma geçmişi okunamadı')}: {exc}")
            self.recovery_button.configure(state="disabled")

    def _update_recovery_button(self):
        recovery_needed = any(
            entry.get("status") in ("in_progress", "needs_recovery")
            for entry in getattr(self, "undo_entries", [])
        )
        if hasattr(self, "recovery_button"):
            self.recovery_button.configure(
                state="normal" if recovery_needed and not self.busy else "disabled"
            )

    def recover_interrupted(self):
        interrupted = [
            entry for entry in self.undo_entries
            if entry.get("status") in ("in_progress", "needs_recovery")
        ]
        if not interrupted:
            return
        confirmed = messagebox.askyesno(
            _text("Recover interrupted changes", "Yarım kalan değişiklikleri kurtar"),
            _text(
                "Attempt to restore only interrupted changes. Current registry values are checked first; values changed since the operation will be left untouched.",
                "Yalnızca yarım kalan değişiklikler geri alınmaya çalışılacak. Önce mevcut kayıt defteri değerleri kontrol edilir; işlemden sonra değişen değerlere dokunulmaz.",
            ),
        )
        if confirmed:
            self._start_worker(
                "recover",
                lambda: win_optimizer.recover_interrupted_changes(interactive=False),
            )

    def undo_selected(self):
        selected = self.history_list.curselection()
        if not selected:
            messagebox.showinfo(_text("Nothing selected", "Seçim yok"), _text("Select one or more history entries.", "Geri alma geçmişinden bir veya daha fazla kayıt seçin."))
            return
        ids = {self.undo_entries[index]["id"] for index in selected}
        self._start_worker("undo", lambda: win_optimizer.rollback_history(ids, interactive=False))

    def undo_all(self):
        if not self.undo_entries:
            return
        ids = {entry["id"] for entry in self.undo_entries}
        self._start_worker("undo", lambda: win_optimizer.rollback_history(ids, interactive=False))

    def capture_system(self, which):
        self._start_worker(which, lambda: performance.capture_system_snapshot(5))

    def import_frame_csv(self, which):
        path = filedialog.askopenfilename(
            title=_text("Select PresentMon/CapFrameX CSV", "PresentMon/CapFrameX CSV seçin"),
            filetypes=[("CSV", "*.csv"), (_text("All files", "Tüm dosyalar"), "*.*")],
        )
        if not path:
            return
        try:
            metrics = performance.summarize_presentmon_csv(path, self.application_var.get().strip() or None)
            data = getattr(self, f"performance_{which}")
            data["frames"] = metrics
            self._save_performance(which, data)
            self._render_performance()
        except (OSError, ValueError) as exc:
            messagebox.showerror(_text("CSV import failed", "CSV içe aktarılamadı"), str(exc))

    def _load_saved_performance(self):
        for which in ("before", "after"):
            path = os.path.join(PERFORMANCE_DIR, f"{which}.json")
            try:
                with open(path, "r", encoding="utf-8") as file:
                    data = json.load(file)
                if isinstance(data, dict) and "system" not in data and "frames" not in data:
                    data = {
                        "system": data if "cpu_usage_percent" in data else {},
                        "frames": data if "average_fps" in data else {},
                    }
                setattr(self, f"performance_{which}", data if isinstance(data, dict) else {"system": {}, "frames": {}})
            except (OSError, ValueError):
                setattr(self, f"performance_{which}", {"system": {}, "frames": {}})
        self._render_performance()

    def _save_performance(self, which, data):
        os.makedirs(PERFORMANCE_DIR, exist_ok=True)
        path = os.path.join(PERFORMANCE_DIR, f"{which}.json")
        temp_path = path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        os.replace(temp_path, path)

    def _render_performance(self):
        system_lines = []
        frame_lines = []
        for which, label in (("before", _text("Before", "Önce")), ("after", _text("After", "Sonra"))):
            data = getattr(self, f"performance_{which}", {})
            system = data.get("system", {})
            frames = data.get("frames", {})
            if "cpu_usage_percent" in system:
                system_lines.append(
                    f"{label}: CPU {system['cpu_usage_percent']}% | RAM "
                    f"{system['memory_used_gb']}/{system['memory_total_gb']} GB"
                )
            if "average_fps" in frames:
                frame_lines.append(
                    f"{label}: {frames['average_fps']} FPS | avg {frames['average_frame_time_ms']} ms | "
                    f"P95 {frames['p95_frame_time_ms']} ms | n={frames['sample_count']}"
                )
        self.system_metrics_label.configure(text="\n".join(system_lines) or _text("No system samples yet.", "Henüz sistem ölçümü yok."))
        self.frame_metrics_label.configure(text="\n".join(frame_lines) or _text("No frame-time CSV imported yet.", "Henüz frametime CSV'si içe aktarılmadı."))

        before = getattr(self, "performance_before", {})
        after = getattr(self, "performance_after", {})
        before_metrics = {**before.get("system", {}), **before.get("frames", {})}
        after_metrics = {**after.get("system", {}), **after.get("frames", {})}
        comparisons = performance.compare_snapshots(before_metrics, after_metrics)
        lines = []
        labels = {
            "fps": _text("Average FPS", "Ortalama FPS"),
            "frame_time_ms": _text("Average frame time", "Ortalama frametime"),
            "p95_frame_time_ms": "P95 frametime",
            "cpu_usage_percent": _text("CPU usage", "CPU kullanımı"),
            "memory_load_percent": _text("Memory load", "Bellek kullanımı"),
        }
        for key, values in comparisons.items():
            unit = " FPS" if key == "fps" else "%"
            if key in ("frame_time_ms", "p95_frame_time_ms"):
                unit = " ms"
            percentage = (
                f", {values['delta_percent']:+g}%"
                if values["delta_percent"] is not None and key not in ("cpu_usage_percent", "memory_load_percent")
                else ""
            )
            lines.append(
                f"{labels[key]}: {values['before']}{unit} -> {values['after']}{unit} "
                f"({values['delta']:+g}{unit}{percentage})"
            )
        if not lines:
            lines.append(_text("Capture both baseline and after samples to compare.", "Karşılaştırmak için önce ve sonra ölçümlerini alın."))
        self.comparison_text.configure(state="normal")
        self.comparison_text.delete("1.0", "end")
        self.comparison_text.insert("1.0", "\n".join(lines))
        self.comparison_text.configure(state="disabled")


if __name__ == "__main__":
    OptimizerApp().mainloop()
