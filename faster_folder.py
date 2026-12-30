import colorsys
import ctypes
import json
import math
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
import winreg

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

APP_NAME = "FasterFolder"
APP_USER_MODEL_ID = "yosa.builds.FasterFolder.1.0"
STARTUP_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"

# Set AppUserModelID agar Windows menampilkan logo.ico di Taskbar (bukan ikon Python)
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
except Exception:
    pass


def get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_resource_path(filename):
    """Cari file di folder .exe/script dulu, atau di _MEIPASS saat di-bundle PyInstaller."""
    local_path = os.path.join(get_base_dir(), filename)
    if os.path.exists(local_path):
        return local_path
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = os.path.join(meipass, filename)
        if os.path.exists(bundled):
            return bundled
    return local_path


CONFIG_FILE = os.path.join(get_base_dir(), "folders_config.json")
LOGO_ICO_FILE = get_resource_path("logo.ico")


def get_executable_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pythonw = sys.executable.replace("python.exe", "pythonw.exe")
    return f'"{pythonw}" "{os.path.abspath(__file__)}"'


def is_startup_enabled():
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH, 0, winreg.KEY_READ
        ) as key:
            winreg.QueryValueEx(key, APP_NAME)
            return True
    except OSError:
        return False


def set_startup(enable: bool):
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enable:
                winreg.SetValueEx(
                    key, APP_NAME, 0, winreg.REG_SZ, get_executable_command()
                )
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError as e:
        messagebox.showerror("Gagal", f"Tidak bisa mengubah pengaturan startup:\n{e}")
        return False


def load_config():
    if not os.path.exists(CONFIG_FILE):
        default_data = [
            {
                "label": "Documents",
                "path": os.path.join(os.path.expanduser("~"), "Documents"),
                "type": "folder",
                "note": "Akses cepat berkas dokumen pribadi",
            },
            {
                "label": "Downloads",
                "path": os.path.join(os.path.expanduser("~"), "Downloads"),
                "type": "folder",
                "note": "Folder unduhan utama",
            },
        ]
        save_config(default_data)
        return default_data
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_config(data):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# Gaya Dialog Glassmorphism Bersih & Cerah
GLASS_DIALOG_STYLE = {
    "font_title": ("Segoe UI", 12, "bold"),
    "font_label": ("Segoe UI", 9, "bold"),
    "font_entry": ("Segoe UI", 10),
    "font_btn": ("Segoe UI", 9, "bold"),
    "bg_main": "#FFFFFF",
    "primary_btn_bg": "#007AFF",
    "primary_btn_hover": "#0066D6",
    "btn_bg": "#F1F5F9",
    "btn_fg": "#334155",
    "entry_bg": "#F8FAFC",
    "border_col": "#CBD5E1",
}


