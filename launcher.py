import customtkinter as ctk
from tkinter import filedialog
import minecraft_launcher_lib
import subprocess
import threading
import os
import json
import urllib.request
import uuid
import shutil
import webbrowser
import tkinter as tk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except ImportError:
    HAS_DND = False

# ─────────────────────────────────────────────────────────────────
#  GLOBAL AYARLAR
# ─────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("Dark")
APPDATA        = os.getenv('APPDATA')
MRPSMC_PATH    = os.path.join(APPDATA, '.mrpsmc')
SETTINGS_FILE  = "warden_settings.json"
FABRIC_VERSION = "1.21.1"

URL_WEBSITE = "https://wardenmc.netlify.app"
URL_GITHUB  = "https://github.com/KRAL-REPO/wardenmc"   # değiştir

THEMES = {
    "Altın (Varsayılan)": {
        "accent": "#FFD700", "accent2": "#FFA500",
        "play":   "#1a5c1a", "play_hover": "#2ECC40",
        "border": "#228B22", "border_idle": "#2a2a2a",
        "link":   "#FFD700",
    },
    "Okyanus Mavisi": {
        "accent": "#00BFFF", "accent2": "#1E90FF",
        "play":   "#0d2b4a", "play_hover": "#1565C0",
        "border": "#1E90FF", "border_idle": "#1a2a3a",
        "link":   "#00BFFF",
    },
    "Kırmızı Ejderha": {
        "accent": "#FF3333", "accent2": "#FF6600",
        "play":   "#4a0d0d", "play_hover": "#C62828",
        "border": "#CC0000", "border_idle": "#2a1a1a",
        "link":   "#FF3333",
    },
    "Neon Mor": {
        "accent": "#BF5FFF", "accent2": "#9400D3",
        "play":   "#2a0a4a", "play_hover": "#7B1FA2",
        "border": "#9400D3", "border_idle": "#1e1a2a",
        "link":   "#BF5FFF",
    },
    "Zümrüt": {
        "accent": "#00E676", "accent2": "#00BFA5",
        "play":   "#0a3a1a", "play_hover": "#00897B",
        "border": "#00C853", "border_idle": "#0d2a1a",
        "link":   "#00E676",
    },
}

# ─────────────────────────────────────────────────────────────────
#  YARDIMCI: Tıklanabilir / Hover Etiket
# ─────────────────────────────────────────────────────────────────
class HyperlinkLabel(ctk.CTkLabel):
    """Hover efektli, tıklanabilir link etiketi."""
    def __init__(self, master, url: str, normal_color: str = "#555555",
                 hover_color: str = "#FFFFFF", **kwargs):
        super().__init__(master, text_color=normal_color, cursor="hand2", **kwargs)
        self._url    = url
        self._normal = normal_color
        self._hover  = hover_color
        self.bind("<Button-1>", lambda _e: webbrowser.open(self._url))
        self.bind("<Enter>",    lambda _e: self.configure(text_color=self._hover))
        self.bind("<Leave>",    lambda _e: self.configure(text_color=self._normal))


