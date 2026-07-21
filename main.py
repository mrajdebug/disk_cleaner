# -*- coding: utf-8 -*-
import os
import sys
import shutil
import tempfile
import threading
import ctypes
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox


MY_PAYMENT_LINK = "https://www.donationalerts.com/r/mrajdebug" 
# ==========================================


def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False


def empty_recycle_bin():
    try:
        flags = 0x00000001 | 0x00000002 | 0x00000004
        ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, flags)
        return True
    except Exception:
        return False

class DiskCleanerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Disk Cleaner Pro v2.5 — Studio Edition")
        self.root.geometry("920x700")
        self.root.minsize(840, 620)
        
        # Цветовая гамма
        self.bg_dark = "#1e1e2e"
        self.bg_card = "#2b2b3d"
        self.accent_blue = "#89b4fa"
        self.accent_green = "#a6e3a1"
        self.accent_red = "#f38ba8"
        self.accent_purple = "#cba6f7"
        self.fg_text = "#cdd6f4"
        self.fg_subtext = "#a6adc8"
        
        self.root.configure(bg=self.bg_dark)
        
        self.scanning = False
        self.found_files = [] 
        
        self.setup_styles()
        self.build_ui()
        self.detect_drives()

    def setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        self.style.configure("Treeview",
                             background=self.bg_card,
                             foreground=self.fg_text,
                             fieldbackground=self.bg_card,
                             rowheight=26,
                             font=("Segoe UI", 9))
        self.style.map("Treeview", background=[("selected", "#45475a")], foreground=[("selected", "#ffffff")])
        
        self.style.configure("Treeview.Heading",
                             background="#181825",
                             foreground=self.accent_blue,
                             font=("Segoe UI", 9, "bold"),
                             relief="flat")
        
        self.style.configure("Custom.Horizontal.TProgressbar",
                             thickness=10,
                             troughcolor=self.bg_card,
                             background=self.accent_blue,
                             bordercolor=self.bg_card)

    def build_ui(self):
        # Header (Заголовок)
        header_frame = tk.Frame(self.root, bg=self.bg_dark, pady=10, padx=20)
        header_frame.pack(fill="x")
        
        admin_status = "🛡️ [Администратор]" if is_admin() else "👤 [Пользователь]"
        
        top_row = tk.Frame(header_frame, bg=self.bg_dark)
        top_row.pack(fill="x")

        title_lbl = tk.Label(top_row, text=f"⚡ Disk Cleaner Pro {admin_status}", 
                             font=("Segoe UI", 16, "bold"), fg=self.accent_blue, bg=self.bg_dark)
        title_lbl.pack(side="left")

        # Кнопка "О программе / Донат"
        btn_about = tk.Button(top_row, text="⭐ О программе / PRO", command=self.show_about, 
                              font=("Segoe UI", 9, "bold"), bg=self.accent_purple, fg="#11111b", 
                              relief="flat", padx=10, pady=3, cursor="hand2")
        btn_about.pack(side="right")
        
        subtitle_lbl = tk.Label(header_frame, 
                                text="Безопасный анализ дисков, очистка кэша, логов и поиск крупных файлов.", 
                                font=("Segoe UI", 9), fg=self.fg_subtext, bg=self.bg_dark)
        subtitle_lbl.pack(anchor="w")

        # Настройки сканирования
        controls_frame = tk.Frame(self.root, bg=self.bg_card, padx=12, pady=12)
        controls_frame.pack(fill="x", padx=20, pady=(0, 10))

        row1_frame = tk.Frame(controls_frame, bg=self.bg_card)
        row1_frame.pack(fill="x", pady=(0, 8))

        drive_lbl = tk.Label(row1_frame, text="Диск для анализа:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card)
        drive_lbl.pack(side="left", padx=(0, 10))

        self.drive_var = tk.StringVar()
        self.drive_dropdown = ttk.Combobox(row1_frame, textvariable=self.drive_var, state="readonly", width=18, font=("Segoe UI", 9))
        self.drive_dropdown.pack(side="left", padx=(0, 20))

        row2_frame = tk.Frame(controls_frame, bg=self.bg_card)
        row2_frame.pack(fill="x")

        self.chk_temp_var = tk.BooleanVar(value=True)
        self.chk_logs_var = tk.BooleanVar(value=True)
        self.chk_apps_var = tk.BooleanVar(value=True)
        self.chk_recycle_var = tk.BooleanVar(value=True)
        self.chk_large_var = tk.BooleanVar(value=False)

        cb_opt = {"bg": self.bg_card, "fg": self.fg_text, "selectcolor": self.bg_dark, 
                  "activebackground": self.bg_card, "activeforeground": self.fg_text, "font": ("Segoe UI", 9)}

        tk.Checkbutton(row2_frame, text="Temp-файлы", variable=self.chk_temp_var, **cb_opt).pack(side="left", padx=(0, 10))
        tk.Checkbutton(row2_frame, text="Логи / Дампы", variable=self.chk_logs_var, **cb_opt).pack(side="left", padx=(0, 10))
        tk.Checkbutton(row2_frame, text="Кэш приложений", variable=self.chk_apps_var, **cb_opt).pack(side="left", padx=(0, 10))
        tk.Checkbutton(row2_frame, text="Корзина", variable=self.chk_recycle_var, **cb_opt).pack(side="left", padx=(0, 10))
        tk.Checkbutton(row2_frame, text="Файлы > 500 МБ", variable=self.chk_large_var, **cb_opt).pack(side="left")

        # Кнопки
        btn_frame = tk.Frame(self.root, bg=self.bg_dark, padx=20)
        btn_frame.pack(fill="x", pady=5)

        self.btn_scan = tk.Button(btn_frame, text="🔍 Анализировать", command=self.start_scan, 
                                  font=("Segoe UI", 10, "bold"), bg=self.accent_blue, fg="#11111b", 
                                  activebackground="#b4befe", activeforeground="#11111b", relief="flat", padx=15, pady=5, cursor="hand2")
        self.btn_scan.pack(side="left", padx=(0, 10))

        self.btn_clean = tk.Button(btn_frame, text="🗑 Очистить найденное", command=self.start_clean, 
                                   font=("Segoe UI", 10, "bold"), bg=self.accent_red, fg="#11111b", 
                                   activebackground="#f5e0dc", activeforeground="#11111b", relief="flat", padx=15, pady=5, cursor="hand2", state="disabled")
        self.btn_clean.pack(side="left")

        self.status_label = tk.Label(btn_frame, text="Готов к сканированию", font=("Segoe UI", 9, "italic"), fg=self.fg_subtext, bg=self.bg_dark)
        self.status_label.pack(side="right", pady=5)

        # Прогресс
        self.progress = ttk.Progressbar(self.root, style="Custom.Horizontal.TProgressbar", mode="indeterminate")
        self.progress.pack(fill="x", padx=20, pady=5)

        # Таблица
        table_frame = tk.Frame(self.root, bg=self.bg_dark)
        table_frame.pack(fill="both", expand=True, padx=20, pady=5)

        columns = ("category", "path", "size")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", style="Treeview")
        
        self.tree.heading("category", text="Категория")
        self.tree.heading("path", text="Путь к файлу")
        self.tree.heading("size", text="Размер")

        self.tree.column("category", width=160, anchor="w")
        self.tree.column("path", width=580, anchor="w")
        self.tree.column("size", width=100, anchor="e")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Итоги
        summary_frame = tk.Frame(self.root, bg=self.bg_card, padx=15, pady=8)
        summary_frame.pack(fill="x", padx=20, pady=(0, 12))

        self.summary_lbl = tk.Label(summary_frame, text="Найдено объектов: 0  |  Можно освободить: 0 MB", 
                                    font=("Segoe UI", 9, "bold"), fg=self.accent_green, bg=self.bg_card)
        self.summary_lbl.pack(side="left")

    def detect_drives(self):
        drives = []
        if os.name == 'nt':
            import string
            bitmask = ctypes.windll.kernel32.GetLogicalDrives()
            for letter in string.ascii_uppercase:
                if bitmask & 1:
                    drive_path = f"{letter}:\\"
                    if os.path.exists(drive_path):
                        drives.append(f"Диск {letter}: ({drive_path})")
                bitmask >>= 1
        else:
            drives = ["Диск / (Root)"]

        if not drives:
            drives = ["C:\\", "D:\\"]

        self.drive_dropdown['values'] = drives
        self.drive_dropdown.current(0)

    def format_size(self, size_bytes):
        if size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

    def show_about(self):
        """Окно 'О программе' и кнопка поддержки"""
        about_win = tk.Toplevel(self.root)
        about_win.title("О программе Disk Cleaner Pro")
        about_win.geometry("480x360")
        about_win.configure(bg=self.bg_dark)
        about_win.resizable(False, False)

        tk.Label(about_win, text="⚡ Disk Cleaner Pro", font=("Segoe UI", 16, "bold"), fg=self.accent_blue, bg=self.bg_dark).pack(pady=(20, 5))
        tk.Label(about_win, text="Версия 2.5 (Studio Edition)", font=("Segoe UI", 10), fg=self.fg_subtext, bg=self.bg_dark).pack()

        desc_text = (
            "Утилита создана для быстрой и безопасной очистки накопителей.\n"
            "Не удаляет критические файлы системы и пропускает занятые процессы."
        )
        tk.Label(about_win, text=desc_text, font=("Segoe UI", 9), fg=self.fg_text, bg=self.bg_dark, justify="center").pack(pady=15)

        card = tk.Frame(about_win, bg=self.bg_card, padx=15, pady=15)
        card.pack(fill="x", padx=20, pady=10)

        tk.Label(card, text="💡 Понравилась программа?", font=("Segoe UI", 10, "bold"), fg=self.accent_green, bg=self.bg_card).pack()
        tk.Label(card, text="Поддержи разработчика или свяжись с автором!", font=("Segoe UI", 9), fg=self.fg_subtext, bg=self.bg_card).pack(pady=(2, 10))

        # Переход по ссылке из константы MY_PAYMENT_LINK
        btn_donate = tk.Button(card, text="☕ Поддержать / Написать автору", 
                               command=lambda: webbrowser.open(MY_PAYMENT_LINK), 
                               font=("Segoe UI", 9, "bold"), bg=self.accent_purple, fg="#11111b", relief="flat", padx=10, pady=4, cursor="hand2")
        btn_donate.pack()

    def start_scan(self):
        if self.scanning:
            return
        
        selected_drive_str = self.drive_var.get()
        drive_letter = selected_drive_str.split(":")[-2][-1] + ":\\" if ":" in selected_drive_str else "C:\\"

        self.scanning = True
        self.btn_scan.config(state="disabled")
        self.btn_clean.config(state="disabled")
        self.progress.start(10)
        self.status_label.config(text=f"Анализ диска {drive_letter}...")

        for item in self.tree.get_children():
            self.tree.delete(item)
        self.found_files.clear()

        thread = threading.Thread(target=self.run_scan, args=(drive_letter,), daemon=True)
        thread.start()

    def run_scan(self, drive_path):
        found = []
        user_prof = os.environ.get('USERPROFILE', '')

        # Temp папки
        if self.chk_temp_var.get():
            temp_dirs = [
                (Path(tempfile.gettempdir()), "Системный Temp"),
                (Path(drive_path) / "Windows" / "Temp", "Windows Temp")
            ]
            if user_prof:
                temp_dirs.append((Path(user_prof) / "AppData" / "Local" / "Temp", "Пользовательский Temp"))

            for t_dir, cat in temp_dirs:
                if str(t_dir).lower().startswith(drive_path.lower()) and t_dir.exists():
                    try:
                        for item in t_dir.rglob('*'):
                            if not self.scanning: break
                            if item.is_file():
                                try:
                                    found.append((item, item.stat().st_size, cat))
                                except Exception: pass
                    except Exception: pass

        
        if self.chk_apps_var.get() and user_prof:
            app_paths = [
                (Path(user_prof) / "AppData" / "Local" / "Google" / "Chrome" / "User Data" / "Default" / "Cache", "Кэш Chrome"),
                (Path(user_prof) / "AppData" / "Local" / "Microsoft" / "Edge" / "User Data" / "Default" / "Cache", "Кэш Edge"),
                (Path(user_prof) / "AppData" / "Local" / "Yandex" / "YandexBrowser" / "User Data" / "Default" / "Cache", "Кэш Яндекс"),
                (Path(user_prof) / "AppData" / "Roaming" / "Telegram Desktop" / "tdata" / "user_data", "Кэш Telegram"),
                (Path(user_prof) / "AppData" / "Roaming" / "discord" / "Cache", "Кэш Discord")
            ]
            for c_path, cat in app_paths:
                if str(c_path).lower().startswith(drive_path.lower()) and c_path.exists():
                    try:
                        for item in c_path.rglob('*'):
                            if item.is_file():
                                try:
                                    found.append((item, item.stat().st_size, cat))
                                except Exception: pass
                    except Exception: pass

       
        junk_exts = {'.log', '.dmp', '.bak', '.old', '.chk', '.tmp'} if self.chk_logs_var.get() else set()
        check_large = self.chk_large_var.get()
        large_threshold = 500 * 1024 * 1024 

        try:
            for root_dir, dirs, files in os.walk(drive_path):
                if not self.scanning: break
                dirs[:] = [d for d in dirs if d.lower() not in [
                    'windows', 'program files', 'program files (x86)', 
                    '$recycle.bin', 'system volume information', 'appdata'
                ]]
                
                if root_dir.count(os.sep) > 4:
                    continue

                for f in files:
                    ext = os.path.splitext(f)[1].lower()
                    fp = Path(root_dir) / f
                    try:
                        if fp.is_file():
                            f_size = fp.stat().st_size
                            if ext in junk_exts:
                                found.append((fp, f_size, "Мусорный файл / Лог"))
                            elif check_large and f_size >= large_threshold:
                                found.append((fp, f_size, "Крупный файл (>500MB)"))
                    except Exception: pass
        except Exception: pass

        self.root.after(0, lambda: self.finish_scan(found))

    def finish_scan(self, found):
        self.scanning = False
        self.progress.stop()
        self.btn_scan.config(state="normal")
        
        self.found_files = found
        total_size = sum(item[1] for item in found)

        for path, size, cat in found:
            self.tree.insert("", "end", values=(cat, str(path), self.format_size(size)))

        if found or self.chk_recycle_var.get():
            self.btn_clean.config(state="normal")
            self.status_label.config(text="Анализ завершен!")
        else:
            self.status_label.config(text="Диск чист!")

        self.summary_lbl.config(
            text=f"Найдено объектов: {len(found)}  |  Можно освободить: {self.format_size(total_size)}"
        )

    def start_clean(self):
        total_size = sum(item[1] for item in self.found_files)
        msg = f"Удалить {len(self.found_files)} файлов?\nБудет освобождено: {self.format_size(total_size)}"
        
        if self.chk_recycle_var.get():
            msg += "\n\nТакже будет очищена Корзина Windows!"

        if not messagebox.askyesno("Очистить диск", msg, icon="warning"):
            return

        self.btn_scan.config(state="disabled")
        self.btn_clean.config(state="disabled")
        self.progress.start(10)
        self.status_label.config(text="Очистка...")

        thread = threading.Thread(target=self.run_clean, daemon=True)
        thread.start()

    def run_clean(self):
        deleted_count = 0
        freed_bytes = 0
        errors = 0

        for path, size, cat in self.found_files:
            try:
                if path.is_file():
                    path.unlink()
                    deleted_count += 1
                    freed_bytes += size
                elif path.is_dir():
                    shutil.rmtree(path)
                    deleted_count += 1
                    freed_bytes += size
            except Exception:
                errors += 1

        recycle_cleaned = False
        if self.chk_recycle_var.get():
            recycle_cleaned = empty_recycle_bin()

        self.root.after(0, lambda: self.finish_clean(deleted_count, freed_bytes, errors, recycle_cleaned))

    def finish_clean(self, deleted_count, freed_bytes, errors, recycle_cleaned):
        self.progress.stop()
        self.btn_scan.config(state="normal")
        self.status_label.config(text="Очистка завершена!")

        msg = f"✅ Удалено файлов: {deleted_count}\nОсвобождено: {self.format_size(freed_bytes)}"
        if recycle_cleaned:
            msg += "\n🗑 Корзина Windows очищена!"
        if errors > 0:
            msg += f"\n\n⚠️ Пропущено файлов (активно используются системой): {errors}"
        
        messagebox.showinfo("Итоги очистки", msg)

        for item in self.tree.get_children():
            self.tree.delete(item)
        self.found_files.clear()
        self.summary_lbl.config(text="Найдено объектов: 0  |  Можно освободить: 0 MB")

if __name__ == "__main__":
    root = tk.Tk()
    app = DiskCleanerApp(root)
    root.mainloop()
