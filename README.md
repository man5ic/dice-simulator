# 🎲 Dice Simulator v2

A beautifully redesigned dice rolling app built with Python + Tkinter.

## What's new in v2

### Visual overhaul
- **Warm gold accent palette** — replaces the purple of v1 for a premium casino/tabletop feel
- **Glowing dice** — each die has a soft ambient halo drawn around it
- **Top accent stripe** — a thin gold bar crowns the header for polish
- **Wider window** (620×900) with more breathing room between sections
- **True card sections** — notation and dice display sit in distinct elevated cards
- **Rounded histogram bars** — bars have oval caps for a modern chart look
- **Cleaner typography hierarchy** — section labels, hints, and values are better scaled

### UX improvements
- **Smoother roll animation** — 16 steps at 42 ms (vs 12 steps at 55 ms in v1)
- **Slimmer toolbar** — icon-only Sound and Color buttons reduce header clutter
- **Spacious stat cards** — larger value numbers (size 16) for at-a-glance reading
- **Improved history lines** — values spaced as `[ 3 + 5 + 2 ]` for readability
- **Section separators** — subtle 1 px lines divide major UI zones

### Technical
- Separate settings file (`~/.dice_simulator_v2_data.json`) so v1 and v2 can coexist
- `_lighten_hex()` helper gives polygon dice faces a subtle filled background
- Better canvas-based rounded-rect drawing utilities

## Requirements

- Python 3.8+
- Tkinter (included with standard Python on Windows/macOS; on Linux: `sudo apt install python3-tk`)

## Run

```bash
python dice_simulator_v2.py
```

## Features

| Feature | Details |
|---|---|
| Dice notation | `NdX` or `NdX±M` · d4 d6 d8 d10 d12 d20 |
| Quick buttons | One-click `d4` through `d20` |
| Presets | Save named roll configs |
| Animation | 16-frame shuffle before final result |
| Confetti | Triggers on doubles or all-max rolls |
| Statistics | Rolls, highest, lowest, average |
| Histogram | Live distribution of all roll totals |
| History | Last 20 rolls with notation & breakdown |
| Theme | Dark / Light toggle |
| Dice color | Custom color picker |
| Sound | Toggleable bell feedback |
| Persistence | Settings & history saved on exit |
| Export | Save history to `.txt` |
| Shortcut | `Space` to roll (when not typing) |
