"""
🎲 Dice Rolling Simulator — Advanced Edition
A polished, feature-rich dice rolling application built with Tkinter.

Core features: Dark/Light theme, sound effects, roll history, statistics,
                save history, custom dice colors, rolling animations.

Advanced features: custom dice notation (NdX+M) supporting d4/d6/d8/d10/
                    d12/d20, drawn polygon dice faces for non-d6 types,
                    live probability histogram, named roll presets,
                    landing bounce animation, confetti burst on doubles/
                    max rolls, spacebar-to-roll shortcut, and persistent
                    settings/history saved to a local JSON file.
"""

import tkinter as tk
from tkinter import colorchooser, messagebox, filedialog
import random
import re
import json
import os
import time
import threading
import math
from datetime import datetime

# ─────────────────────────────────────────────
#  CONSTANTS & THEME DEFINITIONS
# ─────────────────────────────────────────────

DICE_UNICODE = {1: "⚀", 2: "⚁", 3: "⚂", 4: "⚃", 5: "⚄", 6: "⚅"}
MAX_HISTORY = 20
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".dice_simulator_data.json")

DIE_TYPES = [4, 6, 8, 10, 12, 20]   # supported die sides

DARK_THEME = {
    "bg":           "#0F1117",
    "surface":      "#1A1D27",
    "surface2":     "#22263A",
    "accent":       "#6C63FF",
    "accent_hover": "#8B84FF",
    "accent2":      "#FF6B6B",
    "text":         "#E8E9F3",
    "text_dim":     "#7A7D9C",
    "text_bright":  "#FFFFFF",
    "border":       "#2E3150",
    "success":      "#4ECDC4",
    "warning":      "#FFE66D",
    "dice_fg":      "#6C63FF",
    "btn_danger":   "#FF6B6B",
    "btn_neutral":  "#2E3150",
    "hist_bar":     "#6C63FF",
}

LIGHT_THEME = {
    "bg":           "#F0F2FF",
    "surface":      "#FFFFFF",
    "surface2":     "#E8EAFF",
    "accent":       "#5B52E8",
    "accent_hover": "#7B74F0",
    "accent2":      "#FF6B6B",
    "text":         "#1A1D27",
    "text_dim":     "#6B6E8E",
    "text_bright":  "#0F1117",
    "border":       "#CDD0F0",
    "success":      "#2BAD9C",
    "warning":      "#D4A000",
    "dice_fg":      "#5B52E8",
    "btn_danger":   "#E85252",
    "btn_neutral":  "#CDD0F0",
    "hist_bar":     "#5B52E8",
}

DEFAULT_PRESETS = [
    {"name": "Standard", "notation": "2d6"},
    {"name": "Advantage", "notation": "1d20"},
    {"name": "Fireball", "notation": "8d6"},
    {"name": "Stat Roll", "notation": "4d6+0"},
]

CONFETTI_COLORS = ["#FF6B6B", "#FFE66D", "#4ECDC4", "#6C63FF", "#FF9F45", "#5DE6A8"]


# ─────────────────────────────────────────────
#  DICE NOTATION ENGINE
# ─────────────────────────────────────────────

NOTATION_RE = re.compile(r"^\s*(\d{1,2})\s*d\s*(4|6|8|10|12|20)\s*([+-]\s*\d{1,3})?\s*$", re.IGNORECASE)


def parse_notation(text):
    """
    Parse dice notation like '2d6+3', '1d20', '3d10-2'.
    Returns (count, sides, modifier) or raises ValueError with a friendly message.
    """
    match = NOTATION_RE.match(text)
    if not match:
        raise ValueError(
            "Use the format NdX or NdX+M, e.g. '2d6', '1d20', '3d10+2'. "
            "Supported dice: d4, d6, d8, d10, d12, d20."
        )
    count = int(match.group(1))
    sides = int(match.group(2))
    modifier_raw = match.group(3)
    modifier = 0
    if modifier_raw:
        modifier = int(modifier_raw.replace(" ", ""))

    if count < 1 or count > 12:
        raise ValueError("Number of dice must be between 1 and 12.")
    return count, sides, modifier


def roll_notation(count, sides, modifier):
    """Roll `count` dice of `sides` faces, return (list_of_values, total)."""
    values = [random.randint(1, sides) for _ in range(count)]
    total = sum(values) + modifier
    return values, total


# ─────────────────────────────────────────────
#  SOUND ENGINE
# ─────────────────────────────────────────────

class SoundEngine:
    """Simple sound engine using Tkinter's bell with timing patterns."""
    def __init__(self, root):
        self.root = root
        self.enabled = True

    def play_roll(self):
        if not self.enabled:
            return
        def _bells():
            for _ in range(3):
                self.root.bell()
                time.sleep(0.08)
        threading.Thread(target=_bells, daemon=True).start()

    def play_result(self):
        if not self.enabled:
            return
        self.root.bell()