class GlassToplevel(tk.Toplevel):
    """Base class untuk Toplevel bergaya Glassmorphism yang selalu muncul di tengah parent."""
    def __init__(self, parent, title_text, width=420, height=260):
        super().__init__(parent)
        self.withdraw()  # Sembunyikan sebentar agar tidak kedip di pojok kiri
        self.title(title_text)
        self.resizable(False, False)
        self.configure(bg="#FFFFFF")
        self.transient(parent)

        # Terapkan ikon yang sama ke dialog (resolusi native .ico)
        if os.path.exists(LOGO_ICO_FILE):
            try:
                self.iconbitmap(LOGO_ICO_FILE)
            except Exception:
                pass

        # Accent bar pastel di bagian atas dialog
        tk.Frame(self, bg="#007AFF", height=4).pack(fill="x", side="top")

        self.card = tk.Frame(self, bg="#FFFFFF", padx=22, pady=18)
        self.card.pack(fill="both", expand=True)

        hdr = tk.Frame(self.card, bg="#FFFFFF")
        hdr.pack(fill="x", pady=(0, 12))

        tk.Label(
            hdr,
            text=title_text,
            font=GLASS_DIALOG_STYLE["font_title"],
            bg="#FFFFFF",
            fg="#0F172A",
            anchor="w"
        ).pack(side="left")

        # Hitung posisi tengah relatif terhadap window utama
        parent.update_idletasks()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()

        x = px + (pw - width) // 2
        y = py + (ph - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

        self.deiconify()  # Tampilkan setelah posisi pas di tengah
        self.grab_set()


class GroupDialog(GlassToplevel):
    """Dialog untuk Tambah/Edit Group."""
    def __init__(self, parent, title_text, label="", note="", palette=None):
        super().__init__(parent, title_text, 410, 255)
        self.result = None
        self.palette = palette

        tk.Label(
            self.card,
            text="Nama Group",
            font=GLASS_DIALOG_STYLE["font_label"],
            bg="#FFFFFF",
            fg="#1E293B",
            anchor="w",
        ).pack(fill="x")

        self.entry_label = tk.Entry(
            self.card,
            font=GLASS_DIALOG_STYLE["font_entry"],
            bg=GLASS_DIALOG_STYLE["entry_bg"],
            fg="#0F172A",
            relief="flat",
            highlightthickness=1,
            highlightbackground=GLASS_DIALOG_STYLE["border_col"],
            highlightcolor="#7C3AED",
        )
        self.entry_label.insert(0, label)
        self.entry_label.pack(fill="x", pady=(4, 12), ipady=6)

        tk.Label(
            self.card,
            text="Catatan Singkat (opsional)",
            font=GLASS_DIALOG_STYLE["font_label"],
            bg="#FFFFFF",
            fg="#1E293B",
            anchor="w",
        ).pack(fill="x")

        self.entry_note = tk.Entry(
            self.card,
            font=GLASS_DIALOG_STYLE["font_entry"],
            bg=GLASS_DIALOG_STYLE["entry_bg"],
            fg="#0F172A",
            relief="flat",
            highlightthickness=1,
            highlightbackground=GLASS_DIALOG_STYLE["border_col"],
            highlightcolor="#7C3AED",
        )
        self.entry_note.insert(0, note)
        self.entry_note.pack(fill="x", pady=(4, 18), ipady=6)

        btn_row = tk.Frame(self.card, bg="#FFFFFF")
        btn_row.pack(fill="x", side="bottom", pady=(4, 0))

        tk.Button(
            btn_row,
            text="Batal",
            command=self.destroy,
            font=GLASS_DIALOG_STYLE["font_btn"],
            bg=GLASS_DIALOG_STYLE["btn_bg"],
            fg="#475569",
            activebackground="#E2E8F0",
            relief="flat",
            bd=0,
            padx=16,
            pady=7,
            cursor="hand2",
        ).pack(side="right")

        tk.Button(
            btn_row,
            text="Simpan",
            command=self._save,
            font=GLASS_DIALOG_STYLE["font_btn"],
            bg="#7C3AED",
            fg="#FFFFFF",
            activebackground="#6D28D9",
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=18,
            pady=7,
            cursor="hand2",
        ).pack(side="right", padx=(0, 8))

        self.entry_label.focus_set()
        self.bind("<Return>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self.destroy())
        self.wait_window(self)

    def _save(self):
        label = self.entry_label.get().strip()
        note = self.entry_note.get().strip()
        if not label:
            messagebox.showwarning("Lengkapi Data", "Nama group wajib diisi.", parent=self)
            return
        self.result = {"label": label, "note": note}
        self.destroy()


class ItemDialog(GlassToplevel):
    """Dialog untuk Tambah/Edit shortcut Folder/File."""
    def __init__(self, parent, title_text, label="", note="", path="", item_type="folder", palette=None):
        super().__init__(parent, title_text, 430, 325)
        self.result = None
        self.palette = palette
        self.item_type = item_type

        tk.Label(
            self.card,
            text="Nama Tampilan",
            font=GLASS_DIALOG_STYLE["font_label"],
            bg="#FFFFFF",
            fg="#1E293B",
            anchor="w",
        ).pack(fill="x")

        self.entry_label = tk.Entry(
            self.card,
            font=GLASS_DIALOG_STYLE["font_entry"],
            bg=GLASS_DIALOG_STYLE["entry_bg"],
            fg="#0F172A",
            relief="flat",
            highlightthickness=1,
            highlightbackground=GLASS_DIALOG_STYLE["border_col"],
            highlightcolor="#007AFF",
        )
        self.entry_label.insert(0, label)
        self.entry_label.pack(fill="x", pady=(4, 12), ipady=6)

        tk.Label(
            self.card,
            text="Catatan Singkat (opsional)",
            font=GLASS_DIALOG_STYLE["font_label"],
            bg="#FFFFFF",
            fg="#1E293B",
            anchor="w",
        ).pack(fill="x")

        self.entry_note = tk.Entry(
            self.card,
            font=GLASS_DIALOG_STYLE["font_entry"],
            bg=GLASS_DIALOG_STYLE["entry_bg"],
            fg="#0F172A",
            relief="flat",
            highlightthickness=1,
            highlightbackground=GLASS_DIALOG_STYLE["border_col"],
            highlightcolor="#007AFF",
        )
        self.entry_note.insert(0, note)
        self.entry_note.pack(fill="x", pady=(4, 12), ipady=6)

        tk.Label(
            self.card,
            text="Lokasi / Path",
            font=GLASS_DIALOG_STYLE["font_label"],
            bg="#FFFFFF",
            fg="#1E293B",
            anchor="w",
        ).pack(fill="x")

        path_row = tk.Frame(self.card, bg="#FFFFFF")
        path_row.pack(fill="x", pady=(4, 18))

        self.entry_path = tk.Entry(
            path_row,
            font=("Segoe UI", 9),
            bg=GLASS_DIALOG_STYLE["entry_bg"],
            fg="#475569",
            relief="flat",
            highlightthickness=1,
            highlightbackground=GLASS_DIALOG_STYLE["border_col"],
            highlightcolor="#007AFF",
        )
        self.entry_path.insert(0, path)
        self.entry_path.pack(side="left", fill="x", expand=True, ipady=5)

        tk.Button(
            path_row,
            text="Ubah...",
            command=self._browse,
            font=("Segoe UI", 8, "bold"),
            bg=GLASS_DIALOG_STYLE["btn_bg"],
            fg="#1E293B",
            activebackground="#E2E8F0",
            relief="flat",
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="right", padx=(8, 0))

        btn_row = tk.Frame(self.card, bg="#FFFFFF")
        btn_row.pack(fill="x", side="bottom", pady=(4, 0))

        tk.Button(
            btn_row,
            text="Batal",
            command=self.destroy,
            font=GLASS_DIALOG_STYLE["font_btn"],
            bg=GLASS_DIALOG_STYLE["btn_bg"],
            fg="#475569",
            activebackground="#E2E8F0",
            relief="flat",
            bd=0,
            padx=16,
            pady=7,
            cursor="hand2",
        ).pack(side="right")

        tk.Button(
            btn_row,
            text="Simpan",
            command=self._save,
            font=GLASS_DIALOG_STYLE["font_btn"],
            bg=GLASS_DIALOG_STYLE["primary_btn_bg"],
            fg="#FFFFFF",
            activebackground=GLASS_DIALOG_STYLE["primary_btn_hover"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=18,
            pady=7,
            cursor="hand2",
        ).pack(side="right", padx=(0, 8))

        self.entry_label.focus_set()
        self.bind("<Return>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self.destroy())
        self.wait_window(self)

    def _browse(self):
        if self.item_type == "file":
            selected = filedialog.askopenfilename(parent=self, title="Pilih File")
        else:
            selected = filedialog.askdirectory(parent=self, title="Pilih Folder")
        if selected:
            self.entry_path.delete(0, tk.END)
            self.entry_path.insert(0, selected)

    def _save(self):
        label = self.entry_label.get().strip()
        path = self.entry_path.get().strip()
        note = self.entry_note.get().strip()
        if not label or not path:
            messagebox.showwarning("Lengkapi Data", "Nama dan lokasi wajib diisi.", parent=self)
            return
        self.result = {
            "label": label,
            "path": path,
            "notes": note,
            "note": note,
            "type": self.item_type,
        }
        self.destroy()


class FolderLauncherApp:
    PALETTE = {
        "BG_MAIN": "#F1F5FB",          # Putih kebiruan pastel cerah
        "BG_HEADER": "#FFFFFF",        # Putih bersih seperti bar atas kalender
        "BG_CARD": "#FFFFFF",
        "BG_CARD_HOVER": "#F8FAFF",
        "BG_DROP_TARGET": "#E0F2FE",
        "BORDER_DROP_TARGET": "#007AFF",
        "BG_BTN": "#F1F5F9",
        "BG_BTN_HOVER": "#E2E8F0",
        "TEXT_PRIMARY": "#0F172A",
        "TEXT_MUTED": "#64748B",
        "TEXT_ERROR": "#DC2626",
        "BORDER": "#E2E8F0",
        "BORDER_HOVER": "#60A5FA",
        "BADGE_GROUP_BG": "#EDE9FE",
        "BADGE_GROUP_FG": "#6D28D9",
        "BADGE_GROUP_ACCENT": "#8B5CF6",
        "BADGE_FOLDER_BG": "#DBEAFE",
        "BADGE_FOLDER_FG": "#1D4ED8",
        "BADGE_FOLDER_ACCENT": "#3B82F6",
        "BADGE_FILE_BG": "#D1FAE5",
        "BADGE_FILE_FG": "#047857",
        "BADGE_FILE_ACCENT": "#10B981",
        "ERROR_ACCENT": "#EF4444",
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Faster Folder!")
        self.root.geometry("560x620")
        self.root.minsize(480, 440)
        self.root.configure(bg=self.PALETTE["BG_MAIN"])

        try:
            self.root.attributes("-alpha", 0.98)
        except tk.TclError:
            pass

        self.root_items = load_config()
        self.nav_stack = []

        self.drag_index = None
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.is_dragging = False
        self.drag_ghost = None
        self.card_registry = {}
        self.hover_drop_index = None
        self.hover_drop_back = False

        self.startup_var = tk.BooleanVar(value=is_startup_enabled())
        self.hue = 0.0
        self.breath_phase = 0.0
        self.logo_header_img = None

        self._load_logo_images()
        self._build_ui()
        self.render_items()
        self._animate_rgb()

    def _get_list_by_stack(self, stack):
        current = self.root_items
        for idx in stack:
            if 0 <= idx < len(current) and current[idx].get("type") == "group":
                current = current[idx].setdefault("children", [])
            else:
                return None
        return current

    def _get_current_list(self):
        res = self._get_list_by_stack(self.nav_stack)
        if res is None:
            self.nav_stack = []
            return self.root_items
        return res

    def _get_breadcrumb_names(self):
        names = ["Utama"]
        current = self.root_items
        for idx in self.nav_stack:
            if 0 <= idx < len(current):
                names.append(current[idx].get("label", "Group"))
                current = current[idx].get("children", [])
        return names

    def _load_logo_images(self):
        """Muat logo.ico untuk title bar, taskbar, dan header aplikasi."""
        if not os.path.exists(LOGO_ICO_FILE):
            return False
        # Set iconbitmap untuk window titlebar & taskbar Windows (resolusi native .ico)
        try:
            self.root.iconbitmap(default=LOGO_ICO_FILE)
        except Exception:
            pass
        try:
            if HAS_PIL:
                img = Image.open(LOGO_ICO_FILE).convert("RGBA")
                header_img = img.copy()
                header_img.thumbnail((42, 42), Image.LANCZOS)
                self.logo_header_img = ImageTk.PhotoImage(header_img)
            return True
        except Exception:
            return False

    def _build_ui(self):
        p = self.PALETTE

        # RGB Breathing Border keliling jendela
        self.rgb_border = tk.Frame(self.root, bg=p["BG_MAIN"], padx=4, pady=4)
        self.rgb_border.pack(fill="both", expand=True)

        app_shell = tk.Frame(self.rgb_border, bg=p["BG_MAIN"])
        app_shell.pack(fill="both", expand=True)

        # Header Putih Bersih dengan padding luar seperti Over Engineered Calender
        header_outer = tk.Frame(app_shell, bg=p["BG_MAIN"])
        header_outer.pack(fill="x", padx=16, pady=(14, 6))

        header = tk.Frame(
            header_outer,
            bg=p["BG_HEADER"],
            padx=16,
            pady=12,
            highlightbackground=p["BORDER"],
            highlightthickness=1,
        )
        header.pack(fill="x")

        top_row = tk.Frame(header, bg=p["BG_HEADER"])
        top_row.pack(fill="x")

        title_group = tk.Frame(top_row, bg=p["BG_HEADER"])
        title_group.pack(side="left")

        # Logo statis dari logo.ico
        if self.logo_header_img:
            logo_box = tk.Frame(
                title_group,
                bg="#F8FAFC",
                highlightbackground="#CBD5E1",
                highlightthickness=1,
                padx=2,
                pady=2,
            )
            logo_box.pack(side="left", padx=(0, 12))
            tk.Label(logo_box, image=self.logo_header_img, bg="#F8FAFC").pack()

        text_stack = tk.Frame(title_group, bg=p["BG_HEADER"])
        text_stack.pack(side="left")

        tk.Label(
            text_stack,
            text="Faster Folder!",
            font=("Segoe UI", 13, "bold"),
            bg=p["BG_HEADER"],
            fg=p["TEXT_PRIMARY"],
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            text_stack,
            text="Quick Folder & File Launcher",
            font=("Segoe UI", 8),
            bg=p["BG_HEADER"],
            fg=p["TEXT_MUTED"],
            anchor="w",
        ).pack(fill="x")

        # Tombol aksi warna-warni pastel cerah
        btn_group = tk.Frame(top_row, bg=p["BG_HEADER"])
        btn_group.pack(side="right")

        tk.Button(
            btn_group,
            text="+ Group",
            command=self.add_group,
            font=("Segoe UI", 8, "bold"),
            bg=p["BADGE_GROUP_BG"],
            fg=p["BADGE_GROUP_FG"],
            activebackground="#DDD6FE",
            activeforeground=p["BADGE_GROUP_FG"],
            relief="flat",
            bd=0,
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side="left")

        tk.Button(
            btn_group,
            text="+ Folder",
            command=self.add_folder,
            font=("Segoe UI", 8, "bold"),
            bg="#007AFF",
            fg="#FFFFFF",
            activebackground="#0066D6",
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side="left", padx=(6, 0))

        tk.Button(
            btn_group,
            text="+ File",
            command=self.add_file,
            font=("Segoe UI", 8, "bold"),
            bg=p["BADGE_FILE_BG"],
            fg=p["BADGE_FILE_FG"],
            activebackground="#A7F3D0",
            activeforeground=p["BADGE_FILE_FG"],
            relief="flat",
            bd=0,
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side="left", padx=(6, 0))

        # Bar navigasi (Back / Up + Breadcrumb)
        self.nav_bar = tk.Frame(app_shell, bg=p["BG_MAIN"], padx=18, pady=6)
        self.nav_bar.pack(fill="x")

        self.btn_back = tk.Button(
            self.nav_bar,
            text="← Kembali",
            command=self.go_back,
            font=("Segoe UI", 8, "bold"),
            bg="#FFFFFF",
            fg=p["TEXT_PRIMARY"],
            activebackground=p["BG_BTN_HOVER"],
            activeforeground=p["TEXT_PRIMARY"],
            relief="flat",
            bd=0,
            padx=10,
            pady=4,
            highlightbackground=p["BORDER"],
            highlightthickness=1,
            cursor="hand2",
        )

        self.breadcrumb_frame = tk.Frame(self.nav_bar, bg=p["BG_MAIN"])
        self.breadcrumb_frame.pack(side="left", fill="x", expand=True)

        # Container scroll list
        list_container = tk.Frame(app_shell, bg=p["BG_MAIN"], padx=16, pady=2)
        list_container.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            list_container,
            bg=p["BG_MAIN"],
            highlightthickness=0,
            bd=0,
        )
        self.scrollbar = tk.Scrollbar(
            list_container,
            orient="vertical",
            command=self.canvas.yview,
        )
        self.scrollable_frame = tk.Frame(self.canvas, bg=p["BG_MAIN"])

        self.scrollable_frame.bind("<Configure>", self._update_scroll_visibility)
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.scrollable_frame, anchor="nw"
        )
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)

        # Footer putih bersih
        footer = tk.Frame(
            app_shell,
            bg=p["BG_HEADER"],
            padx=18,
            pady=10,
            highlightbackground=p["BORDER"],
            highlightthickness=1,
        )
        footer.pack(fill="x", side="bottom")

        tk.Checkbutton(
            footer,
            text="Buka otomatis saat Windows startup",
            variable=self.startup_var,
            command=self.toggle_startup,
            font=("Segoe UI", 8),
            bg=p["BG_HEADER"],
            fg=p["TEXT_MUTED"],
            activebackground=p["BG_HEADER"],
            activeforeground=p["TEXT_PRIMARY"],
            selectcolor="#FFFFFF",
            highlightthickness=0,
            cursor="hand2",
            anchor="w",
        ).pack(side="left")

        tk.Label(
            footer,
            text="Welcome Again User ❤️",
            font=("Segoe UI", 8, "italic"),
            bg=p["BG_HEADER"],
            fg=p["TEXT_MUTED"],
            anchor="e",
        ).pack(side="right")

    def _render_nav_bar(self):
        p = self.PALETTE
        for w in self.breadcrumb_frame.winfo_children():
            w.destroy()

        if self.nav_stack:
            self.btn_back.pack(side="left", padx=(0, 8), before=self.breadcrumb_frame)
        else:
            self.btn_back.pack_forget()

        crumbs = self._get_breadcrumb_names()
        for depth, name in enumerate(crumbs):
            is_last = depth == len(crumbs) - 1
            lbl = tk.Label(
                self.breadcrumb_frame,
                text=name,
                font=("Segoe UI", 8, "bold" if is_last else "normal"),
                bg=p["BG_MAIN"],
                fg=p["TEXT_PRIMARY"] if is_last else p["TEXT_MUTED"],
                cursor="arrow" if is_last else "hand2",
            )
            lbl.pack(side="left")
            if not is_last:
                lbl.bind("<Button-1>", lambda e, d=depth: self.jump_to_depth(d))
                tk.Label(
                    self.breadcrumb_frame,
                    text="  ›  ",
                    font=("Segoe UI", 8),
                    bg=p["BG_MAIN"],
                    fg=p["TEXT_MUTED"],
                ).pack(side="left")

    def go_back(self):
        if self.nav_stack:
            self.nav_stack.pop()
            self.render_items()

    def jump_to_depth(self, depth):
        self.nav_stack = self.nav_stack[:depth]
        self.render_items()

    def enter_group(self, index):
        self.nav_stack.append(index)
        self.render_items()

    def _on_item_press(self, event, idx):
        self.drag_index = idx
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
        self.is_dragging = False

    def _on_item_drag(self, event):
        if self.drag_index is None:
            return

        dx = abs(event.x_root - self.drag_start_x)
        dy = abs(event.y_root - self.drag_start_y)
        if not self.is_dragging and (dx > 6 or dy > 6):
            self.is_dragging = True
            self._create_drag_ghost(self.drag_index, event.x_root, event.y_root)

        if self.is_dragging:
            if self.drag_ghost:
                self.drag_ghost.geometry(f"+{event.x_root + 12}+{event.y_root + 10}")
            self._highlight_drop_target(event.x_root, event.y_root)

    def _on_item_release(self, event, idx, item_type, path, label):
        was_dragging = self.is_dragging
        target_group_idx = self.hover_drop_index
        drop_to_back = self.hover_drop_back

        self._cleanup_drag()

        if was_dragging:
            if drop_to_back and self.nav_stack:
                self._move_item_to_parent(idx)
            elif target_group_idx is not None and target_group_idx != idx:
                self._move_item_into_group(idx, target_group_idx)
        else:
            if item_type == "group":
                self.enter_group(idx)
            else:
                self.open_item(path, label)

    def _create_drag_ghost(self, idx, x, y):
        current_items = self._get_current_list()
        if idx < 0 or idx >= len(current_items):
            return
        label = current_items[idx].get("label", "Item")
        ghost = tk.Toplevel(self.root)
        ghost.overrideredirect(True)
        try:
            ghost.attributes("-alpha", 0.90)
        except tk.TclError:
            pass
        ghost.geometry(f"+{x + 12}+{y + 10}")
        tk.Label(
            ghost,
            text=f"  {label}  ",
            font=("Segoe UI", 9, "bold"),
            bg="#007AFF",
            fg="#FFFFFF",
            padx=8,
            pady=5,
        ).pack()
        self.drag_ghost = ghost

    def _point_inside(self, widget, x_root, y_root):
        if not widget.winfo_ismapped():
            return False
        wx = widget.winfo_rootx()
        wy = widget.winfo_rooty()
        return wx <= x_root <= wx + widget.winfo_width() and wy <= y_root <= wy + widget.winfo_height()

    def _highlight_drop_target(self, x_root, y_root):
        p = self.PALETTE
        new_target = None
        new_back = False

        if self.nav_stack and self._point_inside(self.btn_back, x_root, y_root):
            new_back = True
        else:
            for idx, (card, _bg_widgets, item_type) in self.card_registry.items():
                if item_type == "group" and idx != self.drag_index:
                    if self._point_inside(card, x_root, y_root):
                        new_target = idx
                        break

        if self.hover_drop_index is not None and self.hover_drop_index != new_target:
            old_entry = self.card_registry.get(self.hover_drop_index)
            if old_entry:
                old_card, old_bgs, _ = old_entry
                old_card.configure(bg=p["BG_CARD"], highlightbackground=p["BORDER"])
                for w in old_bgs:
                    w.configure(bg=p["BG_CARD"])

        if self.hover_drop_back and not new_back:
            self.btn_back.configure(bg="#FFFFFF", fg=p["TEXT_PRIMARY"])

        if new_target is not None and new_target != self.hover_drop_index:
            card, bgs, _ = self.card_registry[new_target]
            card.configure(
                bg=p["BG_DROP_TARGET"], highlightbackground=p["BORDER_DROP_TARGET"]
            )
            for w in bgs:
                w.configure(bg=p["BG_DROP_TARGET"])

        if new_back and not self.hover_drop_back:
            self.btn_back.configure(
                bg=p["BADGE_GROUP_BG"], fg=p["BADGE_GROUP_FG"]
            )

        self.hover_drop_index = new_target
        self.hover_drop_back = new_back

    def _cleanup_drag(self):
        p = self.PALETTE
        if self.drag_ghost:
            self.drag_ghost.destroy()
            self.drag_ghost = None
        if self.hover_drop_index is not None:
            entry = self.card_registry.get(self.hover_drop_index)
            if entry:
                card, bgs, _ = entry
                card.configure(bg=p["BG_CARD"], highlightbackground=p["BORDER"])
                for w in bgs:
                    w.configure(bg=p["BG_CARD"])
        if self.hover_drop_back:
            self.btn_back.configure(bg="#FFFFFF", fg=p["TEXT_PRIMARY"])

        self.drag_index = None
        self.is_dragging = False
        self.hover_drop_index = None
        self.hover_drop_back = False

    def _move_item_into_group(self, src_idx, group_idx):
        current_items = self._get_current_list()
        if not (0 <= src_idx < len(current_items) and 0 <= group_idx < len(current_items)):
            return
        target_group = current_items[group_idx]
        if target_group.get("type") != "group":
            return
        moved_item = current_items.pop(src_idx)
        target_group.setdefault("children", []).append(moved_item)
        save_config(self.root_items)
        self.render_items()

    def _move_item_to_parent(self, src_idx):
        if not self.nav_stack:
            return
        current_items = self._get_current_list()
        parent_list = self._get_list_by_stack(self.nav_stack[:-1])
        if parent_list is None or not (0 <= src_idx < len(current_items)):
            return
        moved_item = current_items.pop(src_idx)
        parent_list.append(moved_item)
        save_config(self.root_items)
        self.render_items()

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)
        self._update_scroll_visibility()

    def _update_scroll_visibility(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        bbox = self.canvas.bbox("all")
        if not bbox:
            self.scrollbar.pack_forget()
            return
        content_height = bbox[3] - bbox[1]
        canvas_height = self.canvas.winfo_height()
        if content_height > canvas_height + 2:
            if not self.scrollbar.winfo_ismapped():
                self.scrollbar.pack(side="right", fill="y", padx=(6, 0))
        else:
            if self.scrollbar.winfo_ismapped():
                self.scrollbar.pack_forget()

    def _on_mousewheel(self, event):
        if self.scrollbar.winfo_ismapped():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _animate_rgb(self):
        breath = (math.sin(self.breath_phase - math.pi / 2) + 1) / 2
        r_col, g_col, b_col = colorsys.hsv_to_rgb(self.hue, 0.55, 0.99)

        bg_r, bg_g, bg_b = 241, 245, 251
        r = int(bg_r + (r_col * 255 - bg_r) * (0.25 + breath * 0.55))
        g = int(bg_g + (g_col * 255 - bg_g) * (0.25 + breath * 0.55))
        b = int(bg_b + (b_col * 255 - bg_b) * (0.25 + breath * 0.55))

        self.rgb_border.configure(bg=f"#{r:02x}{g:02x}{b:02x}")

        self.breath_phase += 0.08
        if self.breath_phase >= math.tau:
            self.breath_phase -= math.tau
            self.hue = (self.hue + 0.08) % 1.0

        self.root.after(55, self._animate_rgb)

    def _bind_hover(self, card, bg_widgets, normal_bg, hover_bg, accent_color):
        p = self.PALETTE

        def on_enter(_):
            if self.is_dragging:
                return
            card.configure(bg=hover_bg, highlightbackground=accent_color)
            for w in bg_widgets:
                w.configure(bg=hover_bg)

        def on_leave(_):
            if self.is_dragging:
                return
            card.configure(bg=normal_bg, highlightbackground=p["BORDER"])
            for w in bg_widgets:
                w.configure(bg=normal_bg)

        for target in [card] + bg_widgets:
            target.bind("<Enter>", on_enter)
            target.bind("<Leave>", on_leave)

    def _detect_type(self, item):
        item_type = item.get("type")
        if item_type in ("group", "folder", "file"):
            return item_type
        return "file" if os.path.isfile(item.get("path", "")) else "folder"

    def render_items(self):
        p = self.PALETTE
        self._render_nav_bar()
        self.card_registry.clear()

        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        current_items = self._get_current_list()

        if not current_items:
            empty_msg = (
                "Group ini masih kosong.\nKlik '+ Group', '+ Folder', atau '+ File'."
                if self.nav_stack
                else "Belum ada shortcut.\nKlik '+ Group', '+ Folder', atau '+ File'."
            )
            tk.Label(
                self.scrollable_frame,
                text=empty_msg,
                font=("Segoe UI", 9, "italic"),
                bg=p["BG_MAIN"],
                fg=p["TEXT_MUTED"],
                pady=48,
            ).pack()
            self.root.after(50, self._update_scroll_visibility)
            return

        for idx, item in enumerate(current_items):
            label = item.get("label", "Tanpa Nama")
            note = item.get("note", item.get("notes", ""))
            item_type = self._detect_type(item)

            if item_type == "group":
                exists = True
                path = ""
                child_count = len(item.get("children", []))
                sub_text = f"{child_count} item di dalam  ›"
                badge_text = "GROUP"
                badge_bg = p["BADGE_GROUP_BG"]
                badge_fg = p["BADGE_GROUP_FG"]
                accent_color = p["BADGE_GROUP_ACCENT"]
            else:
                path = item.get("path", "")
                exists = os.path.exists(path)
                sub_text = path if exists else f"{path}  •  Tidak ditemukan"
                if item_type == "file":
                    badge_text = "FILE"
                    badge_bg = p["BADGE_FILE_BG"]
                    badge_fg = p["BADGE_FILE_FG"]
                    accent_color = p["BADGE_FILE_ACCENT"]
                else:
                    badge_text = "FOLDER"
                    badge_bg = p["BADGE_FOLDER_BG"]
                    badge_fg = p["BADGE_FOLDER_FG"]
                    accent_color = p["BADGE_FOLDER_ACCENT"]
                if not exists:
                    badge_bg = "#FEE2E2"
                    badge_fg = p["TEXT_ERROR"]
                    accent_color = p["ERROR_ACCENT"]

            # Card utama putih bersih dengan aksen strip warna di kiri
            card = tk.Frame(
                self.scrollable_frame,
                bg=p["BG_CARD"],
                highlightbackground=p["BORDER"],
                highlightthickness=1,
            )
            card.pack(fill="x", pady=5, padx=2)

            accent_strip = tk.Frame(card, bg=accent_color, width=5)
            accent_strip.pack(side="left", fill="y")

            card_inner = tk.Frame(card, bg=p["BG_CARD"], padx=14, pady=11)
            card_inner.pack(side="left", fill="both", expand=True)

            info = tk.Frame(card_inner, bg=p["BG_CARD"], cursor="hand2")
            info.pack(side="left", fill="x", expand=True)

            title_row = tk.Frame(info, bg=p["BG_CARD"], cursor="hand2")
            title_row.pack(fill="x")

            lbl_badge = tk.Label(
                title_row,
                text=badge_text,
                font=("Segoe UI", 7, "bold"),
                bg=badge_bg,
                fg=badge_fg,
                padx=7,
                pady=2,
                cursor="hand2",
            )
            lbl_badge.pack(side="left", padx=(0, 8))

            lbl_title = tk.Label(
                title_row,
                text=label,
                font=("Segoe UI", 10, "bold"),
                bg=p["BG_CARD"],
                fg=p["TEXT_PRIMARY"] if exists else p["TEXT_ERROR"],
                anchor="w",
                cursor="hand2",
            )
            lbl_title.pack(side="left", fill="x", expand=True)

            click_targets = [info, title_row, lbl_badge, lbl_title]
            bg_hover_targets = [card_inner, info, title_row, lbl_title]

            if note:
                lbl_note = tk.Label(
                    info,
                    text=note,
                    font=("Segoe UI", 8, "italic"),
                    bg=p["BG_CARD"],
                    fg=p["TEXT_MUTED"],
                    anchor="w",
                    cursor="hand2",
                )
                lbl_note.pack(fill="x", pady=(2, 0))
                click_targets.append(lbl_note)
                bg_hover_targets.append(lbl_note)

            lbl_sub = tk.Label(
                info,
                text=sub_text,
                font=("Segoe UI", 8),
                bg=p["BG_CARD"],
                fg=p["TEXT_MUTED"] if exists else p["TEXT_ERROR"],
                anchor="w",
                wraplength=310,
                justify="left",
                cursor="hand2",
            )
            lbl_sub.pack(fill="x", pady=(2, 0))
            click_targets.append(lbl_sub)
            bg_hover_targets.append(lbl_sub)

            for w in click_targets:
                w.bind("<ButtonPress-1>", lambda e, i=idx: self._on_item_press(e, i))
                w.bind("<B1-Motion>", self._on_item_drag)
                w.bind(
                    "<ButtonRelease-1>",
                    lambda e, i=idx, t=item_type, pt=path, lb=label: self._on_item_release(
                        e, i, t, pt, lb
                    ),
                )

            actions = tk.Frame(card_inner, bg=p["BG_CARD"])
            actions.pack(side="right", padx=(8, 0))
            bg_hover_targets.append(actions)

            btn_style = {
                "bg": p["BG_CARD"],
                "fg": p["TEXT_MUTED"],
                "activebackground": p["BG_CARD_HOVER"],
                "relief": "flat",
                "bd": 0,
                "padx": 5,
                "cursor": "hand2",
            }

            if idx > 0:
                b_up = tk.Button(
                    actions,
                    text="↑",
                    font=("Segoe UI", 9),
                    activeforeground=p["TEXT_PRIMARY"],
                    command=lambda i=idx: self.move_item(i, -1),
                    **btn_style,
                )
                b_up.pack(side="left")
                bg_hover_targets.append(b_up)

            if idx < len(current_items) - 1:
                b_dn = tk.Button(
                    actions,
                    text="↓",
                    font=("Segoe UI", 9),
                    activeforeground=p["TEXT_PRIMARY"],
                    command=lambda i=idx: self.move_item(i, 1),
                    **btn_style,
                )
                b_dn.pack(side="left")
                bg_hover_targets.append(b_dn)

            b_edit = tk.Button(
                actions,
                text="✎",
                font=("Segoe UI", 9),
                activeforeground=p["TEXT_PRIMARY"],
                command=lambda i=idx: self.edit_item(i),
                **btn_style,
            )
            b_edit.pack(side="left", padx=(2, 0))
            bg_hover_targets.append(b_edit)

            b_del = tk.Button(
                actions,
                text="×",
                font=("Segoe UI", 11),
                activeforeground=p["TEXT_ERROR"],
                command=lambda i=idx: self.remove_item(i),
                **btn_style,
            )
            b_del.pack(side="left", padx=(2, 0))
            bg_hover_targets.append(b_del)

            self.card_registry[idx] = (card, bg_hover_targets, item_type)
            self._bind_hover(card, bg_hover_targets, p["BG_CARD"], p["BG_CARD_HOVER"], accent_color)

        self.root.after(50, self._update_scroll_visibility)

    def open_item(self, path, label):
        if not path or not os.path.exists(path):
            messagebox.showwarning(
                "Tidak Ditemukan",
                f"'{label}' tidak ditemukan di:\n{path}\n\n"
                "Pastikan drive/jaringan terhubung atau klik ✎ untuk memperbarui lokasi.",
            )
            return
        try:
            os.startfile(path)
        except Exception as e:
            messagebox.showerror("Gagal Membuka", f"Tidak bisa membuka:\n{e}")

    def add_group(self):
        dlg = GroupDialog(self.root, "Tambah Group", palette=self.PALETTE)
        if dlg.result:
            self._get_current_list().append({
                "label": dlg.result["label"],
                "note": dlg.result["note"],
                "type": "group",
                "children": [],
            })
            save_config(self.root_items)
            self.render_items()

    def _add_flow(self, path, item_type):
        if not path:
            return
        default_name = os.path.basename(path) or path
        dlg = ItemDialog(
            self.root,
            "Tambah Folder" if item_type == "folder" else "Tambah File",
            label=default_name,
            note="",
            path=path,
            item_type=item_type,
            palette=self.PALETTE,
        )
        if dlg.result:
            self._get_current_list().append(dlg.result)
            save_config(self.root_items)
            self.render_items()

    def add_folder(self):
        folder_path = filedialog.askdirectory(title="Pilih Folder Kerja")
        self._add_flow(folder_path, "folder")

    def add_file(self):
        file_path = filedialog.askopenfilename(title="Pilih File Kerja")
        self._add_flow(file_path, "file")

    def edit_item(self, index):
        current_items = self._get_current_list()
        item = current_items[index]
        item_type = self._detect_type(item)

        if item_type == "group":
            dlg = GroupDialog(
                self.root,
                "Edit Group",
                label=item.get("label", ""),
                note=item.get("note", item.get("notes", "")),
                palette=self.PALETTE,
            )
            if dlg.result:
                item["label"] = dlg.result["label"]
                item["note"] = dlg.result["note"]
                item["notes"] = dlg.result["note"]
                save_config(self.root_items)
                self.render_items()
        else:
            dlg = ItemDialog(
                self.root,
                "Edit Shortcut",
                label=item.get("label", ""),
                note=item.get("note", item.get("notes", "")),
                path=item.get("path", ""),
                item_type=item_type,
                palette=self.PALETTE,
            )
            if dlg.result:
                current_items[index] = dlg.result
                save_config(self.root_items)
                self.render_items()

    def move_item(self, index, direction):
        current_items = self._get_current_list()
        new_index = index + direction
        if 0 <= new_index < len(current_items):
            current_items[index], current_items[new_index] = (
                current_items[new_index],
                current_items[index],
            )
            save_config(self.root_items)
            self.render_items()

    def remove_item(self, index):
        current_items = self._get_current_list()
        item = current_items[index]
        target = item.get("label", "item ini")
        msg = (
            f"Hapus group '{target}' beserta seluruh isinya?"
            if item.get("type") == "group"
            else f"Hapus '{target}' dari daftar?"
        )
        if messagebox.askyesno("Hapus", msg):
            current_items.pop(index)
            save_config(self.root_items)
            self.render_items()

    def toggle_startup(self):
        desired = self.startup_var.get()
        if not set_startup(desired):
            self.startup_var.set(not desired)


if __name__ == "__main__":
    root = tk.Tk()
    app = FolderLauncherApp(root)
    root.mainloop()
