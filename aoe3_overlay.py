"""
AoE3 DE — Build Order Overlay
==============================
Requiere Python 3.8+  (ya viene en Windows/Mac/Linux)
Instalar dependencias:   pip install tkinter   (normalmente ya viene incluido)

Ejecutar:
  python aoe3_overlay.py

- Se queda SIEMPRE encima de otros programas (incluso el juego)
- Arrastra desde la barra del título para mover
- Teclas: Espacio = play/pausa | ← → = paso anterior/siguiente
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json
import os
import threading
import time

# ─────────────────────────────────────────
#  DATOS INICIALES
# ─────────────────────────────────────────
SAVE_FILE = os.path.join(os.path.expanduser("~"), "aoe3_buildorder.json")

DEFAULT_CIVS = {
    "Británicos": {
        "icon": "🏴",
        "steps": [
            {"age": "I",  "tag": "food",     "text": "5 aldeanos a COMIDA (caza). El resto a MADERA para mansiones y mercado."},
            {"age": "I",  "tag": "research",  "text": "Investiga la 1ra mejora de MADERA en el Mercado."},
            {"age": "I",  "tag": "gold",      "text": "Pon 1–2 aldeanos en ORO → investiga 1ra mejora de caza en Mercado."},
            {"age": "I",  "tag": "card",      "text": "1ra CARTA: Ranching — permite crear vacas en el Corral de Ganado."},
            {"age": "I",  "tag": "build",     "text": "Construir en orden: Casa → Mercado → Casa → Corral de Ganado."},
            {"age": "I",  "tag": "food",      "text": "Con el corral listo, llevar aldeanos a COMIDA. Mantén 5–7 en madera."},
            {"age": "I",  "tag": "build",     "text": "Construye 2do Corral de Ganado. Pon 3–5 en oro y 3–5 en madera → meta: 150 oro + 150 madera."},
            {"age": "I",  "tag": "research",  "text": "Con 150 madera + 150 oro: investiga SELECTIVE BREEDING (engorde) en el Corral."},
            {"age": "I",  "tag": "food",      "text": "Con 20 vacas: deja solo 4 en comida. El resto a madera + mansiones (lejos de corrales)."},
            {"age": "I",  "tag": "card",      "text": "2da CARTA: Stockyards — vacas engordan más rápido."},
            {"age": "I",  "tag": "card",      "text": "3ra CARTA: TEAM Wool Staple Ports — todo el ganado del equipo engorda más rápido."},
            {"age": "I",  "tag": "card",      "text": "4ta CARTA: Fulling Mills — aldeanos recolectan del ganado mucho más rápido."},
            {"age": "I",  "tag": "food",      "text": "Quita aldeanos de la caza → a cosechar VACAS. Reduce algunos de madera también."},
            {"age": "I",  "tag": "age",       "text": "Con 800 de comida: avanza a EDAD II (+2 aldeanos). Investiga Placer Mines + envía 20 Tinas."},
            {"age": "I",  "tag": "build",     "text": "Durante la transición: construye 3 CORRALES PARA OVEJAS y entrena las 30 ovejas."},
            {"age": "II", "tag": "age",       "text": "En Edad II: avanza a EDAD III de inmediato con bono de +400 madera."},
            {"age": "II", "tag": "research",  "text": "Investiga Amalgamation (2da mejora de oro) y Log Flume (2da mejora de madera)."},
            {"age": "II", "tag": "wood",      "text": "Mantén aldeanos en madera hasta 800 de madera. Luego transición a ORO."},
            {"age": "II", "tag": "gold",      "text": "Distribuye aldeanos en varias minas de oro. La 1ra se agota cuando engordan las ovejas."},
        ]
    },
    "Alemanes":      {"icon": "⚜", "steps": []},
    "Franceses":     {"icon": "⚜", "steps": []},
    "Españoles":     {"icon": "⚜", "steps": []},
    "Portugueses":   {"icon": "⚜", "steps": []},
    "Holandeses":    {"icon": "⚜", "steps": []},
    "Rusos":         {"icon": "⚜", "steps": []},
    "Otomanos":      {"icon": "⚜", "steps": []},
    "Suecos":        {"icon": "⚜", "steps": []},
    "Indios":        {"icon": "⚜", "steps": []},
    "Japoneses":     {"icon": "⚜", "steps": []},
    "Chinos":        {"icon": "⚜", "steps": []},
    "Aztecas":       {"icon": "⚜", "steps": []},
    "Haudenosaunee": {"icon": "⚜", "steps": []},
    "Lakota":        {"icon": "⚜", "steps": []},
    "Incas":         {"icon": "⚜", "steps": []},
}

TAG_COLORS = {
    "food":     ("#d4840a", "#2a1a00"),
    "wood":     ("#3ab870", "#001a08"),
    "gold":     ("#d4c020", "#1a1600"),
    "build":    ("#6a7ad4", "#0a0a1a"),
    "research": ("#c060c0", "#1a001a"),
    "card":     ("#d47030", "#1a0a00"),
    "age":      ("#d06060", "#1a1010"),
    "general":  ("#aaaaaa", "#0d0d0d"),
}

TAG_LABELS = {
    "food":     "🍖 COMIDA",
    "wood":     "🪵 MADERA",
    "gold":     "💰 ORO",
    "build":    "🏗 CONSTRUIR",
    "research": "🔬 INVESTIGAR",
    "card":     "🃏 CARTA",
    "age":      "⭐ AVANZAR EDAD",
    "general":  "📋 ORDEN",
}

AGE_COLORS = {"I": "#c8a45a", "II": "#88c0d0", "III": "#a3be8c"}

# ─────────────────────────────────────────
#  APP
# ─────────────────────────────────────────
class AoE3Overlay:
    def __init__(self):
        self.civs = self.load_data()
        self.current_civ = "Británicos"
        self.current_step = 0
        self.playing = False
        self.speed = 3
        self.timer_thread = None
        self.stop_event = threading.Event()

        self.root = tk.Tk()
        self.root.title("AoE3 Build Order")
        self.root.geometry("420x300+100+100")
        self.root.configure(bg="#0c0804")
        self.root.attributes("-topmost", True)       # SIEMPRE ENCIMA
        self.root.overrideredirect(True)              # Sin barra de título del SO
        self.root.attributes("-alpha", 0.95)          # Ligera transparencia

        self._drag_x = 0
        self._drag_y = 0

        self.build_ui()
        self.render_step()
        self.root.bind("<KeyPress>", self.on_key)
        self.root.focus_force()

    # ── DRAG ──────────────────────────────
    def start_drag(self, event):
        self._drag_x = event.x_root - self.root.winfo_x()
        self._drag_y = event.y_root - self.root.winfo_y()

    def do_drag(self, event):
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    # ── UI ────────────────────────────────
    def build_ui(self):
        BG    = "#0c0804"
        HDR   = "#1a0f04"
        GOLD  = "#c8a45a"
        LGOLD = "#f0c060"
        BROWN = "#5a3e1e"
        DIM   = "#7a5c2e"

        # ── HEADER BAR ──
        self.header = tk.Frame(self.root, bg=HDR, height=38, cursor="fleur")
        self.header.pack(fill="x")
        self.header.bind("<ButtonPress-1>",   self.start_drag)
        self.header.bind("<B1-Motion>",        self.do_drag)
        self.header.pack_propagate(False)

        tk.Label(self.header, text="⚔ AoE3 DE — Build Order",
                 bg=HDR, fg=GOLD, font=("Courier", 9, "bold")).pack(side="left", padx=8, pady=8)

        # Close + minimize buttons
        btn_frame = tk.Frame(self.header, bg=HDR)
        btn_frame.pack(side="right", padx=4)
        btn_frame.bind("<ButtonPress-1>", self.start_drag)
        btn_frame.bind("<B1-Motion>",     self.do_drag)

        tk.Button(btn_frame, text="–", bg=HDR, fg=DIM, bd=0,
                  font=("Courier", 11), cursor="hand2",
                  command=self.minimize,
                  activebackground="#2a1a08", activeforeground=GOLD).pack(side="left", padx=2)
        tk.Button(btn_frame, text="✕", bg=HDR, fg="#d06060", bd=0,
                  font=("Courier", 11), cursor="hand2",
                  command=self.on_close,
                  activebackground="#2a1010", activeforeground="#ff8080").pack(side="left", padx=2)

        # ── CIV SELECTOR ──
        civ_bar = tk.Frame(self.root, bg="#150d04", pady=3)
        civ_bar.pack(fill="x", padx=6)

        tk.Label(civ_bar, text="Civilización:", bg="#150d04",
                 fg=DIM, font=("Courier", 8)).pack(side="left", padx=(0,4))

        self.civ_var = tk.StringVar(value=self.current_civ)
        civ_names = list(self.civs.keys())
        self.civ_menu = ttk.Combobox(civ_bar, textvariable=self.civ_var,
                                     values=civ_names, state="readonly",
                                     font=("Courier", 9), width=16)
        self.civ_menu.pack(side="left")
        self.civ_menu.bind("<<ComboboxSelected>>", self.on_civ_change)

        self.age_lbl = tk.Label(civ_bar, text="EDAD I", bg="#2a1a08",
                                fg=GOLD, font=("Courier", 8, "bold"),
                                padx=6, pady=1, relief="flat")
        self.age_lbl.pack(side="left", padx=6)

        self.step_lbl = tk.Label(civ_bar, text="1 / 1", bg="#150d04",
                                 fg=DIM, font=("Courier", 8))
        self.step_lbl.pack(side="right", padx=4)

        # ── TAG LABEL ──
        self.tag_lbl = tk.Label(self.root, text="", bg="#2a1a00",
                                fg="#d4840a", font=("Courier", 8, "bold"),
                                padx=8, pady=2, anchor="w")
        self.tag_lbl.pack(fill="x", padx=6, pady=(4, 0))

        # ── STEP TEXT ──
        text_frame = tk.Frame(self.root, bg=BG)
        text_frame.pack(fill="both", expand=True, padx=6, pady=4)

        self.step_text = tk.Text(text_frame, bg="#100a04", fg="#e8d5a3",
                                 font=("Courier", 11), wrap="word",
                                 relief="flat", bd=0,
                                 height=4, padx=8, pady=6,
                                 cursor="arrow", state="disabled",
                                 highlightthickness=1,
                                 highlightbackground=BROWN,
                                 highlightcolor=GOLD)
        self.step_text.pack(fill="both", expand=True)
        self.step_text.tag_configure("bold", foreground=LGOLD,
                                     font=("Courier", 11, "bold"))

        # ── TIMER BAR ──
        timer_frame = tk.Frame(self.root, bg=BG, height=4)
        timer_frame.pack(fill="x", padx=6)
        timer_frame.pack_propagate(False)
        self.timer_bg = tk.Frame(timer_frame, bg="#2a1a08", height=4)
        self.timer_bg.pack(fill="both")
        self.timer_fill = tk.Frame(self.timer_bg, bg=GOLD, height=4)
        self.timer_fill.place(relwidth=1.0, relheight=1.0)

        # ── NAV BUTTONS ──
        nav = tk.Frame(self.root, bg=BG, pady=4)
        nav.pack(fill="x", padx=6)

        btn_cfg = dict(bg="#2a1a08", fg=GOLD, font=("Courier", 9),
                       relief="flat", bd=0, cursor="hand2",
                       activebackground="#3d2810", activeforeground=LGOLD,
                       padx=8, pady=3)

        self.btn_prev = tk.Button(nav, text="◀ Ant", command=self.prev_step, **btn_cfg)
        self.btn_prev.pack(side="left")

        self.btn_play = tk.Button(nav, text="▶  INICIAR",
                                  command=self.toggle_play,
                                  bg="#3d2810", fg=LGOLD,
                                  font=("Courier", 9, "bold"),
                                  relief="flat", bd=0, cursor="hand2",
                                  activebackground="#5a3e1e", activeforeground=LGOLD,
                                  padx=12, pady=3)
        self.btn_play.pack(side="left", expand=True, fill="x", padx=4)

        self.btn_next = tk.Button(nav, text="Sig ▶", command=self.next_step, **btn_cfg)
        self.btn_next.pack(side="right")

        # ── SPEED + EDIT ──
        bottom = tk.Frame(self.root, bg=BG, pady=2)
        bottom.pack(fill="x", padx=6, pady=(0, 5))

        tk.Label(bottom, text="Vel:", bg=BG, fg=DIM,
                 font=("Courier", 8)).pack(side="left")

        self.speed_var = tk.IntVar(value=self.speed)
        speed_sl = tk.Scale(bottom, from_=1, to=5, orient="horizontal",
                            variable=self.speed_var,
                            command=self.on_speed_change,
                            bg=BG, fg=GOLD, troughcolor="#2a1a08",
                            highlightthickness=0, bd=0,
                            sliderrelief="flat", length=100,
                            font=("Courier", 7))
        speed_sl.pack(side="left", padx=2)

        self.speed_lbl = tk.Label(bottom, text="3s", bg=BG, fg=GOLD,
                                  font=("Courier", 8), width=3)
        self.speed_lbl.pack(side="left")

        # Opacity
        tk.Label(bottom, text=" Opac:", bg=BG, fg=DIM,
                 font=("Courier", 8)).pack(side="left", padx=(6,0))
        self.opacity_var = tk.DoubleVar(value=0.95)
        tk.Scale(bottom, from_=0.3, to=1.0, orient="horizontal",
                 resolution=0.05, variable=self.opacity_var,
                 command=self.on_opacity_change,
                 bg=BG, fg=GOLD, troughcolor="#2a1a08",
                 highlightthickness=0, bd=0,
                 sliderrelief="flat", length=70,
                 font=("Courier", 7)).pack(side="left", padx=2)

        tk.Button(bottom, text="✎ Editar", command=self.open_edit,
                  bg="#0a0a1a", fg="#6a7ad4",
                  font=("Courier", 8), relief="flat", bd=0,
                  cursor="hand2",
                  activebackground="#10102a", activeforeground="#9090ff",
                  padx=6, pady=2).pack(side="right")

    # ── RENDER ────────────────────────────
    def render_step(self):
        steps = self.civs[self.current_civ]["steps"]

        if not steps:
            self._set_text("Sin instrucciones. Pulsa ✎ Editar para agregar pasos.")
            self.tag_lbl.config(text="📋 ORDEN", bg="#0d0d0d", fg="#aaaaaa")
            self.age_lbl.config(text="EDAD I")
            self.step_lbl.config(text="0 / 0")
            self._set_timer(1.0)
            return

        if self.current_step >= len(steps): self.current_step = len(steps) - 1
        if self.current_step < 0:           self.current_step = 0

        s = steps[self.current_step]
        tag = s.get("tag", "general")
        fg_col, bg_col = TAG_COLORS.get(tag, TAG_COLORS["general"])
        tag_text = TAG_LABELS.get(tag, "📋 ORDEN")

        self.tag_lbl.config(text=tag_text, bg=bg_col, fg=fg_col)

        age = s.get("age", "I")
        age_col = AGE_COLORS.get(age, "#c8a45a")
        self.age_lbl.config(text=f"EDAD {age}", fg=age_col)
        self.step_lbl.config(text=f"{self.current_step+1} / {len(steps)}")

        self._set_text(s["text"])

        self.btn_prev.config(state="normal" if self.current_step > 0 else "disabled")
        self.btn_next.config(state="normal" if self.current_step < len(steps)-1 else "disabled")

    def _set_text(self, raw_text):
        """Render text, convirtiendo **..** en bold."""
        self.step_text.config(state="normal")
        self.step_text.delete("1.0", "end")
        # Parse básico de <strong>...</strong>
        import re
        parts = re.split(r'<strong>(.*?)</strong>', raw_text)
        for i, part in enumerate(parts):
            if i % 2 == 0:
                self.step_text.insert("end", part)
            else:
                self.step_text.insert("end", part, "bold")
        self.step_text.config(state="disabled")

    def _set_timer(self, fraction):
        self.timer_fill.place(relwidth=max(0.0, min(1.0, fraction)), relheight=1.0)

    # ── PLAY / PAUSE ──────────────────────
    def toggle_play(self):
        if self.playing:
            self.stop_play()
        else:
            steps = self.civs[self.current_civ]["steps"]
            if not steps:
                return
            if self.current_step >= len(steps) - 1:
                self.current_step = 0
                self.render_step()
            self.playing = True
            self.btn_play.config(text="⏸  PAUSAR")
            self.stop_event.clear()
            self.timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
            self.timer_thread.start()

    def stop_play(self):
        self.playing = False
        self.stop_event.set()
        self.btn_play.config(text="▶  INICIAR")
        self._set_timer(1.0)

    def _timer_loop(self):
        total = self.speed
        steps_n = 100
        interval = total / steps_n
        for i in range(steps_n, -1, -1):
            if self.stop_event.is_set():
                return
            self.root.after(0, self._set_timer, i / steps_n)
            time.sleep(interval)
        if not self.stop_event.is_set():
            self.root.after(0, self._auto_advance)

    def _auto_advance(self):
        if not self.playing:
            return
        steps = self.civs[self.current_civ]["steps"]
        if self.current_step < len(steps) - 1:
            self.current_step += 1
            self.render_step()
            self.stop_event.clear()
            self.timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
            self.timer_thread.start()
        else:
            self.stop_play()
            self.btn_play.config(text="↺  REINICIAR")
            self._set_timer(0.0)

    def prev_step(self):
        self.stop_play()
        if self.current_step > 0:
            self.current_step -= 1
            self.render_step()

    def next_step(self):
        self.stop_play()
        steps = self.civs[self.current_civ]["steps"]
        if self.current_step < len(steps) - 1:
            self.current_step += 1
            self.render_step()

    # ── EVENTS ────────────────────────────
    def on_civ_change(self, event=None):
        self.current_civ = self.civ_var.get()
        self.stop_play()
        self.current_step = 0
        self.render_step()

    def on_speed_change(self, val):
        self.speed = int(float(val))
        self.speed_lbl.config(text=f"{self.speed}s")

    def on_opacity_change(self, val):
        self.root.attributes("-alpha", float(val))

    def on_key(self, event):
        if event.keysym == "space":
            self.toggle_play()
        elif event.keysym == "Right":
            self.next_step()
        elif event.keysym == "Left":
            self.prev_step()
        elif event.keysym == "Escape":
            self.on_close()

    def minimize(self):
        self.root.iconify()

    def on_close(self):
        if messagebox.askyesno("Salir", "¿Cerrar el overlay?", parent=self.root):
            self.stop_event.set()
            self.root.destroy()

    # ── EDIT WINDOW ───────────────────────
    def open_edit(self):
        win = tk.Toplevel(self.root)
        win.title(f"Editar pasos — {self.current_civ}")
        win.geometry("480x400")
        win.configure(bg="#0c0804")
        win.attributes("-topmost", True)

        BG    = "#0c0804"
        HDR   = "#1a0f04"
        GOLD  = "#c8a45a"
        LGOLD = "#f0c060"
        BROWN = "#5a3e1e"
        DIM   = "#7a5c2e"

        steps = self.civs[self.current_civ]["steps"]

        tk.Label(win, text=f"Pasos de {self.current_civ}",
                 bg=HDR, fg=GOLD, font=("Courier", 10, "bold"),
                 padx=8, pady=6).pack(fill="x")

        # Lista de pasos actuales
        list_frame = tk.Frame(win, bg=BG)
        list_frame.pack(fill="both", expand=True, padx=8, pady=6)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        self.steps_listbox = tk.Listbox(list_frame, bg="#100a04", fg="#e8d5a3",
                                        font=("Courier", 9), selectbackground=BROWN,
                                        selectforeground=LGOLD, relief="flat", bd=0,
                                        yscrollcommand=scrollbar.set, height=10)
        self.steps_listbox.pack(fill="both", expand=True)
        scrollbar.config(command=self.steps_listbox.yview)

        def refresh_list():
            self.steps_listbox.delete(0, "end")
            for i, s in enumerate(steps):
                tag = TAG_LABELS.get(s.get("tag","general"), "")
                self.steps_listbox.insert("end",
                    f"[{s.get('age','I')}] {tag[:8]:8s} {s['text'][:48]}...")

        refresh_list()

        # Botón borrar seleccionado
        def delete_selected():
            sel = self.steps_listbox.curselection()
            if not sel:
                return
            idx = sel[0]
            if messagebox.askyesno("Borrar", f"¿Borrar el paso {idx+1}?", parent=win):
                steps.pop(idx)
                refresh_list()
                self.render_step()

        tk.Button(win, text="✕ Borrar paso seleccionado",
                  command=delete_selected,
                  bg="#1a1010", fg="#d06060",
                  font=("Courier", 9), relief="flat", bd=0,
                  cursor="hand2", padx=8, pady=3).pack(pady=2)

        tk.Label(win, text="─" * 60, bg=BG, fg=BROWN).pack()

        # Formulario nuevo paso
        form = tk.Frame(win, bg=BG, padx=8)
        form.pack(fill="x", pady=4)

        tk.Label(form, text="Nuevo paso:", bg=BG, fg=GOLD,
                 font=("Courier", 9)).grid(row=0, column=0, sticky="w", pady=2)

        txt_entry = tk.Text(form, bg="#100a04", fg="#e8d5a3",
                            font=("Courier", 10), relief="flat", bd=1,
                            height=3, width=46,
                            highlightbackground=BROWN, highlightthickness=1)
        txt_entry.grid(row=1, column=0, columnspan=3, sticky="ew", pady=2)

        sel_row = tk.Frame(form, bg=BG)
        sel_row.grid(row=2, column=0, columnspan=3, sticky="w", pady=2)

        tk.Label(sel_row, text="Tipo:", bg=BG, fg=DIM,
                 font=("Courier", 8)).pack(side="left")
        tag_var = tk.StringVar(value="general")
        tag_opts = list(TAG_LABELS.keys())
        ttk.Combobox(sel_row, textvariable=tag_var,
                     values=tag_opts, state="readonly",
                     font=("Courier", 9), width=10).pack(side="left", padx=4)

        tk.Label(sel_row, text="Edad:", bg=BG, fg=DIM,
                 font=("Courier", 8)).pack(side="left")
        age_var = tk.StringVar(value="I")
        ttk.Combobox(sel_row, textvariable=age_var,
                     values=["I","II","III"], state="readonly",
                     font=("Courier", 9), width=4).pack(side="left", padx=4)

        def add_step():
            text = txt_entry.get("1.0", "end").strip()
            if not text:
                return
            steps.append({"age": age_var.get(), "tag": tag_var.get(), "text": text})
            txt_entry.delete("1.0", "end")
            refresh_list()
            self.current_step = len(steps) - 1
            self.render_step()

        tk.Button(sel_row, text="+ Agregar",
                  command=add_step,
                  bg="#001a08", fg="#3ab870",
                  font=("Courier", 9), relief="flat", bd=0,
                  cursor="hand2", padx=8, pady=2).pack(side="left", padx=6)

        # Guardar
        save_row = tk.Frame(win, bg=BG)
        save_row.pack(fill="x", padx=8, pady=6)

        def save_and_close():
            self.save_data()
            win.destroy()

        tk.Button(save_row, text="💾 Guardar y cerrar",
                  command=save_and_close,
                  bg="#2a1a08", fg=GOLD,
                  font=("Courier", 9, "bold"), relief="flat", bd=0,
                  cursor="hand2", padx=12, pady=4).pack(side="right")

    # ── SAVE / LOAD ───────────────────────
    def save_data(self):
        try:
            data = {civ: {"steps": info["steps"]}
                    for civ, info in self.civs.items()}
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar:\n{e}")

    def load_data(self):
        civs = {k: {"icon": v["icon"], "steps": list(v["steps"])}
                for k, v in DEFAULT_CIVS.items()}
        try:
            if os.path.exists(SAVE_FILE):
                with open(SAVE_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                for civ, data in saved.items():
                    if civ in civs:
                        civs[civ]["steps"] = data.get("steps", [])
        except Exception:
            pass
        return civs

    # ── RUN ───────────────────────────────
    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()


# ─────────────────────────────────────────
if __name__ == "__main__":
    app = AoE3Overlay()
    app.run()