# ─────────────────────────────────────────────
#  PERSISTENCE LAYER
# ─────────────────────────────────────────────

def load_settings():
    """Load saved settings/history from disk. Returns dict with defaults on failure."""
    defaults = {
        "dark_mode": True,
        "dice_color": DARK_THEME["dice_fg"],
        "sound_on": True,
        "notation": "2d6",
        "presets": DEFAULT_PRESETS,
        "history": [],          # list of dicts: roll_num, sides, values, total, notation
        "roll_count": 0,
        "highest": None,
        "lowest": None,
        "total_sum": 0,
        "sum_distribution": {},  # str(total) -> count, for histogram
    }
    if not os.path.exists(SETTINGS_FILE):
        return defaults
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        defaults.update(data)
        return defaults
    except Exception:
        return defaults


def save_settings(data):
    """Persist settings/history to disk. Fails silently if disk is unavailable."""
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass  # Non-critical — app continues to work without persistence


# ─────────────────────────────────────────────
#  DICE FACE RENDERER (Canvas-drawn polygon dice)
# ─────────────────────────────────────────────

def draw_die_face(canvas, sides, value, color, size=64):
    """
    Draw a single die face on a Tkinter Canvas.
    d6 uses pip-dot layout; all other types draw a labelled polygon.
    """
    canvas.delete("all")
    cx, cy = size / 2, size / 2
    r = size / 2 - 4

    if sides == 6:
        _draw_d6_pips(canvas, value, color, size)
        return

    # Choose polygon vertex count to suggest the die type visually
    shape_sides = {4: 3, 8: 4, 10: 4, 12: 5, 20: 6}.get(sides, 6)
    points = []
    rotation_offset = -math.pi / 2 if shape_sides % 2 else 0
    for i in range(shape_sides):
        angle = rotation_offset + (2 * math.pi * i / shape_sides)
        # d10 looks better as a kite/diamond — squash vertically
        px = cx + r * math.cos(angle)
        py = cy + r * math.sin(angle)
        points.extend([px, py])

    canvas.create_polygon(points, outline=color, fill="", width=2.5,
                          joinstyle="round")
    canvas.create_text(cx, cy, text=str(value),
                       fill=color, font=("Segoe UI", int(size * 0.32), "bold"))


def _draw_d6_pips(canvas, value, color, size):
    """Draw traditional pip-dot face for a 6-sided die."""
    pad = size * 0.18
    inner = size - pad * 2
    cx, cy = size / 2, size / 2
    dot_r = size * 0.07

    positions = {
        1: [(0.5, 0.5)],
        2: [(0.25, 0.25), (0.75, 0.75)],
        3: [(0.25, 0.25), (0.5, 0.5), (0.75, 0.75)],
        4: [(0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)],
        5: [(0.25, 0.25), (0.75, 0.25), (0.5, 0.5), (0.25, 0.75), (0.75, 0.75)],
        6: [(0.25, 0.2), (0.75, 0.2), (0.25, 0.5), (0.75, 0.5), (0.25, 0.8), (0.75, 0.8)],
    }

    # rounded-rect die outline
    canvas.create_rectangle(pad * 0.6, pad * 0.6, size - pad * 0.6, size - pad * 0.6,
                            outline=color, width=2.5)

    for fx, fy in positions.get(value, []):
        px = pad + fx * inner
        py = pad + fy * inner
        canvas.create_oval(px - dot_r, py - dot_r, px + dot_r, py + dot_r,
                           fill=color, outline="")


# ─────────────────────────────────────────────
#  MAIN APPLICATION CLASS
# ─────────────────────────────────────────────

