"""
app.py
------
Interface gráfica (Tkinter) para escolher dispositivo de entrada, saída,
tamanho de buffer, sample rate e canais, e então iniciar/parar o motor
de áudio (engine.AudioEngine).

Pensado para ser compilado em um único .exe com PyInstaller, incluindo
o plugin VST3 como dado embutido. Veja o bloco de comentários no final
do arquivo com o comando de build sugerido.
"""

import threading
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, colorchooser

import pystray
from PIL import Image, ImageDraw

from engine import (
    AudioEngine,
    BUFFER_SIZE_OPTIONS,
    SAMPLE_RATE_OPTIONS,
    CHANNEL_OPTIONS,
    resource_path,
)
import config
import startup
from monitor import Monitor

# Caminho do ícone (.ico) usado na janela e na barra de tarefas.
# resource_path garante que funcione tanto rodando como .py quanto
# dentro do .exe compilado pelo PyInstaller.
ICON_PATH = resource_path("assets/icon.ico")


def create_tray_image(color: str):
    image = Image.new("RGB", (64, 64), color="black")
    d = ImageDraw.Draw(image)
    d.rectangle((16, 16, 48, 48), fill=color)
    return image


class DaCapyMicApp:
    def __init__(self, root: tk.Tk, saved_settings=None):
        self.root = root
        self.engine = AudioEngine()
        self.monitor = Monitor()
        self.tray_icon = None
        self.test_owns_filter = False
        self.test_pending = False

        root.title("DaCapyMic 1.0 - Einstellungen")
        root.resizable(True, True)
        root.minsize(650, 540)
        root.protocol("WM_DELETE_WINDOW", self.on_close_window)
        self._set_window_icon()

        self.saved_settings = saved_settings if saved_settings is not None else config.load_settings()

        self._build_ui()
        self._load_devices()
        self._apply_saved_settings()
        self.starting = False
        self.auto_pending = False
        self.tabs.select(0)
        self.filter_update_job = None
        for var in (self.gate_var, self.threshold_var, self.gain_var, *self.dynamics_vars.values()):
            var.trace_add("write", self._schedule_filter_update)
        if self.autostart_var.get() in ("hidden", "active"):
            try:
                if not startup.is_enabled(): startup.set_enabled(True)
            except OSError as e:
                self.status_var.set(str(e))
        if "--after-install" in sys.argv or ("--autostart" in sys.argv and self.autostart_var.get() == "hidden") or self.autostart_var.get() == "active":
            self.auto_pending = True
            self.root.after(1500, self._auto_start)

    def _auto_start(self):
        self._load_devices()
        self._apply_saved_settings()
        inputs = list(self.input_combo["values"])
        outputs = list(self.output_combo["values"])
        saved_input = self.saved_settings.get("input_device")
        saved_output = self.saved_settings.get("output_device")
        if not saved_input:
            try:
                import sounddevice as sd
                name = sd.query_devices(kind="input")["name"]
                matches = [x for x in inputs if x == name and "cable" not in x.lower()]
                saved_input = matches[0] if matches else None
            except Exception:
                pass
        if not saved_output:
            saved_output = next((x for x in outputs if "cable input" in x.lower()), None)
        if saved_input in inputs and saved_output in outputs:
            self.input_device_var.set(saved_input)
            self.output_device_var.set(saved_output)
            self.on_start()
        else:
            self.auto_pending = False
            self.root.deiconify()
            self.status_var.set("Bitte Audiogeräte auswählen und starten.")

    def update_startup(self):
        previous = self.saved_settings.get("autostart_mode", "off")
        try:
            startup.set_enabled(self.autostart_var.get() != "off")
            if not self.save_preferences():
                startup.set_enabled(previous != "off")
                self.autostart_var.set(previous)
        except Exception as e:
            self.autostart_var.set(previous)
            messagebox.showerror("Autostart", str(e))

    def save_preferences(self):
        try:
            settings = self._current_settings()
            config.save_settings(settings)
            self.saved_settings = settings
            return True
        except OSError as e:
            messagebox.showerror("Speicherfehler", str(e))
            return False

    def _set_controls(self, enabled):
        for combo in (self.input_combo, self.output_combo, self.buffer_combo,
                      self.samplerate_combo, self.channels_combo):
            combo.config(state="readonly" if enabled else "disabled")
        self.gate_check.config(state="normal")
        for combo in (self.threshold_combo, self.gain_combo, *self.dynamics_combos):
            combo.config(state="readonly")
        for check in self.dynamics_checks:
            check.config(state="normal")


    # ------------------------------------------------------------------ #
    # Ícone da janela
    # ------------------------------------------------------------------ #
    def _set_window_icon(self):
        """
        Troca o ícone padrão do Tkinter (a "folhinha") pelo ícone do app.
        iconbitmap espera um arquivo .ico e funciona de forma nativa no
        Windows (título da janela + barra de tarefas).
        """
        try:
            self.root.iconbitmap(ICON_PATH)
        except Exception:
            # Se o arquivo não existir ou o SO não suportar .ico
            # (ex.: Linux/Mac), simplesmente mantém o ícone padrão
            # em vez de travar o app.
            pass

    # ------------------------------------------------------------------ #
    # UI
    # ------------------------------------------------------------------ #
    def save_appearance(self):
        settings = dict(self.saved_settings)
        settings.update(theme=self.theme_var.get(), accent=self.accent_var.get(), appearance_seen=self.appearance_seen)
        try:
            config.save_settings(settings)
            self.saved_settings = settings
        except OSError as error:
            messagebox.showerror("Speicherfehler", str(error), parent=self.root)

    def choose_accent(self, value):
        self.accent_var.set(value)
        self._apply_theme()
        self.save_appearance()

    def custom_accent(self):
        _, color = colorchooser.askcolor(color=self.current_accent, parent=self.root, title="Akzentfarbe wählen")
        if color:
            self.choose_accent(color)

    def _apply_theme(self):
        mode = self.theme_var.get()
        dark = mode != "Hell"
        if mode == "System":
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
                    dark = not bool(winreg.QueryValueEx(key, "AppsUseLightTheme")[0])
            except OSError:
                pass
            except ImportError:
                pass
        bg, panel, fg, muted, accent = ("#111318", "#20252e", "#edf1f5", "#aab5c4", "#69dfb0") if dark else ("#f0f3f5", "#ffffff", "#17232d", "#52616e", "#167b59")
        choice = self.accent_var.get()
        if choice == "Neutral":
            choice = "#a1a1aa" if dark else "#52525b"
        if choice == "System":
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\DWM") as key:
                    value = winreg.QueryValueEx(key, "AccentColor")[0]
                choice = f"#{value & 255:02x}{(value >> 8) & 255:02x}{(value >> 16) & 255:02x}"
            except (OSError, ImportError, TypeError):
                choice = accent
        if choice.startswith("#") and len(choice) == 7:
            try:
                int(choice[1:], 16)
                accent = choice
            except ValueError:
                pass
        self.current_accent = accent
        rgb = [int(accent[i:i+2],16)/255 for i in (1,3,5)]
        lum = sum(w*(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4) for w,v in zip((.2126,.7152,.0722),rgb))
        ink = "#111111" if lum > .18 else "#ffffff"
        self.root.configure(bg=bg)
        st = ttk.Style(self.root)
        st.theme_use("clam")
        st.configure(".", background=bg, foreground=fg, font=("Segoe UI", 10))
        st.configure("TFrame", background=bg)
        st.configure("TLabel", background=bg, foreground=fg)
        st.configure("Title.TLabel", font=("Segoe UI", 24, "bold"), foreground=accent)
        st.configure("Muted.TLabel", foreground=muted)
        for state, color in {"Status": muted, "ActiveStatus": "#4ade80" if dark else "#15803d", "ErrorStatus": "#f87171" if dark else "#b91c1c", "PendingStatus": "#fbbf24" if dark else "#92400e"}.items():
            st.configure(state + ".TLabel", background=bg, foreground=color, font=("Segoe UI", 11, "bold"))
        st.configure("TLabelframe", background=bg, bordercolor=panel, padding=12)
        st.configure("TLabelframe.Label", background=bg, foreground=accent, font=("Segoe UI", 11, "bold"))
        st.configure("TButton", background=panel, foreground=fg, padding=8, bordercolor=panel)
        st.map("TButton", background=[("active", accent)], foreground=[("disabled", muted), ("active", ink)])
        st.configure("Accent.TButton", background=accent, foreground=ink)
        st.configure("TCheckbutton", background=bg, foreground=fg, indicatorcolor=panel, padding=4)
        st.map("TCheckbutton", background=[("active", bg)], foreground=[("disabled", muted)], indicatorcolor=[("selected", accent)])
        st.configure("TCombobox", fieldbackground=panel, background=panel, foreground=fg, arrowcolor=fg, padding=5)
        st.map("TCombobox", fieldbackground=[("readonly", panel), ("disabled", bg)], foreground=[("disabled", muted), ("readonly", fg)], selectbackground=[("readonly", panel)], selectforeground=[("readonly", fg)])
        self.root.option_add("*TCombobox*Listbox.background", panel)
        self.root.option_add("*TCombobox*Listbox.foreground", fg)
        self.root.option_add("*TCombobox*Listbox.selectBackground", accent)
        self.root.option_add("*TCombobox*Listbox.selectForeground", ink)
        st.configure("TRadiobutton", background=bg, foreground=fg, indicatorcolor=panel)
        st.map("TRadiobutton", background=[("active", bg)], indicatorcolor=[("selected", accent)])
        st.configure("Horizontal.TProgressbar", background=accent, troughcolor=panel)
        for value, button in getattr(self, "accent_buttons", {}).items():
            button.configure(relief="sunken" if value == self.accent_var.get() else "raised", bd=3 if value == self.accent_var.get() else 1)
        st.configure("TNotebook", background=bg, borderwidth=0)
        st.configure("TNotebook.Tab", background=panel, foreground=fg, padding=(22, 10))
        st.map("TNotebook.Tab", background=[("selected", accent)], foreground=[("selected", ink)], padding=[("selected", (22, 10)), ("!selected", (22, 10))], expand=[("selected", (0, 0, 0, 0)), ("!selected", (0, 0, 0, 0))])

    def _update_status_color(self, *_):
        status = self.status_var.get()
        style = ("ActiveStatus" if status == "Aktiv" else
                 "PendingStatus" if status.startswith("Audiofilter wird gestartet") else
                 "Status" if status == "Gestoppt" else "ErrorStatus")
        self.status_label.configure(style=style + ".TLabel")

    def _build_ui(self):
        self.theme_var = tk.StringVar(value=self.saved_settings.get("theme", "System"))
        self.accent_var = tk.StringVar(value=self.saved_settings.get("accent", "Neutral"))
        self.appearance_seen = self.saved_settings.get("appearance_seen", False)
        self._apply_theme()
        outer = ttk.Frame(self.root, padding=20)
        outer.pack(fill="both", expand=True)
        header = ttk.Frame(outer); header.pack(fill="x", pady=(0, 15))
        ttk.Label(header, text="DaCapyMic", style="Title.TLabel").pack(side="left")
        self.status_var = tk.StringVar(value="Gestoppt")
        self.status_label = ttk.Label(header, textvariable=self.status_var, style="Status.TLabel")
        self.status_label.pack(side="right")
        self.status_var.trace_add("write", self._update_status_color)
        ttk.Label(outer, text="AI Voice Enhancement  /  Version 1.0", style="Muted.TLabel").pack(anchor="w", pady=(0, 12))
        tabs = ttk.Notebook(outer); tabs.pack(fill="both", expand=True)
        audio, filters, system, test = [ttk.Frame(tabs, padding=12) for _ in range(4)]
        for page, name in zip((audio, filters, system, test), ("Audio", "Filter", "System", "Mikrofontest")):
            tabs.add(page, text=name)
        self.tabs, self.system_page = tabs, system
        def field(parent, row, label, var, values=(), width=12):
            ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=5, pady=5)
            w = ttk.Combobox(parent, textvariable=var, values=list(values), state="readonly", width=width)
            w.grid(row=row, column=1, sticky="ew", padx=5, pady=5)
            parent.columnconfigure(1, weight=1)
            return w
        def group(parent, title):
            f = ttk.LabelFrame(parent, text=title); f.pack(fill="x", pady=(0, 10)); return f
        devices = group(audio, "Audiogeräte")
        self.input_device_var, self.output_device_var = tk.StringVar(), tk.StringVar()
        self.input_combo = field(devices, 0, "Mikrofon", self.input_device_var, width=44)
        self.output_combo = field(devices, 1, "Virtuelles Audiokabel", self.output_device_var, width=44)
        ttk.Button(devices, text="Audiogeräte aktualisieren", command=self._load_devices).grid(row=2, column=1, sticky="e", pady=5)
        fmt = group(audio, "Audioformat")
        self.buffer_var = tk.IntVar(value=self.saved_settings.get("buffer_size", 512))
        self.samplerate_var = tk.IntVar(value=self.saved_settings.get("sample_rate", 48000))
        self.channels_var = tk.IntVar(value=self.saved_settings.get("channels", 2))
        self.buffer_combo = field(fmt, 0, "Buffer (Samples)", self.buffer_var, BUFFER_SIZE_OPTIONS)
        self.samplerate_combo = field(fmt, 1, "Abtastrate (Hz)", self.samplerate_var, SAMPLE_RATE_OPTIONS)
        self.channels_combo = field(fmt, 2, "Kanäle", self.channels_var, CHANNEL_OPTIONS)
        ttk.Label(audio, text="DeepFilterNet verarbeitet das Signal lokal.", style="Muted.TLabel").pack(anchor="w")
        # Two columns keep all dynamics controls visible without scrolling.
        filters.columnconfigure(0, weight=1); filters.columnconfigure(1, weight=1)
        left = ttk.Frame(filters); left.grid(row=0, column=0, sticky="nsew", padx=(0,6))
        right = ttk.Frame(filters); right.grid(row=0, column=1, sticky="nsew", padx=(6,0))
        gate = group(left, "Noise Gate")
        self.gate_var = tk.BooleanVar(value=self.saved_settings.get("gate_enabled", True))
        self.threshold_var = tk.IntVar(value=self.saved_settings.get("gate_threshold", -35))
        self.gain_var = tk.IntVar(value=self.saved_settings.get("output_gain", 0))
        self.gate_check = ttk.Checkbutton(gate, text="Aktivieren", variable=self.gate_var)
        self.gate_check.grid(row=0, column=0, columnspan=2, sticky="w")
        self.threshold_combo = field(gate, 1, "Schwelle (dB)", self.threshold_var, range(-60,-19), 6)
        comp = group(right, "Kompressor")
        limit = group(right, "Ausgang / Limiter")
        self.gain_combo = field(limit, 0, "Gain (dB)", self.gain_var, range(-12,13), 6)
        self.dynamics_vars, self.dynamics_combos, self.dynamics_checks = {}, [], []
        fields = [(gate,2,"gate_ratio","Verhältnis (:1)",3,range(1,11)), (gate,3,"gate_attack","Attack (ms)",1,[1,2,5,10]), (gate,4,"gate_release","Release (ms)",150,[50,75,100,150,200,300]), (comp,0,"compressor_enabled","Aktivieren",True,None), (comp,1,"compressor_threshold","Schwelle (dB)",-18,range(-40,1)), (comp,2,"compressor_ratio","Verhältnis (:1)",3,range(1,9)), (limit,1,"limiter_enabled","Limiter aktivieren",True,None), (limit,2,"limiter_threshold","Schwelle (dB)",-2,range(-12,0))]
        for parent,row,key,label,default,values in fields:
            var = (tk.BooleanVar if values is None else tk.IntVar)(value=self.saved_settings.get(key,default))
            self.dynamics_vars[key] = var
            if values is None:
                w = ttk.Checkbutton(parent,text=label,variable=var); w.grid(row=row,column=0,columnspan=2,sticky="w"); self.dynamics_checks.append(w)
            else:
                self.dynamics_combos.append(field(parent,row,label,var,values,6))
        ttk.Label(filters,text="Filteränderungen werden auch im laufenden Live-Test angewendet.",style="Muted.TLabel",wraplength=550).grid(row=1,column=0,columnspan=2,sticky="w",pady=8)
        options = group(system,"Autostart")
        self.autostart_var = tk.StringVar(value=self.saved_settings["autostart_mode"])
        for label, value in (("Nein", "off"), ("Unsichtbar im Hintergrund", "hidden"), ("Nur Fenster öffnen", "window"), ("Fenster öffnen und Filter starten", "active")):
            ttk.Radiobutton(options, text=label, value=value, variable=self.autostart_var, command=self.update_startup).pack(anchor="w", padx=8, pady=4)
        appearance = group(system,"Darstellung")
        theme = field(appearance,0,"Design",self.theme_var,["Dunkel","Hell","System"])
        theme.bind("<<ComboboxSelected>>",lambda event: (self._apply_theme(),self.save_appearance()))
        ttk.Label(appearance, text="Akzentfarbe").grid(row=1,column=0,sticky="w",padx=5,pady=5)
        palette = ttk.Frame(appearance)
        palette.grid(row=1,column=1,sticky="w",padx=5,pady=5)
        self.accent_buttons = {}
        for value, color in [("Neutral", "#a1a1aa"), ("Mint", "#69dfb0"), *[(c,c) for c in ("#60a5fa", "#a78bfa", "#ef6464", "#fb923c", "#f472b6", "#22d3ee", "#eab308")]]:
            button = tk.Button(palette, bg=color, activebackground=color, width=2, height=1, command=lambda v=value: self.choose_accent(v))
            button.pack(side="left",padx=2)
            self.accent_buttons[value] = button
        actions = ttk.Frame(appearance)
        actions.grid(row=2,column=1,sticky="w")
        ttk.Button(actions,text="Windows-Akzentfarbe",command=lambda: self.choose_accent("System")).pack(side="left",padx=3)
        ttk.Button(actions,text="Eigene Farbe…",command=self.custom_accent).pack(side="left",padx=3)
        self._apply_theme()
        ttk.Button(system,text="Empfohlene Filterwerte wiederherstellen",command=self._reset_filters).pack(anchor="w",pady=5)
        monitor = group(test, "Live-Abhören")
        self.mon_source = tk.StringVar()
        self.mon_target = tk.StringVar(value="Windows-Standardgerät (automatisch)")
        self.mon_mode = tk.StringVar(value="Gefiltert")
        self.mon_mode_combo = field(monitor, 0, "Signal", self.mon_mode, ["Gefiltert", "Original"])
        self.mon_source_combo = field(monitor, 1, "Aufnahmegerät", self.mon_source, width=44)
        self.mon_target_combo = field(monitor, 2, "Kopfhörer", self.mon_target, width=44)
        self.mon_mode_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_monitor())
        self.mon_volume = tk.DoubleVar(value=25)
        ttk.Label(monitor, text="Abhörlautstärke").grid(row=3,column=0,sticky="w")
        ttk.Scale(monitor, from_=0, to=100, variable=self.mon_volume, command=lambda v: setattr(self.monitor,"gain",float(v)/100)).grid(row=3,column=1,sticky="ew")
        self.mon_meter = ttk.Progressbar(monitor, maximum=100)
        self.mon_meter.grid(row=4,column=0,columnspan=2,sticky="ew",pady=8)
        self.mon_status = tk.StringVar(value="Test aus")
        ttk.Label(test,textvariable=self.mon_status).pack(anchor="w")
        ttk.Label(test,text="Kopfhörer verwenden! Gefiltert: CABLE Output wählen. Original: RODE wählen. Nie CABLE Input als Wiedergabe wählen.",wraplength=550).pack(anchor="w",pady=8)
        self.mon_start = ttk.Button(test,text="Live-Test starten",command=self.start_monitor)
        self.mon_start.pack(side="left",anchor="n",padx=4)
        ttk.Button(test,text="Test beenden",command=self.stop_monitor).pack(side="left",anchor="n",padx=4)
        ttk.Button(test,text="Geräte aktualisieren",command=self.refresh_monitor).pack(side="left",anchor="n",padx=4)
        self.refresh_monitor()
        self.root.after(100,self.update_monitor_meter)
        footer = ttk.Frame(outer); footer.pack(fill="x",pady=(12,0))
        self.start_button = ttk.Button(footer,text="Starten",style="Accent.TButton",command=self.on_start); self.start_button.pack(side="left",padx=(0,5))
        self.stop_button = ttk.Button(footer,text="Stoppen",command=self.on_stop,state="disabled"); self.stop_button.pack(side="left",padx=5)
        self.tray_button = ttk.Button(footer,text="In die Taskleiste minimieren",command=self.minimize_to_tray); self.tray_button.pack(side="left",padx=5)
        ttk.Button(footer,text="Speichern",command=self.save_preferences).pack(side="right")

    def refresh_monitor(self, stop=True):
        if stop:
            self.stop_monitor()
        try:
            self.monitor.refresh_devices()
            self.mon_inputs = self.monitor.devices("input")
            self.mon_outputs = {k:v for k,v in self.monitor.devices("output").items() if "cable" not in k.lower() and "virtual" not in k.lower()}
            self.mon_source_combo["values"] = list(self.mon_inputs)
            self.mon_target_combo["values"] = ["Windows-Standardgerät (automatisch)", *self.mon_outputs]
            needle = "cable output" if self.mon_mode.get()=="Gefiltert" else "rode"
            self.mon_source.set(next((k for k in self.mon_inputs if needle in k.lower()), ""))
            if self.mon_target.get() not in self.mon_outputs: self.mon_target.set("Windows-Standardgerät (automatisch)")
        except Exception as e:
            self.mon_status.set(str(e))

    def start_monitor(self):
        if self.starting or self.test_pending or self.monitor.input is not None:
            return
        if not self.save_preferences():
            return
        if not self.engine.is_running():
            self.test_pending = True
            self.test_owns_filter = True
            self.mon_start.config(state="disabled")
            if not self.on_start():
                self.stop_monitor()
            return
        self._open_monitor()

    def _open_monitor(self):
        try:
            source = self.mon_source.get()
            self.refresh_monitor(stop=False)
            if source in self.mon_inputs:
                self.mon_source.set(source)
            if self.mon_target.get() == "Windows-Standardgerät (automatisch)":
                target = self.monitor.default_output()
                if target not in self.mon_outputs.values():
                    raise RuntimeError("Windows-Standardgerät ist kein geeignetes Abhörgerät. Bitte Kopfhörer manuell auswählen.")
            else:
                target = self.mon_outputs[self.mon_target.get()]
            self.monitor.start(self.mon_inputs[self.mon_source.get()], target, self.samplerate_var.get())
            self.mon_status.set("Live-Test aktiv")
            self.mon_start.config(state="disabled")
            for w in (self.mon_source_combo,self.mon_target_combo,self.mon_mode_combo): w.config(state="disabled")
        except Exception as e:
            self.stop_monitor(); messagebox.showerror("Mikrofontest",str(e))

    def stop_monitor(self):
        self.monitor.stop()
        self.test_pending = False
        self.mon_status.set("Test aus")
        self.mon_start.config(state="normal")
        for w in (self.mon_source_combo,self.mon_target_combo,self.mon_mode_combo): w.config(state="readonly")
        if self.test_owns_filter and not getattr(self, "starting", False):
            self.test_owns_filter = False
            if self.engine.is_running():
                self._stop_engine()

    def update_monitor_meter(self):
        self.mon_meter["value"] = min(100,self.monitor.peak*100)
        self.root.after(100,self.update_monitor_meter)

    def _schedule_filter_update(self, *args):
        if self.filter_update_job is not None:
            self.root.after_cancel(self.filter_update_job)
        self.filter_update_job = self.root.after(200, self._apply_live_filters)

    def _apply_live_filters(self):
        self.filter_update_job = None
        if not self.engine.is_running():
            return
        settings = self._current_settings()
        try:
            self.engine.update_filters(**{key: settings[key] for key in ("gate_enabled", "gate_threshold", "output_gain", *self.dynamics_vars)})
            self.save_preferences()
        except Exception as error:
            self.status_var.set("Filteränderung fehlgeschlagen: " + str(error))

    def _reset_filters(self):
        if self.starting or self.engine.is_running():
            messagebox.showinfo("Hinweis", "Bitte zuerst den Filter stoppen."); return
        for key,var in {"gate_enabled":self.gate_var,"gate_threshold":self.threshold_var,"output_gain":self.gain_var,**self.dynamics_vars}.items():
            var.set(config.DEFAULT_SETTINGS[key])
        self.save_preferences()

    def _load_devices(self):
        try:
            inputs = AudioEngine.list_input_devices()
            outputs = AudioEngine.list_output_devices()
        except Exception as e:
            messagebox.showerror("Fehler", f"Audiogeräte konnten nicht geladen werden:\n{e}")
            return

        self.input_combo["values"] = inputs
        self.output_combo["values"] = outputs

        if inputs and self.input_device_var.get() not in inputs:
            self.input_device_var.set(inputs[0])
        if outputs and self.output_device_var.get() not in outputs:
            self.output_device_var.set(outputs[0])

    def _apply_saved_settings(self):
        """
        Se o dispositivo salvo anteriormente ainda existir na máquina,
        seleciona ele. Caso contrário, mantém o que já foi escolhido por
        padrão em _load_devices (ex.: primeiro da lista).
        """
        saved_input = self.saved_settings.get("input_device", "")
        saved_output = self.saved_settings.get("output_device", "")

        if saved_input and saved_input in self.input_combo["values"]:
            self.input_device_var.set(saved_input)

        if saved_output and saved_output in self.output_combo["values"]:
            self.output_device_var.set(saved_output)

    def _current_settings(self) -> dict:
        return {
            "input_device": self.input_device_var.get(),
            "output_device": self.output_device_var.get(),
            "buffer_size": int(self.buffer_var.get()),
            "sample_rate": int(self.samplerate_var.get()),
            "channels": int(self.channels_var.get()),
            "gate_enabled": self.gate_var.get(),
            "gate_threshold": self.threshold_var.get(),
            "output_gain": self.gain_var.get(),
            **{key: var.get() for key, var in self.dynamics_vars.items()},
            "autostart_mode": self.autostart_var.get(),
            "theme": self.theme_var.get(),
            "accent": self.accent_var.get(),
            "appearance_seen": self.appearance_seen,
        }

    # ------------------------------------------------------------------ #
    # Ações
    # ------------------------------------------------------------------ #
    def on_start(self):
        input_device = self.input_device_var.get()
        output_device = self.output_device_var.get()

        if not input_device or not output_device:
            messagebox.showwarning("Hinweis", "Bitte Ein- und Ausgabegerät auswählen.")
            return

        if self.starting or self.engine.is_running():
            return
        if not self.save_preferences():
            return False
        settings = self._current_settings()
        self.starting = True
        self._set_controls(False)
        def worker():
            try:
                self.engine.start(
                    input_device_name=input_device,
                    output_device_name=output_device,
                    buffer_size=settings["buffer_size"],
                    num_input_channels=settings["channels"],
                    num_output_channels=settings["channels"],
                    sample_rate=settings["sample_rate"],
                    gate_enabled=settings["gate_enabled"],
                    gate_threshold=settings["gate_threshold"],
                    output_gain=settings["output_gain"],
                    **{key: settings[key] for key in self.dynamics_vars},
                )
                self.root.after(0, self._on_started_ok)
            except Exception as e:
                self.root.after(0, lambda error=e: self._on_started_fail(error))

        self.status_var.set("Audiofilter wird gestartet...")
        self.start_button.config(state="disabled")
        self.root.after(0, worker)
        return True

    def _on_started_ok(self):
        self.starting = False
        self.status_var.set("Aktiv")
        self.stop_button.config(state="normal")
        self.save_preferences()
        if self.test_pending:
            self.test_pending = False
            self._open_monitor()
        elif self.test_owns_filter:
            self.stop_monitor()
        if self.auto_pending and "--autostart" in sys.argv and self.autostart_var.get() == "hidden":
            self.minimize_to_tray()
        self.auto_pending = False

    def _on_started_fail(self, error):
        self.starting = False
        self.auto_pending = False
        self._set_controls(True)
        self.root.deiconify()
        self.stop_monitor()
        self.status_var.set("Fehler")
        self.start_button.config(state="normal")
        messagebox.showerror("Startfehler", str(error))

    def on_stop(self):
        self.stop_monitor()
        self._stop_engine()

    def _stop_engine(self):
        self.engine.stop()
        self._set_controls(True)
        self.status_var.set("Gestoppt")
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")

    # ------------------------------------------------------------------ #
    # Bandeja do sistema
    # ------------------------------------------------------------------ #
    def minimize_to_tray(self):
        self.stop_monitor()
        if self.tray_icon or self.starting:
            return
        # Hide only after the tray icon has been made visible.

        color = "#22c55e" if self.engine.is_running() else "#808080"
        image = create_tray_image(color)
        menu = pystray.Menu(
            pystray.MenuItem("Einstellungen öffnen", self.restore_from_tray, default=True),
            pystray.MenuItem("Beenden", self.quit_from_tray),
        )
        self.tray_icon = pystray.Icon("DaCapyMic", image, "DaCapyMic", menu)
        import queue
        ready = queue.Queue()
        def setup(icon):
            try:
                icon.visible = True
                ready.put(True)
            except Exception:
                ready.put(False)
        icon = self.tray_icon
        def run_icon():
            try:
                icon.run(setup=setup)
            except Exception:
                ready.put(False)
        threading.Thread(target=run_icon, daemon=True).start()
        def check(attempt=0):
            if self.tray_icon is not icon:
                return
            try:
                ok = ready.get_nowait()
            except queue.Empty:
                if attempt < 50:
                    self.root.after(100, lambda: check(attempt + 1))
                    return
                ok = False
            if ok:
                self.root.withdraw()
            else:
                self.tray_icon = None
                self.root.deiconify()
                threading.Thread(target=icon.stop, daemon=True).start()
                messagebox.showwarning("Taskleiste", "Symbol konnte nicht angezeigt werden. Das Fenster bleibt offen.")
        self.root.after(100, check)

    def restore_from_tray(self, icon=None, item=None):
        if self.tray_icon:
            self.tray_icon.stop()
            self.tray_icon = None
        self.root.after(0, self.root.deiconify)

    def quit_from_tray(self, icon=None, item=None):
        if self.tray_icon:
            self.tray_icon.stop()
            self.tray_icon = None
        self.root.after(0, self._shutdown)

    def on_close_window(self):
        # Fechar a janela (X) também minimiza para a bandeja, em vez de
        # encerrar direto, para não perder o processamento em andamento.
        if self.starting:
            return
        if self.engine.is_running():
            self.minimize_to_tray()
        else:
            self._shutdown()

    def _shutdown(self):
        if self.starting:
            return
        self.save_preferences()
        self.engine.stop()
        self.monitor.stop()
        self.root.destroy()


