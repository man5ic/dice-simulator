# 🎲 Dice Rolling Simulator — Advanced Edition

A polished, portfolio-ready desktop dice roller built entirely with Python's standard library. Dark/light themes, custom dice notation (`2d6+3`, `1d20`, etc.), drawn polygon dice faces for non-standard dice, a live probability histogram, named presets, sound, confetti, and persistent history — no external dependencies required.

---

## Features

### Core
- **Dark theme** by default, with a one-click **light mode toggle**
- **Custom dice notation** — type `2d6+3`, `1d20`, `8d6`, `3d10-2` etc. directly into an entry field
- **Six supported die types**: d4, d6, d8, d10, d12, d20, selectable via quick-pick buttons or typed notation
- **Drawn dice faces** — d6 uses a traditional pip-dot layout; d4/d8/d10/d12/d20 are rendered as labelled polygons on a Tkinter Canvas (no image assets needed)
- **Rolling animation** — ~0.6s of rapid random faces via `after()` before the final result lands, followed by a small bounce
- **Roll button** with hover effect and a **spacebar shortcut** (disabled while typing in the notation field)

### Statistics & History
- Live stats: total rolls, highest, lowest, and average
- **Probability histogram** — a bar chart of your roll-total distribution, redrawn after every roll
- Scrollable **roll history** (last 20 rolls), showing notation, individual die values, modifier, and total
- **Save history to a `.txt` file** via a file save dialog, including a stats summary
- **Clear History** and **Reset Statistics** buttons

### Presets
- Four built-in presets (Standard `2d6`, Advantage `1d20`, Fireball `8d6`, Stat Roll `4d6+0`)
- **Save current notation as a named preset** via a small inline dialog
- One-click preset buttons to instantly load a saved notation

### Feedback & Delight
- **Sound effects** on roll and result (toggleable mute button), using Tkinter's built-in bell — no audio files or extra libraries needed
- **Confetti burst** automatically fires on doubles or a natural max roll (e.g. all dice landing on their highest face)
- **Custom dice color** picker (persists across sessions)

### Persistence
- Settings, theme, dice color, sound preference, current notation, presets, full roll history, and all-time statistics are saved to a small JSON file in your home directory (`~/.dice_simulator_data.json`) and automatically restored the next time you launch the app
- Saving happens on close (clicking **Exit** or the window's close button)

---

## Tech Stack

| Component        | Technology                          |
|-------------------|--------------------------------------|
| Language          | Python 3.8+                          |
| GUI               | Tkinter (Python standard library)    |
| Dice rendering    | Tkinter `Canvas` (hand-drawn shapes — no images) |
| Animation         | `Canvas`/`Label` redraws via `root.after()` |
| Sound             | `Tk.bell()` (no external audio libs) |
| Persistence       | `json` + local file I/O (standard library) |
| Dice notation parsing | `re` (regular expressions)       |

**No third-party packages are required.** Everything runs on a stock Python install with Tkinter (which ships with most standard Python distributions on Windows and macOS; on some Linux distros you may need `sudo apt install python3-tk`).

---

## Project Structure

```
dice_simulator/
├── dice_simulator.py   # Complete application — single file, organized into clear sections
└── README.md            # This file
```

The code is organized into clearly commented sections:
1. Constants & theme definitions (dark/light palettes)
2. Dice notation parsing engine (`parse_notation`, `roll_notation`)
3. Sound engine
4. Persistence layer (load/save JSON settings)
5. Dice face renderer (Canvas-drawn polygons and pip-dot d6 faces)
6. Main `DiceSimulator` application class (UI construction, roll logic, stats, history, theming)
7. Entry point (`main()`)

---

## Requirements

- Python 3.8 or later
- Tkinter (included with most Python installations)

To check Tkinter is available, run:
```bash
python3 -c "import tkinter; print('Tkinter OK')"
```

If it's missing on Linux, install it with:
```bash
sudo apt install python3-tk        # Debian/Ubuntu
sudo dnf install python3-tkinter   # Fedora
```

---

## How to Run

1. Make sure Python 3.8+ is installed.
2. Open a terminal in the project folder.
3. Run:
   ```bash
   python3 dice_simulator.py
   ```
   (On Windows, `python dice_simulator.py` may be the correct command depending on your PATH setup.)

No installation, virtual environment, or `pip install` step is needed — the app uses only the Python standard library.

---

## Usage Guide

### Rolling dice
- Type a notation into the entry field (e.g. `2d6+3`) and press **Enter**, click **Roll Dice**, or press the **spacebar**.
- Use the **d4 / d6 / d8 / d10 / d12 / d20** quick-pick buttons to instantly switch to a single die of that type.
- Click a **preset** button to load a saved notation.

### Dice notation format
```
NdX        → roll N dice with X sides           e.g. 3d6
NdX+M      → roll N dice with X sides, add M     e.g. 2d6+3
NdX-M      → roll N dice with X sides, subtract M e.g. 1d20-1
```
- `N` (count) must be between 1 and 12
- `X` (sides) must be one of: 4, 6, 8, 10, 12, 20
- `M` (modifier) is optional, from -999 to +999

Invalid notation shows a clear warning dialog explaining the correct format — it won't crash the app.

### Saving a preset
1. Type or select the notation you want to save.
2. Click **+ Save current** under the Presets section.
3. Enter a name (or leave blank to use the notation itself) and click **Save**.

### Saving roll history
Click **💾 Save** in the top toolbar, choose a location, and a `.txt` file will be written containing every roll in your current history plus a statistics summary.

### Switching themes / sound / dice color
Use the **☀ Light / 🌙 Dark**, **🔊 Sound**, and **🎨 Color** buttons in the top toolbar at any time — changes apply instantly and are remembered on next launch.

### Clearing data
- **Clear History** — empties the roll history list only (stats are untouched)
- **Reset Stats** — resets rolls/highest/lowest/average and the histogram (history list is untouched)

---

## Design Notes

- The interface uses a deep indigo/violet accent (`#6C63FF` in dark mode, `#5B52E8` in light mode) against near-black/near-white surfaces, chosen for contrast and a modern, non-default look.
- All buttons use Tkinter's `flat` relief with padding to approximate rounded, modern-looking buttons (Tkinter has no native border-radius support).
- Hover effects are implemented via `<Enter>`/`<Leave>` event bindings that swap background colors.
- Non-d6 dice are drawn as simple polygons rather than using image assets, keeping the app a single dependency-free file.

---

## Known Limitations

- Tkinter cannot produce true rounded corners or drop shadows — button "roundedness" is approximated with flat styling and padding.
- Sound effects use the system bell (`Tk.bell()`) rather than custom audio files, since adding real audio playback would require an external library (e.g. `playsound` or `pygame`). This keeps the project 100% dependency-free.
- The app is single-window and not designed to be resized; it targets a fixed, polished layout instead.

---

## License

This project is provided as-is for personal, educational, or portfolio use.