class DiceSimulator:
    def __init__(self, root):
        self.root = root
        self.root.title("🎲 Dice Rolling Simulator — Advanced Edition")
        self.root.geometry("560x880")
        self.root.resizable(False, False)

        # Centre window
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - 560) // 2
        y = (self.root.winfo_screenheight() - 880) // 2
        self.root.geometry(f"560x880+{x}+{y}")

        # ── Load persisted state ──
        saved = load_settings()
        self.dark_mode  = saved["dark_mode"]
        self.theme      = DARK_THEME if self.dark_mode else LIGHT_THEME
        self.dice_color = tk.StringVar(value=saved["dice_color"])
        self.sound_on   = saved["sound_on"]
        self.notation   = tk.StringVar(value=saved["notation"])
        self.presets    = saved["presets"]

        self.roll_count      = saved["roll_count"]
        self.highest         = saved["highest"]
        self.lowest          = saved["lowest"]
        self.total_sum       = saved["total_sum"]
        self.sum_distribution = {int(k): v for k, v in saved["sum_distribution"].items()}
        self.history = saved["history"]   # list of dicts

        self.is_rolling     = False
        self.current_values = []
        self.current_sides  = 6

        self.root.configure(bg=self.theme["bg"])
        self.sound = SoundEngine(self.root)
        self.sound.enabled = self.sound_on

        self._build_ui()
        self._bind_hover_effects()
        self._bind_shortcuts()
        self._refresh_history_box()
        self._refresh_stats_labels()
        self._redraw_histogram()

        # Save on close so history/settings persist
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ─── UI CONSTRUCTION ──────────────────────

    def _build_ui(self):
        t = self.theme
        self.main_frame = tk.Frame(self.root, bg=t["bg"])
        self.main_frame.pack(fill="both", expand=True)

        # ── Header ──────────────────────────────
        header = tk.Frame(self.main_frame, bg=t["surface"], pady=14)
        header.pack(fill="x")

        tk.Label(header, text="🎲 Dice Rolling Simulator",
                 font=("Segoe UI", 18, "bold"),
                 bg=t["surface"], fg=t["text_bright"]).pack()

        tk.Label(header, text="Roll virtual dice with realistic randomness",
                 font=("Segoe UI", 9),
                 bg=t["surface"], fg=t["text_dim"]).pack()

        toolbar = tk.Frame(header, bg=t["surface"])
        toolbar.pack(pady=(8, 0))

        self.theme_btn = self._make_pill_btn(
            toolbar, "☀  Light" if self.dark_mode else "🌙 Dark",
            self._toggle_theme, t["btn_neutral"], t["text"], width=9)
        self.theme_btn.pack(side="left", padx=4)

        self.sound_btn = self._make_pill_btn(
            toolbar, "🔊 Sound" if self.sound_on else "🔇 Muted",
            self._toggle_sound, t["btn_neutral"], t["text"], width=9)
        self.sound_btn.pack(side="left", padx=4)

        self._make_pill_btn(
            toolbar, "🎨 Color", self._pick_dice_color,
            t["btn_neutral"], t["text"], width=9).pack(side="left", padx=4)

        self._make_pill_btn(
            toolbar, "💾 Save", self._save_history,
            t["btn_neutral"], t["text"], width=9).pack(side="left", padx=4)

        # ── Dice Notation Entry ──────────────────
        notation_outer = tk.Frame(self.main_frame, bg=t["bg"], pady=10)
        notation_outer.pack(fill="x", padx=20)

        tk.Label(notation_outer, text="DICE NOTATION  (e.g. 2d6+3, 1d20, 8d6)",
                 font=("Segoe UI", 8, "bold"),
                 bg=t["bg"], fg=t["text_dim"]).pack(anchor="w", pady=(0, 6))

        entry_row = tk.Frame(notation_outer, bg=t["bg"])
        entry_row.pack(fill="x")

        self.notation_entry = tk.Entry(
            entry_row, textvariable=self.notation,
            font=("Consolas", 13, "bold"),
            bg=t["surface2"], fg=t["text"],
            insertbackground=t["text"],
            relief="flat", bd=0,
            highlightthickness=1.5,
            highlightbackground=t["border"],
            highlightcolor=t["accent"],
            justify="center",
        )
        self.notation_entry.pack(side="left", fill="x", expand=True, ipady=8)
        self.notation_entry.bind("<Return>", lambda e: self._start_roll())

        # Quick die-type buttons
        quick_row = tk.Frame(notation_outer, bg=t["bg"], pady=8)
        quick_row.pack(fill="x")
        self.quick_btns = []
        for sides in DIE_TYPES:
            btn = self._make_small_btn(
                quick_row, f"d{sides}",
                lambda s=sides: self._set_quick_die(s),
                t["btn_neutral"])
            btn.pack(side="left", padx=(0, 6))
            self.quick_btns.append(btn)

        # ── Presets ──────────────────────────────
        preset_outer = tk.Frame(self.main_frame, bg=t["bg"])
        preset_outer.pack(fill="x", padx=20, pady=(0, 4))

        preset_header = tk.Frame(preset_outer, bg=t["bg"])
        preset_header.pack(fill="x")
        tk.Label(preset_header, text="PRESETS",
                 font=("Segoe UI", 8, "bold"),
                 bg=t["bg"], fg=t["text_dim"]).pack(side="left")
        self._make_small_btn(preset_header, "+ Save current", self._save_preset,
                             t["btn_neutral"]).pack(side="right")

        self.preset_row = tk.Frame(preset_outer, bg=t["bg"], pady=6)
        self.preset_row.pack(fill="x")
        self._refresh_preset_buttons()

        # ── Dice Display Area ────────────────────
        dice_container = tk.Frame(self.main_frame, bg=t["surface"],
                                  pady=18, padx=10)
        dice_container.pack(fill="x", padx=20, pady=(4, 0))

        # Canvas row that holds however many dice canvases are needed
        self.dice_canvas_frame = tk.Frame(dice_container, bg=t["surface"])
        self.dice_canvas_frame.pack()
        self.dice_canvases = []

        self.total_var = tk.StringVar(value="Enter notation and roll!")
        self.total_label = tk.Label(
            dice_container, textvariable=self.total_var,
            font=("Segoe UI", 13, "bold"),
            bg=t["surface"], fg=t["accent"])
        self.total_label.pack(pady=(12, 0))

        self.breakdown_var = tk.StringVar(value="")
        self.breakdown_label = tk.Label(
            dice_container, textvariable=self.breakdown_var,
            font=("Consolas", 9),
            bg=t["surface"], fg=t["text_dim"])
        self.breakdown_label.pack(pady=(2, 0))

        # Confetti overlay canvas (transparent-ish, sits over dice area)
        self.confetti_canvas = tk.Canvas(
            dice_container, width=480, height=0,
            bg=t["surface"], highlightthickness=0, bd=0)
        # height grows only during a confetti burst; kept at 0 normally

        self._render_dice_canvases(1, 6)

        # ── Roll Button ──────────────────────────
        roll_frame = tk.Frame(self.main_frame, bg=t["bg"], pady=12)
        roll_frame.pack()

        self.roll_btn = tk.Button(
            roll_frame, text="🎲  Roll Dice   (Space)",
            font=("Segoe UI", 13, "bold"),
            bg=t["accent"], fg="#ffffff",
            activebackground=t["accent_hover"],
            activeforeground="#ffffff",
            relief="flat", bd=0,
            padx=28, pady=10,
            cursor="hand2",
            command=self._start_roll
        )
        self.roll_btn.pack()

        # ── Statistics Panel ─────────────────────
        stats_outer = tk.Frame(self.main_frame, bg=t["bg"])
        stats_outer.pack(fill="x", padx=20, pady=(4, 0))

        tk.Label(stats_outer, text="STATISTICS",
                 font=("Segoe UI", 8, "bold"),
                 bg=t["bg"], fg=t["text_dim"]).pack(anchor="w", pady=(0, 4))

        stats_grid = tk.Frame(stats_outer, bg=t["bg"])
        stats_grid.pack(fill="x")

        self.stat_vars = {
            "Rolls":    tk.StringVar(value="0"),
            "Highest":  tk.StringVar(value="—"),
            "Lowest":   tk.StringVar(value="—"),
            "Average":  tk.StringVar(value="—"),
        }
        self.stat_frames = {}

        for i, (key, var) in enumerate(self.stat_vars.items()):
            card = tk.Frame(stats_grid, bg=t["surface2"], padx=8, pady=6)
            card.grid(row=0, column=i, padx=(0, 6) if i < 3 else 0, sticky="nsew")
            stats_grid.columnconfigure(i, weight=1)

            tk.Label(card, text=key.upper(),
                     font=("Segoe UI", 7, "bold"),
                     bg=t["surface2"], fg=t["text_dim"]).pack()
            tk.Label(card, textvariable=var,
                     font=("Segoe UI", 14, "bold"),
                     bg=t["surface2"], fg=t["success"]).pack()
            self.stat_frames[key] = card

        # ── Probability Histogram ────────────────
        hist_chart_outer = tk.Frame(self.main_frame, bg=t["bg"], pady=8)
        hist_chart_outer.pack(fill="x", padx=20)

        chart_header = tk.Frame(hist_chart_outer, bg=t["bg"])
        chart_header.pack(fill="x")
        tk.Label(chart_header, text="ROLL DISTRIBUTION",
                 font=("Segoe UI", 8, "bold"),
                 bg=t["bg"], fg=t["text_dim"]).pack(side="left")

        self.histogram_canvas = tk.Canvas(
            hist_chart_outer, height=90,
            bg=t["surface2"], highlightthickness=0, bd=0)
        self.histogram_canvas.pack(fill="x", pady=(4, 0))

        # ── History Panel ────────────────────────
        hist_outer = tk.Frame(self.main_frame, bg=t["bg"])
        hist_outer.pack(fill="x", padx=20, pady=(10, 0))

        hist_header = tk.Frame(hist_outer, bg=t["bg"])
        hist_header.pack(fill="x", pady=(0, 4))

        tk.Label(hist_header, text="ROLL HISTORY",
                 font=("Segoe UI", 8, "bold"),
                 bg=t["bg"], fg=t["text_dim"]).pack(side="left")

        self._make_small_btn(hist_header, "Clear", self._clear_history,
                             t["btn_danger"]).pack(side="right", padx=(4, 0))
        self._make_small_btn(hist_header, "Reset Stats", self._reset_stats,
                             t["btn_neutral"]).pack(side="right")

        list_frame = tk.Frame(hist_outer, bg=t["border"], bd=1, relief="flat")
        list_frame.pack(fill="x")

        self.history_box = tk.Listbox(
            list_frame, font=("Consolas", 10),
            bg=t["surface"], fg=t["text"],
            selectbackground=t["accent"], selectforeground="#fff",
            borderwidth=0, highlightthickness=0,
            activestyle="none", height=6, relief="flat"
        )
        scrollbar = tk.Scrollbar(list_frame, orient="vertical",
                                  command=self.history_box.yview)
        self.history_box.config(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.history_box.pack(side="left", fill="both", expand=True, padx=4, pady=4)

        # ── Bottom Exit Button ───────────────────
        bottom = tk.Frame(self.main_frame, bg=t["bg"], pady=8)
        bottom.pack()
        self._make_pill_btn(
            bottom, "✕  Exit", self._on_close,
            t["btn_danger"], "#fff", width=10).pack()

        self._all_widgets_refs = {
            "header": header, "toolbar": toolbar,
            "notation_outer": notation_outer, "entry_row": entry_row,
            "quick_row": quick_row,
            "preset_outer": preset_outer, "preset_header": preset_header,
            "preset_row": self.preset_row,
            "dice_container": dice_container, "roll_frame": roll_frame,
            "stats_outer": stats_outer, "stats_grid": stats_grid,
            "hist_chart_outer": hist_chart_outer, "chart_header": chart_header,
            "hist_outer": hist_outer, "hist_header": hist_header,
            "list_frame": list_frame, "bottom": bottom,
        }

    def _make_pill_btn(self, parent, text, cmd, bg, fg, width=None):
        kw = dict(
            text=text, command=cmd, font=("Segoe UI", 9, "bold"),
            bg=bg, fg=fg, activebackground=self.theme["accent"],
            activeforeground="#fff", relief="flat", bd=0,
            padx=10, pady=4, cursor="hand2",
        )
        if width:
            kw["width"] = width
        return tk.Button(parent, **kw)

    def _make_small_btn(self, parent, text, cmd, bg):
        return tk.Button(
            parent, text=text, command=cmd, font=("Segoe UI", 8),
            bg=bg, fg=self.theme["text"],
            activebackground=self.theme["accent"], activeforeground="#fff",
            relief="flat", bd=0, padx=8, pady=2, cursor="hand2"
        )

    # ─── DICE CANVAS RENDERING ────────────────

    def _render_dice_canvases(self, count, sides):
        """(Re)build the row of dice canvases for the given count/sides."""
        for c in self.dice_canvases:
            c.destroy()
        self.dice_canvases.clear()

        size = 64 if count <= 4 else max(40, int(64 * 4 / count))

        for _ in range(count):
            canvas = tk.Canvas(
                self.dice_canvas_frame, width=size, height=size,
                bg=self.theme["surface"], highlightthickness=0, bd=0)
            canvas.pack(side="left", padx=6)
            draw_die_face(canvas, sides, 1, self.dice_color.get(), size)
            self.dice_canvases.append(canvas)

        self.current_sides = sides
        self.current_values = [1] * count

    # ─── HOVER EFFECTS ────────────────────────

    def _bind_hover_effects(self):
        self._bind_hover(self.roll_btn, self.theme["accent"], self.theme["accent_hover"])

    def _bind_hover(self, widget, normal_bg, hover_bg):
        widget.bind("<Enter>", lambda e: widget.config(bg=hover_bg))
        widget.bind("<Leave>", lambda e: widget.config(bg=normal_bg))

    # ─── KEYBOARD SHORTCUTS ───────────────────

    def _bind_shortcuts(self):
        self.root.bind("<space>", self._on_space)

    def _on_space(self, event):
        # Don't hijack space while the user is typing in the notation entry
        if self.root.focus_get() is self.notation_entry:
            return
        self._start_roll()

    # ─── QUICK DIE / PRESETS ──────────────────

    def _set_quick_die(self, sides):
        """Set notation entry to '1d{sides}' for fast single-die rolling."""
        self.notation.set(f"1d{sides}")

    def _refresh_preset_buttons(self):
        for w in self.preset_row.winfo_children():
            w.destroy()
        for preset in self.presets:
            btn = self._make_small_btn(
                self.preset_row, preset["name"],
                lambda n=preset["notation"]: self.notation.set(n),
                self.theme["surface2"])
            btn.pack(side="left", padx=(0, 6))

    def _save_preset(self):
        text = self.notation.get().strip()
        try:
            parse_notation(text)
        except ValueError as e:
            messagebox.showwarning("Invalid notation", str(e))
            return

        # Simple inline naming dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Save Preset")
        dialog.configure(bg=self.theme["surface"])
        dialog.geometry("280x140")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text=f"Save '{text}' as:",
                 font=("Segoe UI", 10, "bold"),
                 bg=self.theme["surface"], fg=self.theme["text"]).pack(pady=(16, 8))

        name_var = tk.StringVar()
        entry = tk.Entry(dialog, textvariable=name_var, font=("Segoe UI", 11),
                         justify="center", relief="flat",
                         bg=self.theme["surface2"], fg=self.theme["text"],
                         insertbackground=self.theme["text"])
        entry.pack(pady=4, padx=20, fill="x", ipady=4)
        entry.focus_set()

        def confirm():
            name = name_var.get().strip() or text
            self.presets.append({"name": name, "notation": text})
            self._refresh_preset_buttons()
            dialog.destroy()

        tk.Button(dialog, text="Save", command=confirm,
                 font=("Segoe UI", 9, "bold"),
                 bg=self.theme["accent"], fg="#fff",
                 relief="flat", bd=0, padx=16, pady=6,
                 cursor="hand2").pack(pady=12)
        entry.bind("<Return>", lambda e: confirm())

    # ─── ROLL LOGIC ───────────────────────────

    def _start_roll(self):
        if self.is_rolling:
            return

        text = self.notation.get().strip()
        try:
            count, sides, modifier = parse_notation(text)
        except ValueError as e:
            messagebox.showwarning("Invalid dice notation", str(e))
            return

        self.is_rolling = True
        self.roll_btn.config(state="disabled", text="Rolling…")
        self.sound.play_roll()

        # Rebuild canvases if die count/type changed
        if len(self.dice_canvases) != count or self.current_sides != sides:
            self._render_dice_canvases(count, sides)

        self._pending_modifier = modifier
        self._pending_count = count
        self._pending_sides = sides
        self._animate_roll(steps=12, delay=55)

    def _animate_roll(self, steps, delay):
        if steps > 0:
            for canvas in self.dice_canvases:
                fake_val = random.randint(1, self._pending_sides)
                size = int(canvas["width"])
                draw_die_face(canvas, self._pending_sides, fake_val,
                             self.dice_color.get(), size)
            self.root.after(delay, lambda: self._animate_roll(steps - 1, delay))
        else:
            self._finish_roll()

    def _finish_roll(self):
        count, sides, modifier = self._pending_count, self._pending_sides, self._pending_modifier
        values, total = roll_notation(count, sides, modifier)
        self.current_values = values

        # Draw final faces, then bounce them
        for i, canvas in enumerate(self.dice_canvases):
            size = int(canvas["width"])
            draw_die_face(canvas, sides, values[i], self.dice_color.get(), size)
        self._bounce_dice()

        # Total + breakdown text
        notation_text = self.notation.get().strip()
        self.total_var.set(f"Total: {total}")
        mod_str = f" {'+' if modifier >= 0 else ''}{modifier}" if modifier else ""
        self.breakdown_var.set(f"{notation_text}  →  [{', '.join(map(str, values))}]{mod_str}")

        # ── Statistics ──
        self.roll_count += 1
        self.total_sum  += total
        if self.highest is None or total > self.highest:
            self.highest = total
        if self.lowest is None or total < self.lowest:
            self.lowest = total
        self.sum_distribution[total] = self.sum_distribution.get(total, 0) + 1
        self._refresh_stats_labels()
        self._redraw_histogram()

        # ── History ──
        entry = {
            "roll_num": self.roll_count, "notation": notation_text,
            "sides": sides, "values": values, "modifier": modifier, "total": total
        }
        self.history.insert(0, entry)
        if len(self.history) > MAX_HISTORY:
            self.history = self.history[:MAX_HISTORY]
        self._refresh_history_box()

        # ── Celebration: doubles or max possible roll ──
        is_max = all(v == sides for v in values) and count >= 1
        is_doubles = count >= 2 and len(set(values)) == 1
        if is_max or is_doubles:
            self._fire_confetti()

        self.sound.play_result()
        self.roll_btn.config(state="normal", text="🎲  Roll Dice   (Space)")
        self.is_rolling = False

    def _bounce_dice(self):
        """Quick squash-and-grow bounce on landing, purely via padding tweaks."""
        frames = [2, -2, 1, 0]
        def step(i):
            if i >= len(frames):
                return
            for canvas in self.dice_canvases:
                canvas.pack_configure(pady=(frames[i] + 6, 0))
            self.root.after(45, lambda: step(i + 1))
        step(0)

    # ─── CONFETTI EFFECT ──────────────────────

    def _fire_confetti(self):
        canvas = self.confetti_canvas
        canvas.pack(pady=(8, 0))
        canvas.config(height=70)
        canvas.delete("all")

        particles = []
        width = 480
        for _ in range(28):
            x = random.randint(10, width - 10)
            y = random.randint(-10, 10)
            color = random.choice(CONFETTI_COLORS)
            size = random.randint(4, 8)
            vy = random.uniform(2.5, 5)
            vx = random.uniform(-1.5, 1.5)
            pid = canvas.create_rectangle(x, y, x + size, y + size,
                                          fill=color, outline="")
            particles.append([pid, vx, vy])

        def animate(frame=0):
            if frame >= 18:
                canvas.delete("all")
                canvas.config(height=0)
                canvas.pack_forget()
                return
            for p in particles:
                pid, vx, vy = p
                canvas.move(pid, vx, vy)
            self.root.after(35, lambda: animate(frame + 1))

        animate()

    # ─── STATS / HISTORY REFRESH ──────────────

    def _refresh_stats_labels(self):
        self.stat_vars["Rolls"].set(str(self.roll_count))
        self.stat_vars["Highest"].set(str(self.highest) if self.highest is not None else "—")
        self.stat_vars["Lowest"].set(str(self.lowest) if self.lowest is not None else "—")
        avg = (self.total_sum / self.roll_count) if self.roll_count else None
        self.stat_vars["Average"].set(f"{avg:.1f}" if avg is not None else "—")

    def _refresh_history_box(self):
        self.history_box.delete(0, "end")
        for entry in self.history:
            vals = "+".join(map(str, entry["values"]))
            mod = entry["modifier"]
            mod_str = f"{'+' if mod >= 0 else ''}{mod}" if mod else ""
            line = f"  #{entry['roll_num']:>3}  {entry['notation']:<8} [{vals}]{mod_str} = {entry['total']}"
            self.history_box.insert("end", line)

    def _redraw_histogram(self):
        canvas = self.histogram_canvas
        canvas.delete("all")
        canvas.update_idletasks()
        width = canvas.winfo_width() or 480
        height = 90

        if not self.sum_distribution:
            canvas.create_text(width / 2, height / 2, text="Roll a few dice to see your distribution",
                               fill=self.theme["text_dim"], font=("Segoe UI", 9))
            return

        sums = sorted(self.sum_distribution.keys())
        max_count = max(self.sum_distribution.values())
        bar_width = max(6, (width - 20) / max(len(sums), 1) - 4)
        x = 10

        for s in sums:
            count = self.sum_distribution[s]
            bar_height = (count / max_count) * (height - 28)
            y0 = height - 18
            y1 = y0 - bar_height
            canvas.create_rectangle(x, y1, x + bar_width, y0,
                                    fill=self.theme["hist_bar"], outline="")
            canvas.create_text(x + bar_width / 2, height - 8, text=str(s),
                               fill=self.theme["text_dim"], font=("Segoe UI", 7))
            x += bar_width + 4

    # ─── CONTROLS ─────────────────────────────

    def _clear_history(self):
        self.history.clear()
        self.history_box.delete(0, "end")

    def _reset_stats(self):
        self.roll_count = 0
        self.highest = None
        self.lowest = None
        self.total_sum = 0
        self.sum_distribution = {}
        self._refresh_stats_labels()
        self._redraw_histogram()

    def _toggle_sound(self):
        self.sound.enabled = not self.sound.enabled
        self.sound_on = self.sound.enabled
        self.sound_btn.config(text="🔊 Sound" if self.sound.enabled else "🔇 Muted")

    def _pick_dice_color(self):
        color = colorchooser.askcolor(title="Choose Dice Color",
                                      color=self.dice_color.get())[1]
        if color:
            self.dice_color.set(color)
            for idx, canvas in enumerate(self.dice_canvases):
                size = int(canvas["width"])
                val = self.current_values[idx] if idx < len(self.current_values) else 1
                draw_die_face(canvas, self.current_sides, val, color, size)

    def _save_history(self):
        if not self.history:
            messagebox.showinfo("Nothing to save", "Roll some dice first before saving history.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=f"dice_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write("🎲 Dice Rolling Simulator — Roll History\n")
            f.write(f"Saved: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 44 + "\n\n")
            for entry in reversed(self.history):
                vals = "+".join(map(str, entry["values"]))
                mod = entry["modifier"]
                mod_str = f"{'+' if mod >= 0 else ''}{mod}" if mod else ""
                f.write(f"#{entry['roll_num']:>3}  {entry['notation']:<8} "
                        f"[{vals}]{mod_str} = {entry['total']}\n")
            f.write("\n--- Statistics ---\n")
            f.write(f"Total Rolls : {self.roll_count}\n")
            f.write(f"Highest     : {self.highest if self.highest is not None else '—'}\n")
            f.write(f"Lowest      : {self.lowest if self.lowest is not None else '—'}\n")
            avg_txt = f"{self.total_sum/self.roll_count:.2f}" if self.roll_count else "—"
            f.write(f"Average     : {avg_txt}\n")
        messagebox.showinfo("Saved ✓", f"History saved to:\n{path}")

    # ─── THEME TOGGLE ─────────────────────────

    def _toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self.theme = DARK_THEME if self.dark_mode else LIGHT_THEME
        self.theme_btn.config(text="☀  Light" if self.dark_mode else "🌙 Dark")

        default_colors = {DARK_THEME["dice_fg"], LIGHT_THEME["dice_fg"]}
        if self.dice_color.get() in default_colors:
            self.dice_color.set(self.theme["dice_fg"])

        self._apply_theme()

    def _apply_theme(self):
        t = self.theme
        self.root.configure(bg=t["bg"])
        self.main_frame.configure(bg=t["bg"])
        refs = self._all_widgets_refs

        for key in ["notation_outer", "entry_row", "quick_row", "preset_outer",
                    "preset_header", "preset_row", "roll_frame", "stats_outer",
                    "stats_grid", "hist_chart_outer", "chart_header",
                    "hist_outer", "hist_header", "bottom"]:
            refs[key].configure(bg=t["bg"])

        refs["header"].configure(bg=t["surface"])
        refs["toolbar"].configure(bg=t["surface"])
        refs["dice_container"].configure(bg=t["surface"])
        refs["list_frame"].configure(bg=t["border"])

        for w in refs["header"].winfo_children():
            if isinstance(w, tk.Label):
                is_title = "18" in str(w.cget("font"))
                w.configure(bg=t["surface"], fg=t["text_bright"] if is_title else t["text_dim"])

        for key in ["notation_outer", "stats_outer", "hist_header", "chart_header", "preset_header"]:
            for w in refs[key].winfo_children():
                if isinstance(w, tk.Label):
                    w.configure(bg=t["bg"], fg=t["text_dim"])

        for key, card in self.stat_frames.items():
            card.configure(bg=t["surface2"])
            children = card.winfo_children()
            children[0].configure(bg=t["surface2"], fg=t["text_dim"])
            children[1].configure(bg=t["surface2"], fg=t["success"])

        self.history_box.configure(bg=t["surface"], fg=t["text"], selectbackground=t["accent"])
        self.histogram_canvas.configure(bg=t["surface2"])
        self.confetti_canvas.configure(bg=t["surface"])

        self.notation_entry.configure(bg=t["surface2"], fg=t["text"],
                                       insertbackground=t["text"],
                                       highlightbackground=t["border"],
                                       highlightcolor=t["accent"])

        for btn in self.quick_btns:
            btn.configure(bg=t["btn_neutral"], fg=t["text"])

        self._refresh_preset_buttons()

        self.roll_btn.configure(bg=t["accent"], fg="#fff", activebackground=t["accent_hover"])
        self._bind_hover(self.roll_btn, t["accent"], t["accent_hover"])

        for w in refs["toolbar"].winfo_children():
            if isinstance(w, tk.Button):
                w.configure(bg=t["btn_neutral"], fg=t["text"], activebackground=t["accent"])

        for w in refs["hist_header"].winfo_children():
            if isinstance(w, tk.Button):
                is_clear = "Clear" in w.cget("text")
                w.configure(bg=t["btn_danger"] if is_clear else t["btn_neutral"], fg=t["text"])

        for idx, canvas in enumerate(self.dice_canvases):
            canvas.configure(bg=t["surface"])
            size = int(canvas["width"])
            val = self.current_values[idx] if idx < len(self.current_values) else 1
            draw_die_face(canvas, self.current_sides, val, self.dice_color.get(), size)

        self.total_label.configure(bg=t["surface"], fg=t["accent"])
        self.breakdown_label.configure(bg=t["surface"], fg=t["text_dim"])

        self._redraw_histogram()

    # ─── PERSISTENCE ON CLOSE ─────────────────

    def _on_close(self):
        data = {
            "dark_mode": self.dark_mode,
            "dice_color": self.dice_color.get(),
            "sound_on": self.sound.enabled,
            "notation": self.notation.get(),
            "presets": self.presets,
            "history": self.history,
            "roll_count": self.roll_count,
            "highest": self.highest,
            "lowest": self.lowest,
            "total_sum": self.total_sum,
            "sum_distribution": {str(k): v for k, v in self.sum_distribution.items()},
        }
        save_settings(data)
        self.root.destroy()


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────

def main():
    root = tk.Tk()
    try:
        root.iconbitmap(default="")
    except Exception:
        pass
    app = DiceSimulator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