def main():
    settings = config.load_settings()
    if "--after-install" in sys.argv:
        settings["autostart_mode"] = "active"
        config.save_settings(settings)
    if "--autostart" in sys.argv and settings.get("autostart_mode") == "off":
        return
    root = tk.Tk()
    if "--autostart" in sys.argv and settings.get("autostart_mode") == "hidden":
        root.withdraw()
    try:
        DaCapyMicApp(root, settings)
    except Exception as error:
        root.deiconify()
        messagebox.showerror("Startfehler", str(error), parent=root)
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------- #
# Como compilar em um único .exe (Windows), incluindo o plugin VST3 e os
# assets (ícone):
#
#   pyinstaller --onefile --windowed --name DaCapyMic ^
#       --icon "assets/icon.ico" ^
#       --add-data "PluginDeepFilter;PluginDeepFilter" ^
#       --add-data "assets;assets" ^
#       app.py
#
# Notas:
# - O "--add-data ORIGEM;DESTINO" usa ";" no Windows (no Linux/Mac seria ":").
# - "--icon assets/icon.ico" define o ícone do PRÓPRIO ARQUIVO .exe (o que
#   aparece no Explorer, atalhos, etc.).
# - "--add-data assets;assets" copia a pasta assets/ (incluindo icon.ico e
#   icon.png) para dentro do executável; em tempo de execução, é isso que
#   permite ao root.iconbitmap() trocar o ícone da JANELA em si — sem essa
#   linha, o app roda normalmente, mas mantém o ícone padrão do Tkinter.
# - Isso também copia toda a pasta PluginDeepFilter (incluindo o .vst3) para
#   dentro do executável; em tempo de execução, engine.resource_path() localiza
#   esses arquivos extraídos na pasta temporária do PyInstaller.
# - engine.py e config.py NÃO precisam ser incluídos manualmente: o
#   PyInstaller já rastreia os imports (import engine / import config
import startup
# (monitor module included)
#   automaticamente a partir de app.py.
# - Use --windowed para não abrir um console junto com a interface gráfica.
# ---------------------------------------------------------------------- #