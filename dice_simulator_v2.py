"""
🎲 Dice Rolling Simulator — v2
A beautifully redesigned dice rolling app built with Tkinter.

v2 UI changes:
  - Warm gold accent palette replacing purple — premium casino/tabletop feel
  - Glowing dice display with ambient radial glow drawn on canvas
  - Wider 620×900 window with generous spacing and true card sections
  - Rounded stat cards, improved typography hierarchy
  - Slimmer toolbar, cleaner label system
  - Histogram bars with rounded caps via oval-capped rectangles
  - Smoother animation (more steps, shorter delay)
  - Soft separator lines between major sections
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
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".dice_simulator_v2_data.json")

DIE_TYPES = [4, 6, 8, 10, 12, 20]

DARK_THEME = {
    "bg":           "#0B0F1A",
    "surface":      "#131829",
    "surface2":     "#1C2236",
    "surface3":     "#222840",
    "accent":       "#F0A500",
    "accent_hover": "#FFB830",
    "accent2":      "#E85C5C",
    "accent_glow":  "#F0A50044",
    "text":         "#D8DCF0",
    "text_dim":     "#606887",
    "text_bright":  "#FFFFFF",
    "border":       "#252C42",
    "success":      "#5DE8B0",
    "warning":      "#F0A500",
    "dice_fg":      "#F0A500",
    "btn_danger":   "#C0392B",
    "btn_neutral":  "#1C2236",
    "btn_neutral2": "#252C42",
    "hist_bar":     "#F0A500",
    "separator":    "#1E253A",
}

LIGHT_THEME = {
    "bg":           "#F4F5FA",
    "surface":      "#FFFFFF",
    "surface2":     "#ECEEF8",
    "surface3":     "#E0E3F5",
    "accent":       "#C07B00",
    "accent_hover": "#D98F00",
    "accent2":      "#C0392B",
    "accent_glow":  "#C07B0030",
    "text":         "#1A1E30",
    "text_dim":     "#7A7FA0",
    "text_bright":  "#0B0F1A",
    "border":       "#D0D4EA",
    "success":      "#0F9B6E",
    "warning":      "#B86000",
    "dice_fg":      "#B87800",
    "btn_danger":   "#C0392B",
    "btn_neutral":  "#ECEEF8",
    "btn_neutral2": "#D8DCF0",
    "hist_bar":     "#C07B00",
    "separator":    "#E4E7F4",
}

DEFAULT_PRESETS = [
    {"name": "Standard",  "notation": "2d6"},
    {"name": "Advantage", "notation": "1d20"},
    {"name": "Fireball",  "notation": "8d6"},
    {"name": "Stat Roll", "notation": "4d6"},
]

CONFETTI_COLORS = ["#F0A500", "#E85C5C", "#5DE8B0", "#5BA4F5", "#CF6BF5", "#FFFFFF"]

RADIUS = 10  # corner radius for pseudo-rounded rects drawn on canvas

# ─────────────────────────────────────────────
#  DICE NOTATION ENGINE
# ─────────────────────────────────────────────

NOTATION_RE = re.compile(
    r"^\s*(\d{1,2})\s*d\s*(4|6|8|10|12|20)\s*([+-]\s*\d{1,3})?\s*$",
    re.IGNORECASE,
)


def parse_notation(text):
    match = NOTATION_RE.match(text)
    if not match:
        raise ValueError(
            "Use the format NdX or NdX±M, e.g. '2d6', '1d20', '3d10+2'.\n"
            "Supported dice: d4 d6 d8 d10 d12 d20."
        )
    count = int(match.group(1))
    sides = int(match.group(2))
    modifier_raw = match.group(3)
    modifier = int(modifier_raw.replace(" ", "")) if modifier_raw else 0
    if count < 1 or count > 12:
        raise ValueError("Number of dice must be between 1 and 12.")
    return count, sides, modifier


def roll_notation(count, sides, modifier):
    values = [random.randint(1, sides) for _ in range(count)]
    total = sum(values) + modifier
    return values, total


# ─────────────────────────────────────────────
#  SOUND ENGINE
# ─────────────────────────────────────────────

class SoundEngine:
    def __init__(self, root):
        self.root = root
        self.enabled = True

    def play_roll(self):
        if not self.enabled:
            return
        def _bells():
            for _ in range(3):
                self.root.bell()
                time.sleep(0.07)
        threading.Thread(target=_bells, daemon=True).start()

    def play_result(self):
        if self.enabled:
            self.root.bell()


# ─────────────────────────────────────────────
#  PERSISTENCE LAYER
# ─────────────────────────────────────────────

def load_settings():
    defaults = {
        "dark_mode": True,
        "dice_color": DARK_THEME["dice_fg"],
        "sound_on": True,
        "notation": "2d6",
        "presets": DEFAULT_PRESETS,
        "history": [],
        "roll_count": 0,
        "highest": None,
        "lowest": None,
        "total_sum": 0,
        "sum_distribution": {},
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
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


# ─────────────────────────────────────────────
#  DICE FACE RENDERER
# ─────────────────────────────────────────────

def draw_die_face(canvas, sides, value, color, size=72):
    """Draw a single die face. d6 shows pips; others show a polygon with number."""
    canvas.delete("all")
    cx, cy = size / 2, size / 2
    r = size / 2 - 6

    # Soft glow halo behind die
    glow_r = r + 8
    for layer in range(5, 0, -1):
        alpha_hex = f"{layer * 10:02x}"
        try:
            canvas.create_oval(
                cx - glow_r + layer * 2, cy - glow_r + layer * 2,
                cx + glow_r - layer * 2, cy + glow_r - layer * 2,
                fill="", outline=color + alpha_hex, width=1,
            )
        except Exception:
            pass  # older Tk may not support hex alpha in outlines — skip silently

    if sides == 6:
        _draw_d6_pips(canvas, value, color, size)
        return

    shape_sides = {4: 3, 8: 4, 10: 4, 12: 5, 20: 6}.get(sides, 6)
    rotation_offset = -math.pi / 2 if shape_sides % 2 else -math.pi / shape_sides
    points = []
    for i in range(shape_sides):
        angle = rotation_offset + (2 * math.pi * i / shape_sides)
        points.extend([cx + r * math.cos(angle), cy + r * math.sin(angle)])

    # Slightly filled polygon background for depth
    canvas.create_polygon(points, outline=color, fill=_lighten_hex(color, 0.07),
                          width=2, joinstyle="round", smooth=False)
    canvas.create_text(cx, cy, text=str(value),
                       fill=color, font=("Segoe UI", int(size * 0.30), "bold"))


def _lighten_hex(hex_color, amount):
    """Return a darkened/lightened version of a hex color (for polygon fill)."""
    try:
        h = hex_color.lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        r = min(255, int(r * (1 + amount)))
        g = min(255, int(g * (1 + amount)))
        b = min(255, int(b * (1 + amount)))
        return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:
        return hex_color


def _draw_d6_pips(canvas, value, color, size):
    pad = size * 0.15
    inner = size - pad * 2
    dot_r = size * 0.075
    cr = size * 0.12  # corner radius for rounded rect

    # Rounded-rect die body
    x0, y0, x1, y1 = pad * 0.5, pad * 0.5, size - pad * 0.5, size - pad * 0.5
    canvas.create_arc(x0, y0, x0 + cr * 2, y0 + cr * 2, start=90,  extent=90,
                      outline=color, style="arc", width=2)
    canvas.create_arc(x1 - cr * 2, y0, x1, y0 + cr * 2, start=0,  extent=90,
                      outline=color, style="arc", width=2)
    canvas.create_arc(x0, y1 - cr * 2, x0 + cr * 2, y1, start=180, extent=90,
                      outline=color, style="arc", width=2)
    canvas.create_arc(x1 - cr * 2, y1 - cr * 2, x1, y1, start=270, extent=90,
                      outline=color, style="arc", width=2)
    canvas.create_line(x0 + cr, y0, x1 - cr, y0, fill=color, width=2)
    canvas.create_line(x0 + cr, y1, x1 - cr, y1, fill=color, width=2)
    canvas.create_line(x0, y0 + cr, x0, y1 - cr, fill=color, width=2)
    canvas.create_line(x1, y0 + cr, x1, y1 - cr, fill=color, width=2)

    positions = {
        1: [(0.5, 0.5)],
        2: [(0.27, 0.27), (0.73, 0.73)],
        3: [(0.27, 0.27), (0.5, 0.5), (0.73, 0.73)],
        4: [(0.27, 0.27), (0.73, 0.27), (0.27, 0.73), (0.73, 0.73)],
        5: [(0.27, 0.27), (0.73, 0.27), (0.5, 0.5), (0.27, 0.73), (0.73, 0.73)],
        6: [(0.27, 0.22), (0.73, 0.22), (0.27, 0.5), (0.73, 0.5),
            (0.27, 0.78), (0.73, 0.78)],
    }
    for fx, fy in positions.get(value, []):
        px = pad + fx * inner
        py = pad + fy * inner
        canvas.create_oval(px - dot_r, py - dot_r, px + dot_r, py + dot_r,
                           fill=color, outline="")


# ─────────────────────────────────────────────
#  HELPER: DRAW ROUNDED RECTANGLE ON CANVAS
# ─────────────────────────────────────────────

def rounded_rect(canvas, x0, y0, x1, y1, r, **kwargs):
    """Draw a filled rounded rectangle on a canvas."""
    canvas.create_arc(x0, y0, x0 + r * 2, y0 + r * 2, start=90, extent=90, **kwargs, style="pieslice")
    canvas.create_arc(x1 - r * 2, y0, x1, y0 + r * 2, start=0, extent=90, **kwargs, style="pieslice")
    canvas.create_arc(x0, y1 - r * 2, x0 + r * 2, y1, start=180, extent=90, **kwargs, style="pieslice")
    canvas.create_arc(x1 - r * 2, y1 - r * 2, x1, y1, start=270, extent=90, **kwargs, style="pieslice")
    canvas.create_rectangle(x0 + r, y0, x1 - r, y1, **kwargs, outline="")
    canvas.create_rectangle(x0, y0 + r, x1, y1 - r, **kwargs, outline="")


# ─────────────────────────────────────────────
#  MAIN APPLICATION CLASS
# ─────────────────────────────────────────────

class DiceSimulator:
    WIN_W = 620
    WIN_H = 900

    def __init__(self, root):
        self.root = root
        self.root.title("🎲 Dice Simulator v2")
        self.root.geometry(f"{self.WIN_W}x{self.WIN_H}")
        self.root.resizable(False, False)

        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - self.WIN_W) // 2
        y = (self.root.winfo_screenheight() - self.WIN_H) // 2
        self.root.geometry(f"{self.WIN_W}x{self.WIN_H}+{x}+{y}")

        # ── Load persisted state ──
        saved = load_settings()
        self.dark_mode   = saved["dark_mode"]
        self.theme       = DARK_THEME if self.dark_mode else LIGHT_THEME
        self.dice_color  = tk.StringVar(value=saved["dice_color"])
        self.sound_on    = saved["sound_on"]
        self.notation    = tk.StringVar(value=saved["notation"])
        self.presets     = saved["presets"]

        self.roll_count       = saved["roll_count"]
        self.highest          = saved["highest"]
        self.lowest           = saved["lowest"]
        self.total_sum        = saved["total_sum"]
        self.sum_distribution = {int(k): v for k, v in saved["sum_distribution"].items()}
        self.history          = saved["history"]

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

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ─────────────────────────────────────────
    #  UI CONSTRUCTION
    # ─────────────────────────────────────────

    def _build_ui(self):
        t = self.theme

        # Outer scroll-free container
        self.main_frame = tk.Frame(self.root, bg=t["bg"])
        self.main_frame.pack(fill="both", expand=True)

        # ── Header ─────────────────────────────────────────────────────
        header_bg = t["surface"]
        header = tk.Frame(self.main_frame, bg=header_bg, pady=0)
        header.pack(fill="x")

        # Top accent stripe
        stripe = tk.Frame(header, bg=t["accent"], height=3)
        stripe.pack(fill="x")

        inner_header = tk.Frame(header, bg=header_bg, padx=24, pady=16)
        inner_header.pack(fill="x")

        # Title row
        title_row = tk.Frame(inner_header, bg=header_bg)
        title_row.pack(fill="x")

        tk.Label(title_row, text="🎲",
                 font=("Segoe UI Emoji", 22),
                 bg=header_bg, fg=t["accent"]).pack(side="left")

        title_text_col = tk.Frame(title_row, bg=header_bg)
        title_text_col.pack(side="left", padx=(10, 0))
        tk.Label(title_text_col, text="Dice Simulator",
                 font=("Segoe UI", 17, "bold"),
                 bg=header_bg, fg=t["text_bright"],
                 anchor="w").pack(anchor="w")
        tk.Label(title_text_col, text="v2  ·  Custom notation  ·  Stats & History",
                 font=("Segoe UI", 8),
                 bg=header_bg, fg=t["text_dim"],
                 anchor="w").pack(anchor="w")

        # Toolbar right-aligned
        toolbar = tk.Frame(title_row, bg=header_bg)
        toolbar.pack(side="right")

        self.theme_btn = self._pill_btn(
            toolbar, "☀ Light" if self.dark_mode else "🌙 Dark",
            self._toggle_theme, t["btn_neutral2"], t["text_dim"])
        self.theme_btn.pack(side="left", padx=3)

        self.sound_btn = self._pill_btn(
            toolbar, "🔊" if self.sound_on else "🔇",
            self._toggle_sound, t["btn_neutral2"], t["text_dim"])
        self.sound_btn.pack(side="left", padx=3)

        self._pill_btn(toolbar, "🎨", self._pick_dice_color,
                       t["btn_neutral2"], t["text_dim"]).pack(side="left", padx=3)

        self._pill_btn(toolbar, "💾", self._save_history,
                       t["btn_neutral2"], t["text_dim"]).pack(side="left", padx=3)

        # ── Body padding frame ────────────────────────────────────────────
        body = tk.Frame(self.main_frame, bg=t["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=0)

        # ── Notation Section ──────────────────────────────────────────────
        self._section_label(body, "NOTATION")

        notation_card = tk.Frame(body, bg=t["surface2"], padx=16, pady=14)
        notation_card.pack(fill="x", pady=(4, 0))

        self.notation_entry = tk.Entry(
            notation_card, textvariable=self.notation,
            font=("Consolas", 15, "bold"),
            bg=t["surface3"], fg=t["text"],
            insertbackground=t["accent"],
            relief="flat", bd=0,
            highlightthickness=2,
            highlightbackground=t["border"],
            highlightcolor=t["accent"],
            justify="center",
        )
        self.notation_entry.pack(fill="x", ipady=9)
        self.notation_entry.bind("<Return>", lambda e: self._start_roll())

        hint = tk.Label(notation_card, text="e.g. 2d6  ·  1d20  ·  3d8+2  ·  4d6",
                        font=("Segoe UI", 8),
                        bg=t["surface2"], fg=t["text_dim"])
        hint.pack(pady=(6, 0))

        # Quick die buttons
        qrow = tk.Frame(notation_card, bg=t["surface2"])
        qrow.pack(pady=(10, 2))
        self.quick_btns = []
        for sides in DIE_TYPES:
            btn = self._chip_btn(qrow, f"d{sides}",
                                 lambda s=sides: self._set_quick_die(s))
            btn.pack(side="left", padx=3)
            self.quick_btns.append(btn)

        # ── Presets ───────────────────────────────────────────────────────
        self._separator(body)
        preset_hdr = tk.Frame(body, bg=t["bg"])
        preset_hdr.pack(fill="x", pady=(8, 4))
        tk.Label(preset_hdr, text="PRESETS",
                 font=("Segoe UI", 7, "bold"),
                 bg=t["bg"], fg=t["text_dim"]).pack(side="left")
        self._pill_btn(preset_hdr, "+ Save current", self._save_preset,
                       t["btn_neutral"], t["text_dim"],
                       font=("Segoe UI", 7)).pack(side="right")

        self.preset_row = tk.Frame(body, bg=t["bg"])
        self.preset_row.pack(fill="x", pady=(0, 2))
        self._refresh_preset_buttons()

        # ── Dice Display ──────────────────────────────────────────────────
        self._separator(body)
        dice_card = tk.Frame(body, bg=t["surface"], pady=20)
        dice_card.pack(fill="x", pady=(8, 0))

        self.dice_canvas_frame = tk.Frame(dice_card, bg=t["surface"])
        self.dice_canvas_frame.pack()
        self.dice_canvases = []

        self.total_var = tk.StringVar(value="Enter a notation and roll")
        self.total_label = tk.Label(
            dice_card, textvariable=self.total_var,
            font=("Segoe UI", 15, "bold"),
            bg=t["surface"], fg=t["accent"])
        self.total_label.pack(pady=(14, 0))

        self.breakdown_var = tk.StringVar(value="")
        self.breakdown_label = tk.Label(
            dice_card, textvariable=self.breakdown_var,
            font=("Consolas", 9),
            bg=t["surface"], fg=t["text_dim"])
        self.breakdown_label.pack(pady=(3, 0))

        self.confetti_canvas = tk.Canvas(
            dice_card, width=560, height=0,
            bg=t["surface"], highlightthickness=0, bd=0)

        self._render_dice_canvases(1, 6)

        # ── Roll Button ───────────────────────────────────────────────────
        roll_wrap = tk.Frame(body, bg=t["bg"], pady=14)
        roll_wrap.pack()

        self.roll_btn = tk.Button(
            roll_wrap, text="Roll Dice  ·  Space",
            font=("Segoe UI", 12, "bold"),
            bg=t["accent"], fg="#0B0F1A",
            activebackground=t["accent_hover"],
            activeforeground="#0B0F1A",
            relief="flat", bd=0,
            padx=36, pady=12,
            cursor="hand2",
            command=self._start_roll,
        )
        self.roll_btn.pack()

        # ── Stats ─────────────────────────────────────────────────────────
        self._separator(body)
        self._section_label(body, "STATISTICS")

        stats_grid = tk.Frame(body, bg=t["bg"])
        stats_grid.pack(fill="x", pady=(4, 0))

        self.stat_vars = {
            "Rolls":   tk.StringVar(value="0"),
            "High":    tk.StringVar(value="—"),
            "Low":     tk.StringVar(value="—"),
            "Average": tk.StringVar(value="—"),
        }
        self.stat_cards = {}

        for i, (key, var) in enumerate(self.stat_vars.items()):
            card = tk.Frame(stats_grid, bg=t["surface2"], padx=10, pady=10)
            card.grid(row=0, column=i, padx=(0, 6) if i < 3 else 0, sticky="nsew")
            stats_grid.columnconfigure(i, weight=1)

            tk.Label(card, text=key.upper(),
                     font=("Segoe UI", 6, "bold"),
                     bg=t["surface2"], fg=t["text_dim"]).pack()
            lbl = tk.Label(card, textvariable=var,
                           font=("Segoe UI", 16, "bold"),
                           bg=t["surface2"], fg=t["success"])
            lbl.pack()
            self.stat_cards[key] = (card, lbl)

        # ── Histogram ─────────────────────────────────────────────────────
        self._separator(body)
        hist_hdr = tk.Frame(body, bg=t["bg"])
        hist_hdr.pack(fill="x", pady=(8, 4))
        tk.Label(hist_hdr, text="ROLL DISTRIBUTION",
                 font=("Segoe UI", 7, "bold"),
                 bg=t["bg"], fg=t["text_dim"]).pack(side="left")

        self.histogram_canvas = tk.Canvas(
            body, height=100,
            bg=t["surface2"], highlightthickness=0, bd=0)
        self.histogram_canvas.pack(fill="x", pady=(0, 0))

        # ── History ───────────────────────────────────────────────────────
        self._separator(body)
        hist_header_row = tk.Frame(body, bg=t["bg"])
        hist_header_row.pack(fill="x", pady=(8, 4))
        tk.Label(hist_header_row, text="ROLL HISTORY",
                 font=("Segoe UI", 7, "bold"),
                 bg=t["bg"], fg=t["text_dim"]).pack(side="left")

        btn_frame = tk.Frame(hist_header_row, bg=t["bg"])
        btn_frame.pack(side="right")
        self._pill_btn(btn_frame, "Reset Stats", self._reset_stats,
                       t["btn_neutral"], t["text_dim"],
                       font=("Segoe UI", 7)).pack(side="left", padx=(0, 6))
        self._pill_btn(btn_frame, "Clear", self._clear_history,
                       t["btn_danger"], "#fff",
                       font=("Segoe UI", 7)).pack(side="left")

        list_outer = tk.Frame(body, bg=t["border"], pady=1, padx=1)
        list_outer.pack(fill="x", pady=(0, 4))

        list_inner = tk.Frame(list_outer, bg=t["surface"])
        list_inner.pack(fill="both")

        self.history_box = tk.Listbox(
            list_inner, font=("Consolas", 9),
            bg=t["surface"], fg=t["text"],
            selectbackground=t["accent"], selectforeground="#0B0F1A",
            borderwidth=0, highlightthickness=0,
            activestyle="none", height=6, relief="flat",
        )
        scrollbar = tk.Scrollbar(list_inner, orient="vertical",
                                  command=self.history_box.yview,
                                  troughcolor=t["surface2"],
                                  bg=t["surface3"])
        self.history_box.config(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.history_box.pack(side="left", fill="both", expand=True, padx=6, pady=4)

        # ── Exit ──────────────────────────────────────────────────────────
        bottom = tk.Frame(body, bg=t["bg"], pady=12)
        bottom.pack()
        self._pill_btn(bottom, "Exit", self._on_close,
                       t["btn_neutral"], t["text_dim"],
                       font=("Segoe UI", 8)).pack()

        # Store refs for theme switching
        self._refs = {
            "header": header, "inner_header": inner_header,
            "stripe": stripe, "title_row": title_row,
            "title_text_col": title_text_col,
            "toolbar": toolbar, "body": body,
            "notation_card": notation_card, "hint": hint, "qrow": qrow,
            "preset_hdr": preset_hdr, "preset_row": self.preset_row,
            "dice_card": dice_card, "roll_wrap": roll_wrap,
            "stats_grid": stats_grid, "hist_hdr": hist_hdr,
            "hist_header_row": hist_header_row, "btn_frame": btn_frame,
            "list_outer": list_outer, "list_inner": list_inner,
            "bottom": bottom,
        }

    # ─────────────────────────────────────────
    #  WIDGET FACTORIES
    # ─────────────────────────────────────────

    def _pill_btn(self, parent, text, cmd, bg, fg, font=None, width=None):
        kw = dict(
            text=text, command=cmd,
            font=font or ("Segoe UI", 8, "bold"),
            bg=bg, fg=fg,
            activebackground=self.theme["accent"],
            activeforeground="#0B0F1A",
            relief="flat", bd=0,
            padx=10, pady=4, cursor="hand2",
        )
        if width:
            kw["width"] = width
        return tk.Button(parent, **kw)

    def _chip_btn(self, parent, text, cmd):
        t = self.theme
        return tk.Button(
            parent, text=text, command=cmd,
            font=("Segoe UI", 8, "bold"),
            bg=t["surface3"], fg=t["text_dim"],
            activebackground=t["accent"], activeforeground="#0B0F1A",
            relief="flat", bd=0, padx=10, pady=3, cursor="hand2",
        )

    def _section_label(self, parent, text):
        tk.Label(parent, text=text,
                 font=("Segoe UI", 7, "bold"),
                 bg=self.theme["bg"], fg=self.theme["text_dim"]).pack(
            anchor="w", pady=(10, 0))

    def _separator(self, parent):
        tk.Frame(parent, bg=self.theme["separator"], height=1).pack(
            fill="x", pady=(12, 0))

    # ─────────────────────────────────────────
    #  DICE CANVAS RENDERING
    # ─────────────────────────────────────────

    def _render_dice_canvases(self, count, sides):
        for c in self.dice_canvases:
            c.destroy()
        self.dice_canvases.clear()

        size = 72 if count <= 4 else max(44, int(72 * 4 / count))

        for _ in range(count):
            canvas = tk.Canvas(
                self.dice_canvas_frame, width=size, height=size,
                bg=self.theme["surface"], highlightthickness=0, bd=0)
            canvas.pack(side="left", padx=8, pady=4)
            draw_die_face(canvas, sides, 1, self.dice_color.get(), size)
            self.dice_canvases.append(canvas)

        self.current_sides = sides
        self.current_values = [1] * count

    # ─────────────────────────────────────────
    #  HOVER / KEYBOARD
    # ─────────────────────────────────────────

    def _bind_hover_effects(self):
        t = self.theme
        self._bind_hover(self.roll_btn, t["accent"], t["accent_hover"],
                         fg_normal="#0B0F1A", fg_hover="#0B0F1A")

    def _bind_hover(self, widget, bg_norm, bg_hover, fg_normal=None, fg_hover=None):
        def on_enter(e):
            widget.config(bg=bg_hover)
            if fg_hover:
                widget.config(fg=fg_hover)
        def on_leave(e):
            widget.config(bg=bg_norm)
            if fg_normal:
                widget.config(fg=fg_normal)
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def _bind_shortcuts(self):
        self.root.bind("<space>", self._on_space)

    def _on_space(self, event):
        if self.root.focus_get() is self.notation_entry:
            return
        self._start_roll()

    # ─────────────────────────────────────────
    #  QUICK DIE / PRESETS
    # ─────────────────────────────────────────

    def _set_quick_die(self, sides):
        self.notation.set(f"1d{sides}")

    def _refresh_preset_buttons(self):
        for w in self.preset_row.winfo_children():
            w.destroy()
        t = self.theme
        for preset in self.presets:
            btn = tk.Button(
                self.preset_row, text=preset["name"],
                command=lambda n=preset["notation"]: self.notation.set(n),
                font=("Segoe UI", 8),
                bg=t["surface2"], fg=t["text"],
                activebackground=t["accent"], activeforeground="#0B0F1A",
                relief="flat", bd=0, padx=10, pady=3, cursor="hand2",
            )
            btn.pack(side="left", padx=(0, 6))

    def _save_preset(self):
        text = self.notation.get().strip()
        try:
            parse_notation(text)
        except ValueError as e:
            messagebox.showwarning("Invalid notation", str(e))
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Save Preset")
        t = self.theme
        dialog.configure(bg=t["surface"])
        dialog.geometry("300x150")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text=f"Name for  '{text}'",
                 font=("Segoe UI", 10, "bold"),
                 bg=t["surface"], fg=t["text"]).pack(pady=(18, 8))

        name_var = tk.StringVar()
        entry = tk.Entry(dialog, textvariable=name_var,
                         font=("Segoe UI", 11), justify="center",
                         relief="flat", bd=0, highlightthickness=2,
                         highlightbackground=t["border"],
                         highlightcolor=t["accent"],
                         bg=t["surface2"], fg=t["text"],
                         insertbackground=t["accent"])
        entry.pack(pady=4, padx=24, fill="x", ipady=5)
        entry.focus_set()

        def confirm():
            name = name_var.get().strip() or text
            self.presets.append({"name": name, "notation": text})
            self._refresh_preset_buttons()
            dialog.destroy()

        tk.Button(dialog, text="Save", command=confirm,
                  font=("Segoe UI", 9, "bold"),
                  bg=t["accent"], fg="#0B0F1A",
                  relief="flat", bd=0, padx=20, pady=6,
                  cursor="hand2").pack(pady=10)
        entry.bind("<Return>", lambda e: confirm())

    # ─────────────────────────────────────────
    #  ROLL LOGIC
    # ─────────────────────────────────────────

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

        if len(self.dice_canvases) != count or self.current_sides != sides:
            self._render_dice_canvases(count, sides)

        self._pending_modifier = modifier
        self._pending_count = count
        self._pending_sides = sides
        self._animate_roll(steps=16, delay=42)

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
        count = self._pending_count
        sides = self._pending_sides
        modifier = self._pending_modifier
        values, total = roll_notation(count, sides, modifier)
        self.current_values = values

        for i, canvas in enumerate(self.dice_canvases):
            size = int(canvas["width"])
            draw_die_face(canvas, sides, values[i], self.dice_color.get(), size)
        self._bounce_dice()

        notation_text = self.notation.get().strip()
        self.total_var.set(f"Total  ·  {total}")
        mod_str = f"  {'+' if modifier >= 0 else ''}{modifier}" if modifier else ""
        self.breakdown_var.set(f"{notation_text}  →  [ {',  '.join(map(str, values))} ]{mod_str}")

        # Stats
        self.roll_count += 1
        self.total_sum += total
        if self.highest is None or total > self.highest:
            self.highest = total
        if self.lowest is None or total < self.lowest:
            self.lowest = total
        self.sum_distribution[total] = self.sum_distribution.get(total, 0) + 1
        self._refresh_stats_labels()
        self._redraw_histogram()

        # History
        entry = {
            "roll_num": self.roll_count, "notation": notation_text,
            "sides": sides, "values": values, "modifier": modifier, "total": total,
        }
        self.history.insert(0, entry)
        if len(self.history) > MAX_HISTORY:
            self.history = self.history[:MAX_HISTORY]
        self._refresh_history_box()

        # Celebration
        is_max = all(v == sides for v in values)
        is_doubles = count >= 2 and len(set(values)) == 1
        if is_max or is_doubles:
            self._fire_confetti()

        self.sound.play_result()
        self.roll_btn.config(state="normal", text="Roll Dice  ·  Space")
        self.is_rolling = False

    def _bounce_dice(self):
        frames = [3, -3, 1, 0]
        def step(i):
            if i >= len(frames):
                return
            for canvas in self.dice_canvases:
                canvas.pack_configure(pady=(frames[i] + 4, 0))
            self.root.after(40, lambda: step(i + 1))
        step(0)

    # ─────────────────────────────────────────
    #  CONFETTI
    # ─────────────────────────────────────────

    def _fire_confetti(self):
        canvas = self.confetti_canvas
        canvas.pack(pady=(6, 0))
        canvas.config(height=60)
        canvas.delete("all")

        particles = []
        width = 540
        for _ in range(32):
            x = random.randint(10, width - 10)
            y = random.randint(-12, 4)
            color = random.choice(CONFETTI_COLORS)
            size = random.randint(4, 9)
            vy = random.uniform(2.2, 4.5)
            vx = random.uniform(-1.8, 1.8)
            shape = random.choice(["rect", "oval"])
            if shape == "rect":
                pid = canvas.create_rectangle(x, y, x + size, y + size,
                                              fill=color, outline="")
            else:
                pid = canvas.create_oval(x, y, x + size, y + size,
                                         fill=color, outline="")
            particles.append([pid, vx, vy])

        def animate(frame=0):
            if frame >= 20:
                canvas.delete("all")
                canvas.config(height=0)
                canvas.pack_forget()
                return
            for p in particles:
                pid, vx, vy = p
                canvas.move(pid, vx, vy)
            self.root.after(32, lambda: animate(frame + 1))

        animate()

    # ─────────────────────────────────────────
    #  STATS / HISTORY / HISTOGRAM REFRESH
    # ─────────────────────────────────────────

    def _refresh_stats_labels(self):
        self.stat_vars["Rolls"].set(str(self.roll_count))
        self.stat_vars["High"].set(str(self.highest) if self.highest is not None else "—")
        self.stat_vars["Low"].set(str(self.lowest) if self.lowest is not None else "—")
        avg = (self.total_sum / self.roll_count) if self.roll_count else None
        self.stat_vars["Average"].set(f"{avg:.1f}" if avg is not None else "—")

    def _refresh_history_box(self):
        self.history_box.delete(0, "end")
        for entry in self.history:
            vals = " + ".join(map(str, entry["values"]))
            mod = entry["modifier"]
            mod_str = f"  {'+' if mod >= 0 else ''}{mod}" if mod else ""
            line = (f"  #{entry['roll_num']:>3}  "
                    f"{entry['notation']:<8}  "
                    f"[ {vals} ]{mod_str}  =  {entry['total']}")
            self.history_box.insert("end", line)

    def _redraw_histogram(self):
        canvas = self.histogram_canvas
        canvas.delete("all")
        canvas.update_idletasks()
        width = canvas.winfo_width() or 560
        height = 100
        t = self.theme

        if not self.sum_distribution:
            canvas.create_text(
                width / 2, height / 2,
                text="Roll some dice to see the distribution here",
                fill=t["text_dim"], font=("Segoe UI", 9))
            return

        sums = sorted(self.sum_distribution.keys())
        max_count = max(self.sum_distribution.values())
        pad_x = 14
        usable = width - pad_x * 2
        bar_slot = usable / max(len(sums), 1)
        bar_w = max(5, bar_slot - 5)
        base_y = height - 18

        for idx, s in enumerate(sums):
            count = self.sum_distribution[s]
            bar_h = (count / max_count) * (height - 32)
            x0 = pad_x + idx * bar_slot + (bar_slot - bar_w) / 2
            x1 = x0 + bar_w
            y0 = base_y - bar_h
            y1 = base_y

            # Rounded-top bar: rectangle + oval cap
            canvas.create_rectangle(x0, y0 + bar_w / 2, x1, y1,
                                    fill=t["hist_bar"], outline="")
            cap_r = bar_w / 2
            canvas.create_oval(x0, y0, x1, y0 + bar_w,
                                fill=t["hist_bar"], outline="")

            canvas.create_text(
                (x0 + x1) / 2, base_y + 9, text=str(s),
                fill=t["text_dim"], font=("Segoe UI", 7))

    # ─────────────────────────────────────────
    #  CONTROLS
    # ─────────────────────────────────────────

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
        self.sound_btn.config(text="🔊" if self.sound.enabled else "🔇")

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
            messagebox.showinfo("Nothing to save",
                                "Roll some dice first before saving history.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=f"dice_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write("🎲 Dice Simulator v2 — Roll History\n")
            f.write(f"Saved: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 44 + "\n\n")
            for entry in reversed(self.history):
                vals = " + ".join(map(str, entry["values"]))
                mod = entry["modifier"]
                mod_str = f"  {'+' if mod >= 0 else ''}{mod}" if mod else ""
                f.write(f"#{entry['roll_num']:>3}  {entry['notation']:<8}  "
                        f"[ {vals} ]{mod_str}  =  {entry['total']}\n")
            f.write("\n--- Statistics ---\n")
            f.write(f"Total Rolls : {self.roll_count}\n")
            f.write(f"Highest     : {self.highest if self.highest is not None else '—'}\n")
            f.write(f"Lowest      : {self.lowest if self.lowest is not None else '—'}\n")
            avg_txt = f"{self.total_sum / self.roll_count:.2f}" if self.roll_count else "—"
            f.write(f"Average     : {avg_txt}\n")
        messagebox.showinfo("Saved ✓", f"History saved to:\n{path}")

    # ─────────────────────────────────────────
    #  THEME TOGGLE
    # ─────────────────────────────────────────

    def _toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self.theme = DARK_THEME if self.dark_mode else LIGHT_THEME
        self.theme_btn.config(text="☀ Light" if self.dark_mode else "🌙 Dark")

        default_colors = {DARK_THEME["dice_fg"], LIGHT_THEME["dice_fg"]}
        if self.dice_color.get() in default_colors:
            self.dice_color.set(self.theme["dice_fg"])

        self._apply_theme()

    def _apply_theme(self):
        t = self.theme
        refs = self._refs

        self.root.configure(bg=t["bg"])
        self.main_frame.configure(bg=t["bg"])

        # Header
        for w in [refs["header"], refs["inner_header"], refs["title_row"],
                  refs["title_text_col"], refs["toolbar"]]:
            w.configure(bg=t["surface"])

        refs["stripe"].configure(bg=t["accent"])

        for child in refs["title_text_col"].winfo_children():
            if isinstance(child, tk.Label):
                child.configure(bg=t["surface"])

        for child in refs["toolbar"].winfo_children():
            if isinstance(child, tk.Button):
                child.configure(bg=t["btn_neutral2"], fg=t["text_dim"])

        # Body bg frames
        for key in ["body", "preset_hdr", "preset_row", "roll_wrap",
                    "hist_hdr", "hist_header_row", "btn_frame", "bottom"]:
            refs[key].configure(bg=t["bg"])

        # Cards
        refs["notation_card"].configure(bg=t["surface2"])
        refs["hint"].configure(bg=t["surface2"], fg=t["text_dim"])
        refs["qrow"].configure(bg=t["surface2"])
        refs["dice_card"].configure(bg=t["surface"])

        # Notation entry
        self.notation_entry.configure(
            bg=t["surface3"], fg=t["text"],
            insertbackground=t["accent"],
            highlightbackground=t["border"],
            highlightcolor=t["accent"])

        # Quick buttons
        for btn in self.quick_btns:
            btn.configure(bg=t["surface3"], fg=t["text_dim"])

        # Presets
        self._refresh_preset_buttons()

        # Dice canvases
        refs["dice_card"].configure(bg=t["surface"])
        self.dice_canvas_frame.configure(bg=t["surface"])
        for idx, canvas in enumerate(self.dice_canvases):
            canvas.configure(bg=t["surface"])
            size = int(canvas["width"])
            val = self.current_values[idx] if idx < len(self.current_values) else 1
            draw_die_face(canvas, self.current_sides, val, self.dice_color.get(), size)

        self.total_label.configure(bg=t["surface"], fg=t["accent"])
        self.breakdown_label.configure(bg=t["surface"], fg=t["text_dim"])
        self.confetti_canvas.configure(bg=t["surface"])

        # Roll button
        self.roll_btn.configure(
            bg=t["accent"], fg="#0B0F1A", activebackground=t["accent_hover"])
        self._bind_hover(self.roll_btn, t["accent"], t["accent_hover"],
                         fg_normal="#0B0F1A", fg_hover="#0B0F1A")

        # Stat cards
        for key, (card, lbl) in self.stat_cards.items():
            card.configure(bg=t["surface2"])
            lbl.configure(bg=t["surface2"], fg=t["success"])
            for child in card.winfo_children():
                if isinstance(child, tk.Label) and child is not lbl:
                    child.configure(bg=t["surface2"], fg=t["text_dim"])

        refs["stats_grid"].configure(bg=t["bg"])

        # Histogram
        self.histogram_canvas.configure(bg=t["surface2"])
        self._redraw_histogram()

        # History
        refs["list_outer"].configure(bg=t["border"])
        refs["list_inner"].configure(bg=t["surface"])
        self.history_box.configure(
            bg=t["surface"], fg=t["text"], selectbackground=t["accent"],
            selectforeground="#0B0F1A")

        # Labels across all bg-frames
        for key in ["preset_hdr", "hist_hdr", "hist_header_row"]:
            for child in refs[key].winfo_children():
                if isinstance(child, tk.Label):
                    child.configure(bg=t["bg"], fg=t["text_dim"])

        for child in refs["btn_frame"].winfo_children():
            if isinstance(child, tk.Button):
                is_clear = "Clear" in child.cget("text")
                child.configure(
                    bg=t["btn_danger"] if is_clear else t["btn_neutral"],
                    fg="#fff" if is_clear else t["text_dim"])

    # ─────────────────────────────────────────
    #  PERSISTENCE ON CLOSE
    # ─────────────────────────────────────────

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