# ─────────────────────────────────────────────────────────────────
#  ANA PENCERE
# ─────────────────────────────────────────────────────────────────
class WardenClient(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("ᴡᴀʀᴅᴇɴᴍᴄ ᴄʟɪᴇɴᴛ v5.5")
        self.geometry("1150x760")
        self.minsize(920, 620)
        self.configure(fg_color="#0a0a0a")

        # .ico varsa uygula, yoksa sessizce geç
        if os.path.exists("icon.ico"):
            try:
                self.iconbitmap("icon.ico")
            except Exception:
                pass

        self.console_expanded = False
        self._anim_after      = None
        self._play_pulse      = None

        self.settings = {
            "username":  "",
            "ram":       4,
            "skin_path": "Seçilmedi",
            "mc_path":   MRPSMC_PATH,
            "theme":     "Altın (Varsayılan)",
        }
        self.load_settings()
        self._theme = THEMES[self.settings.get("theme", "Altın (Varsayılan)")]

        self.setup_ui()
        self.after(300, self.start_username_animation)
        self.after(800, self.start_play_pulse)

    # ─────────────────────────────────────────
    #  UI KURULUMU
    # ─────────────────────────────────────────
    def setup_ui(self):
        # Sütunlar eşit ağırlıkta; footer için ikinci satır sabit
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)

        self._build_console_panel()
        self._build_menu_panel()
        self._build_footer()

    # ── Konsol Paneli ──────────────────────────────────────────────
    def _build_console_panel(self):
        T = self._theme

        self.console_frame = ctk.CTkFrame(
            self, fg_color="#0d0d0d", corner_radius=14,
            border_width=1, border_color="#1a1a1a")
        self.console_frame.grid(row=0, column=0,
                                sticky="nsew", padx=(12, 6), pady=(12, 4))
        self.console_frame.grid_rowconfigure(1, weight=1)
        self.console_frame.grid_columnconfigure(0, weight=1)

        # Başlık barı
        c_header = ctk.CTkFrame(self.console_frame, fg_color="#111111",
                                height=40, corner_radius=10)
        c_header.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 0))
        c_header.grid_columnconfigure(0, weight=1)
        c_header.grid_propagate(False)

        ctk.CTkLabel(c_header, text="⚡  KONSOL",
                     font=("Consolas", 13, "bold"),
                     text_color=T["accent"]).grid(row=0, column=0,
                                                   sticky="w", padx=14)
        self.expand_btn = ctk.CTkButton(
            c_header, text="⛶  Büyüt", width=94, height=26,
            fg_color="#222222", hover_color="#444444",
            font=("Consolas", 11, "bold"),
            command=self.toggle_console)
        self.expand_btn.grid(row=0, column=1, padx=8, pady=6)

        # Metin kutusu
        self.console_box = ctk.CTkTextbox(
            self.console_frame, font=("Consolas", 12),
            fg_color="#060606", text_color="#CCCCCC",
            wrap="word",
            scrollbar_button_color="#222222",
            scrollbar_button_hover_color="#444444")
        self.console_box.grid(row=1, column=0, sticky="nsew", padx=8, pady=(6, 8))

        for tag, color in {
            "red":    "#FF4444",
            "green":  "#44FF88",
            "white":  "#BBBBBB",
            "yellow": "#FFD700",
            "cyan":   "#00D4FF",
        }.items():
            self.console_box.tag_config(tag, foreground=color)

        self.log("WardenMC Client Başlatıldı.", "green")
        self.log("Sistem hazır — sunucuya bağlanmak için OYNA'ya bas.", "yellow")

    # ── Menü Paneli ────────────────────────────────────────────────
    def _build_menu_panel(self):
        T = self._theme

        self.menu_frame = ctk.CTkFrame(
            self, fg_color="#111111", corner_radius=14,
            border_width=1, border_color="#1e1e1e")
        self.menu_frame.grid(row=0, column=1,
                             sticky="nsew", padx=(6, 12), pady=(12, 4))
        self.menu_frame.grid_columnconfigure(0, weight=1)
        self.menu_frame.grid_rowconfigure(3, weight=1)

        # Logo
        logo_f = ctk.CTkFrame(self.menu_frame, fg_color="transparent")
        logo_f.grid(row=0, column=0, pady=(22, 8))
        ctk.CTkLabel(logo_f, text="WARDENMC",
                     font=("Bahnschrift", 32, "bold"),
                     text_color=T["accent"]).pack()
        ctk.CTkLabel(logo_f, text="CLIENT  v5.5",
                     font=("Bahnschrift", 11),
                     text_color="#444444").pack()

        # Kullanıcı Adı
        self.user_frame = ctk.CTkFrame(
            self.menu_frame, fg_color="#161616", corner_radius=12,
            border_width=2, border_color=T["accent"])
        self.user_frame.grid(row=1, column=0, padx=22, pady=(4, 8), sticky="ew")

        ctk.CTkLabel(self.user_frame, text="👤  KULLANICI ADI",
                     font=("Bahnschrift", 10, "bold"),
                     text_color="#555555").pack(pady=(10, 2))

        self.user_entry = ctk.CTkEntry(
            self.user_frame,
            placeholder_text="Kullanıcı adını gir...",
            height=42, font=("Bahnschrift", 15, "bold"),
            fg_color="#0c0c0c", border_color=T["border_idle"],
            text_color="white")
        self.user_entry.pack(padx=12, pady=(0, 12), fill="x")
        self.user_entry.insert(0, self.settings["username"])
        self.user_entry.bind("<KeyRelease>", lambda _e: self._update_play_btn_state())

        # OYNA Butonu
        self.play_btn = ctk.CTkButton(
            self.menu_frame, text="▶   OYNA",
            command=self.start_launch,
            fg_color=T["play"], hover_color=T["play_hover"],
            font=("Bahnschrift", 23, "bold"),
            height=68, corner_radius=14,
            border_width=2, border_color=T["border"])
        self.play_btn.grid(row=2, column=0, padx=22, pady=(4, 8), sticky="ew")
        self._update_play_btn_state()

        # Skin Alanı (Sürükle & Bırak / Tıkla)
        self.skin_outer = ctk.CTkFrame(
            self.menu_frame, fg_color="#0d0d0d",
            corner_radius=12, border_width=2, border_color="#2a2a2a")
        self.skin_outer.grid(row=3, column=0, padx=22, pady=(0, 8), sticky="nsew")
        self.skin_outer.grid_rowconfigure(0, weight=1)
        self.skin_outer.grid_columnconfigure(0, weight=1)

        skin_inner = ctk.CTkFrame(self.skin_outer, fg_color="transparent")
        skin_inner.grid(row=0, column=0)

        self.skin_icon_lbl = ctk.CTkLabel(
            skin_inner, text="🧍", font=("Segoe UI Emoji", 32))
        self.skin_icon_lbl.pack(pady=(14, 4))

        skin_name = (os.path.basename(self.settings['skin_path'])
                     if self.settings['skin_path'] != "Seçilmedi" else None)
        self.skin_label = ctk.CTkLabel(
            skin_inner,
            text=f"📁  {skin_name}" if skin_name
                 else "Skin sürükle & bırak\nveya tıkla seç (.png)",
            font=("Bahnschrift", 11),
            text_color="#555555", justify="center")
        self.skin_label.pack(pady=(0, 14))

        for w in (self.skin_outer, skin_inner,
                  self.skin_icon_lbl, self.skin_label):
            w.bind("<Button-1>", lambda _e: self.select_skin())
            w.bind("<Enter>",
                   lambda _e: self.skin_outer.configure(border_color=T["accent"]))
            w.bind("<Leave>",
                   lambda _e: self.skin_outer.configure(border_color="#2a2a2a"))

        if HAS_DND:
            self.skin_outer.drop_target_register(DND_FILES)
            self.skin_outer.dnd_bind("<<Drop>>", self.on_skin_drop)

        # Alt Butonlar: Ayarlar + Modlar
        bottom_f = ctk.CTkFrame(self.menu_frame, fg_color="transparent")
        bottom_f.grid(row=4, column=0, padx=22, pady=(0, 8), sticky="ew")
        bottom_f.grid_columnconfigure(0, weight=1)
        bottom_f.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            bottom_f, text="⚙  AYARLAR",
            command=self.open_settings_window,
            fg_color="#141414", hover_color="#252525",
            border_width=2, border_color="#303030",
            font=("Bahnschrift", 12, "bold"), height=42, corner_radius=10
        ).grid(row=0, column=0, padx=(0, 5), sticky="ew")

        ctk.CTkButton(
            bottom_f, text="🧩  MODLAR",
            command=self.open_mods_folder,
            fg_color="#141414", hover_color="#252525",
            border_width=2, border_color="#303030",
            font=("Bahnschrift", 12, "bold"), height=42, corner_radius=10
        ).grid(row=0, column=1, padx=(5, 0), sticky="ew")

        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(
            self.menu_frame, height=7, corner_radius=4,
            progress_color=T["accent"], fg_color="#1a1a1a")
        self.progress_bar.set(0)
        self.progress_bar.grid(row=5, column=0, padx=22, pady=(0, 14), sticky="ew")

    # ── Footer ─────────────────────────────────────────────────────
    def _build_footer(self):
        T = self._theme

        self.footer = ctk.CTkFrame(
            self, fg_color="#0a0a0a", corner_radius=0,
            border_width=1, border_color="#1a1a1a", height=36)
        self.footer.grid(row=1, column=0, columnspan=2,
                         sticky="ew", padx=0, pady=0)
        self.footer.grid_columnconfigure(1, weight=1)
        self.footer.grid_propagate(False)

        # Sol: Web Sitesi linki
        HyperlinkLabel(
            self.footer,
            url=URL_WEBSITE,
            text="🌐  Resmi Web Sitemiz",
            font=("Bahnschrift", 11),
            normal_color="#555555",
            hover_color=T["link"],
        ).grid(row=0, column=0, padx=18, pady=8, sticky="w")

        # Orta: versiyon etiketi
        ctk.CTkLabel(
            self.footer,
            text="WardenMC Client  •  v5.5",
            font=("Bahnschrift", 10),
            text_color="#2e2e2e",
        ).grid(row=0, column=1, pady=8)

        # Sağ: GitHub linki
        HyperlinkLabel(
            self.footer,
            url=URL_GITHUB,
            text="💻  GitHub (Açık Kaynak)",
            font=("Bahnschrift", 11),
            normal_color="#555555",
            hover_color=T["link"],
        ).grid(row=0, column=2, padx=18, pady=8, sticky="e")

    # ─────────────────────────────────────────
    #  KONSOL BÜYÜT / KÜÇÜLT
    # ─────────────────────────────────────────
    def toggle_console(self):
        if not self.console_expanded:
            self.menu_frame.grid_remove()
            self.console_frame.grid(row=0, column=0, columnspan=2,
                                    sticky="nsew", padx=12, pady=(12, 4))
            self.grid_columnconfigure(1, weight=0)
            self.expand_btn.configure(text="⛶  Küçült")
            self.console_expanded = True
        else:
            self.console_frame.grid(row=0, column=0,
                                    sticky="nsew", padx=(12, 6), pady=(12, 4))
            self.grid_columnconfigure(0, weight=1)
            self.grid_columnconfigure(1, weight=1)
            self.menu_frame.grid()
            self.expand_btn.configure(text="⛶  Büyüt")
            self.console_expanded = False

    # ─────────────────────────────────────────
    #  ANİMASYONLAR
    # ─────────────────────────────────────────
    def start_username_animation(self):
        T = self._theme
        pulse = [T["accent"], T["accent2"], "#FFFFFF",
                 T["accent2"], T["accent"], T["border_idle"]]

        def step(i=0):
            if i < len(pulse):
                try:
                    self.user_frame.configure(border_color=pulse[i])
                except Exception:
                    return
                self.after(120, lambda: step(i + 1))
            else:
                try:
                    self.user_frame.configure(border_color=T["accent"])
                except Exception:
                    pass
        step()

    def start_play_pulse(self):
        T = self._theme
        states = [T["border"], T["accent"], T["border"]]

        def step(i=0):
            try:
                self.play_btn.configure(border_color=states[i % len(states)])
            except Exception:
                return
            self._play_pulse = self.after(700, lambda: step(i + 1))
        step()

    # ─────────────────────────────────────────
    #  PLAY BUTON DURUMU
    # ─────────────────────────────────────────
    def _update_play_btn_state(self):
        T = self._theme
        user = self.user_entry.get().strip()
        if user:
            self.play_btn.configure(
                state="normal", text="▶   OYNA",
                fg_color=T["play"])
        else:
            self.play_btn.configure(
                state="disabled", text="⚠  Kullanıcı Adı Gir",
                fg_color="#2a2a2a")

    # ─────────────────────────────────────────
    #  AYARLAR PENCERESİ
    # ─────────────────────────────────────────
    def open_settings_window(self):
        T = self._theme
        win = ctk.CTkToplevel(self)
        win.title("⚙  Ayarlar")
        win.geometry("460x520")
        win.resizable(False, False)
        win.grab_set()
        win.configure(fg_color="#0d0d0d")

        if os.path.exists("icon.ico"):
            try:
                win.iconbitmap("icon.ico")
            except Exception:
                pass

        ctk.CTkLabel(win, text="AYARLAR",
                     font=("Bahnschrift", 22, "bold"),
                     text_color=T["accent"]).pack(pady=(18, 6))

        # RAM Slider
        ram_f = ctk.CTkFrame(win, fg_color="#161616", corner_radius=12)
        ram_f.pack(padx=20, pady=8, fill="x")
        ctk.CTkLabel(ram_f, text="🖥  RAM Miktarı",
                     font=("Bahnschrift", 13, "bold")).pack(pady=(12, 0))
        ram_lbl = ctk.CTkLabel(ram_f,
                               text=f"{self.settings['ram']} GB",
                               font=("Bahnschrift", 13),
                               text_color="#888888")
        ram_lbl.pack()

        def upd_ram(v):
            val = int(float(v))
            ram_lbl.configure(text=f"{val} GB")
            self.settings["ram"] = val

        ctk.CTkSlider(
            ram_f, from_=1, to=32, number_of_steps=31,
            command=upd_ram,
            variable=ctk.IntVar(value=self.settings["ram"])
        ).pack(padx=20, pady=(4, 14), fill="x")

        # Klasör Yolu
        path_f = ctk.CTkFrame(win, fg_color="#161616", corner_radius=12)
        path_f.pack(padx=20, pady=8, fill="x")
        ctk.CTkLabel(path_f, text="📁  Minecraft Klasör Yolu",
                     font=("Bahnschrift", 13, "bold")).pack(pady=(12, 0))
        path_row = ctk.CTkFrame(path_f, fg_color="transparent")
        path_row.pack(padx=12, pady=(6, 12), fill="x")
        path_row.grid_columnconfigure(0, weight=1)

        path_entry = ctk.CTkEntry(path_row, height=36, font=("Consolas", 11))
        path_entry.insert(0, self.settings.get("mc_path", MRPSMC_PATH))
        path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        def browse():
            folder = filedialog.askdirectory()
            if folder:
                path_entry.delete(0, "end")
                path_entry.insert(0, folder)

        ctk.CTkButton(
            path_row, text="Gözat", width=70, height=36,
            fg_color="#2a2a2a", hover_color="#444444",
            command=browse
        ).grid(row=0, column=1)

        # Tema Seçimi
        theme_f = ctk.CTkFrame(win, fg_color="#161616", corner_radius=12)
        theme_f.pack(padx=20, pady=8, fill="x")
        ctk.CTkLabel(theme_f, text="🎨  Tema",
                     font=("Bahnschrift", 13, "bold")).pack(pady=(12, 0))
        theme_var = ctk.StringVar(
            value=self.settings.get("theme", "Altın (Varsayılan)"))
        ctk.CTkOptionMenu(
            theme_f, values=list(THEMES.keys()),
            variable=theme_var, height=36,
            font=("Bahnschrift", 12)
        ).pack(padx=20, pady=(6, 14), fill="x")

        def save_close():
            self.settings["mc_path"] = path_entry.get()
            self.settings["theme"]   = theme_var.get()
            self._theme = THEMES[self.settings["theme"]]
            self.save_settings()
            self.log(
                f"Ayarlar kaydedildi  |  RAM: {self.settings['ram']} GB  "
                f"|  Tema: {self.settings['theme']}", "green")
            win.destroy()

        ctk.CTkButton(
            win, text="💾  KAYDET VE UYGULA",
            command=save_close,
            fg_color="#1a5c1a", hover_color="#2ECC40",
            font=("Bahnschrift", 14, "bold"), height=48, corner_radius=12
        ).pack(padx=20, pady=16, fill="x")

    # ─────────────────────────────────────────
    #  MODLAR KLASÖRÜ
    # ─────────────────────────────────────────
    def open_mods_folder(self):
        mods_path = os.path.join(
            self.settings.get("mc_path", MRPSMC_PATH), "mods")
        os.makedirs(mods_path, exist_ok=True)
        os.startfile(mods_path)
        self.log(f"Modlar klasörü açıldı → {mods_path}", "cyan")

    # ─────────────────────────────────────────
    #  SKİN
    # ─────────────────────────────────────────
    def on_skin_drop(self, event):
        fp = event.data.strip("{}")
        if fp.lower().endswith(".png"):
            self._set_skin(fp)
        else:
            self.log("Hata: Sadece .png desteklenir!", "red")

    def select_skin(self):
        fp = filedialog.askopenfilename(filetypes=[("PNG Files", "*.png")])
        if fp:
            self._set_skin(fp)

    def _set_skin(self, path):
        self.settings["skin_path"] = path
        name = os.path.basename(path)
        self.skin_label.configure(text=f"📁  {name}")
        self.skin_icon_lbl.configure(text="🧍")
        self.save_settings()
        self.log(f"Skin seçildi: {name}", "green")

    # ─────────────────────────────────────────
    #  AYARLAR I/O
    # ─────────────────────────────────────────
    def load_settings(self):
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    self.settings.update(json.load(f))
            except Exception:
                pass

    def save_settings(self):
        if hasattr(self, "user_entry"):
            self.settings["username"] = self.user_entry.get()
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, indent=2, ensure_ascii=False)

    # ─────────────────────────────────────────
    #  KONSOL LOG — Gelişmiş Renklendirme
    # ─────────────────────────────────────────
    def log(self, text: str, color: str = "white"):
        # Dışarıdan renk verilmemişse otomatik tespit
        if color == "white":
            lt = text.lower()
            if any(k in lt for k in ("error", "exception", "critical",
                                     "crash", "fatal", "hata")):
                color = "red"
            elif any(k in lt for k in ("warn", "uyarı")):
                color = "yellow"
            elif any(k in lt for k in ("success", "başarı", "tamamlandı",
                                       "joined", "advancement")):
                color = "green"
        self.console_box.insert("end", f"» {text}\n", color)
        self.console_box.see("end")

    # ─────────────────────────────────────────
    #  OYUN BAŞLATMA
    # ─────────────────────────────────────────
    def start_launch(self):
        user = self.user_entry.get().strip()
        if not user:
            self.log("HATA: Kullanıcı adı boş olamaz!", "red")
            return
        self.save_settings()
        threading.Thread(target=self.launch_thread, daemon=True).start()

    def download_fabric_api(self):
        mc_path     = self.settings.get("mc_path", MRPSMC_PATH)
        mods_folder = os.path.join(mc_path, "mods")
        os.makedirs(mods_folder, exist_ok=True)
        api_path    = os.path.join(mods_folder, "fabric-api.jar")

        if not os.path.exists(api_path):
            self.log("Fabric API indiriliyor...", "white")
            api_url = (
                "https://github.com/FabricMC/fabric/releases/download/"
                "0.102.0%2B1.21.1/fabric-api-0.102.0+1.21.1.jar"
            )
            try:
                urllib.request.urlretrieve(api_url, api_path)
                self.log("Fabric API başarıyla yüklendi!", "green")
            except Exception as e:
                self.log(f"Fabric API indirilemedi: {e}", "red")

    def launch_thread(self):
        user    = self.user_entry.get().strip()
        mc_path = self.settings.get("mc_path", MRPSMC_PATH)

        self.play_btn.configure(state="disabled", text="⏳  HAZIRLANIYOR...")
        os.makedirs(mc_path, exist_ok=True)

        def set_progress(v):
            try:
                self.progress_bar.set(float(v) / 100)
            except Exception:
                pass

        callback = {
            "setStatus":   lambda t: self.log(f"İniyor: {t}", "white"),
            "setProgress": set_progress,
            "setMax":      lambda v: None,
        }

        try:
            self.log(f"Minecraft {FABRIC_VERSION} + Fabric kontrol ediliyor...", "white")
            minecraft_launcher_lib.fabric.install_fabric(
                FABRIC_VERSION, mc_path, callback=callback)
            self.log("Fabric kurulumu tamamlandı!", "green")
            self.download_fabric_api()
        except Exception as e:
            self.log(f"Kurulum hatası: {e}", "red")
            self.play_btn.configure(state="normal", text="▶   OYNA")
            return

        # Skin kopyala
        if (self.settings["skin_path"] != "Seçilmedi"
                and os.path.exists(self.settings["skin_path"])):
            skin_folder = os.path.join(mc_path, "CustomSkins")
            os.makedirs(skin_folder, exist_ok=True)
            shutil.copy(self.settings["skin_path"],
                        os.path.join(skin_folder, f"{user}.png"))
            self.log("Skin aktarıldı!", "green")

        installed = minecraft_launcher_lib.utils.get_installed_versions(mc_path)
        fabric_id = next(
            (v["id"] for v in installed if "fabric" in v["id"]), None)

        if not fabric_id:
            self.log("Fabric sürümü bulunamadı — kurulum tekrar deneyin.", "red")
            self.play_btn.configure(state="normal", text="▶   OYNA")
            return

        player_uuid = str(uuid.uuid4())

        # ── JVM Argümanları ─────────────────────────────────────────────
        # Offline modda skinlerin görünmesi için Minecraft auth host'larını
        # loopback adresine yönlendiriyoruz (gerçek hesap gerekmez).
        jvm_args = [
            f"-Xmx{self.settings['ram']}G",
            "-Dminecraft.api.auth.host=http://127.0.0.1",
            "-Dminecraft.api.account.host=http://127.0.0.1",
            "-Dminecraft.api.session.host=http://127.0.0.1",
            "-Dminecraft.api.services.host=http://127.0.0.1",
        ]

        options = {
            "username":             user,
            "uuid":                 player_uuid,
            "token":                player_uuid,
            "jvmArguments":         jvm_args,
            # Launcher açılır açılmaz doğrudan sunucuya bağlan
            "quickPlayMultiplayer": "wardenmrpsmp.falix.gg:25565",
        }

        self.log("WardenMC başlatılıyor → wardenmrpsmp.falix.gg  🎮", "green")

        cmd = minecraft_launcher_lib.command.get_minecraft_command(
            fabric_id, mc_path, options)

        process = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, errors="replace")

        for line in process.stdout:
            ln = line.strip()
            if not ln:
                continue
            ll = ln.lower()
            if any(k in ll for k in ("error", "exception", "critical",
                                     "crash", "fatal", "stacktrace")):
                self.log(ln, "red")
            elif any(k in ll for k in ("warn",)):
                self.log(ln, "yellow")
            elif any(k in ll for k in ("advancement", "joined the game",
                                       "logged in")):
                self.log(ln, "green")
            else:
                self.log(ln, "white")

        process.wait()
        self.log("Oyun kapatıldı.", "red")
        self.play_btn.configure(state="normal", text="▶   OYNA")
        self._update_play_btn_state()
        self.progress_bar.set(0)


# ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = WardenClient()
    app.mainloop()