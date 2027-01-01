## 1. Roblox Auto-Fishing (Steal An Egg)

A Windows screen-reading and mouse-automation script for Roblox's *Steal An Egg* fishing loop. It watches for your calibrated bite indicator, casts and reels with adjustable timing, and includes a batch launcher (`START.bat`) so anyone can run it without manual setup.

- **Problem it solves:** Repetitive fishing loops get tiring, and running Python automation scripts on Windows often breaks due to missing packages, mismatched Python launchers, or cross-device calibration conflicts.

---

## 2. Features

- **Controls & Hotkeys** (GUI buttons also include a 3-second countdown):
  - `F7`: Capture and save the bite sign (`bite.png`) with your cursor centered on it.
  - `F6`: Start or pause the fishing loop (place your cursor on the water first).
  - `F8`: Quit the script cleanly.
- **Multi-scale bite matching:** Checks candidate scales (`[1.0, 0.95, 1.05, 0.9, 1.1, 0.8, 1.25]`) with a configurable match threshold (`MATCH = 0.80` — lower it if bites are missed).
- **DPI & timing awareness:** Sets Windows DPI awareness for multi-monitor/scaling accuracy, uses `timeBeginPeriod(1)` for tighter short sleeps, and tracks `CAST_HOLD`, `CLICK_HOLD`, `CLICKS_PER_SEC`, `BITE_TIMEOUT`, and `REEL_TIMEOUT`.
- **Edge cases & reset behavior:**
  - `BITE_TIMEOUT` and `REEL_TIMEOUT` (both default to `20` seconds) prevent getting stuck waiting forever if a cast or reel misses.
  - Each computer must calibrate its own `bite.png` and `settings.json` once; copying another PC's files causes resolution and DPI mismatches.
  - `START.bat` uses the `py` launcher and checks that the script is in the same folder before running.

---

## 3. Tech Stack & Dependencies

- **Runtime:** Python 3 (Windows; `START.bat` uses the `py` launcher)
- **Standard library:** `ctypes`, `json`, `os`, `threading`, `time`, `tkinter`
- **Third-party packages:** `opencv-python` (`cv2`), `keyboard`, `mss`, `numpy`
- **APIs / Databases:** None

---

## 4. Project Structure

```text
roblox-auto-fishing-steal-an-egg/
├── auto_fishing.py   # Main GUI, hotkeys (F6/F7/F8), screen capture, and auto-click loop
├── START.bat         # Windows launcher that checks Python/py and installs missing packages
├── .gitignore        # Keeps generated local calibration files and caches out of Git
├── LICENSE           # MIT License
└── README.md         # Setup, usage, and repository notes
```

- **Generated locally when you run the script (ignored by Git):** `bite.png` (device-specific bite template) and `settings.json` (local timing and slider settings).

---

## 5. Setup & How to Run

```bash
git clone https://github.com/heartattackk/roblox-auto-fishing-steal-an-egg.git
cd roblox-auto-fishing-steal-an-egg
py --version
```

- **Normal start:** Double-click `START.bat`.
- **If `START.bat` fails on the first click (quick fix):**
  1. Install Python from `python.org/downloads/` if you do not have it.
  2. Press the **Windows key**, type `cmd`, press **Enter**, and run:
     ```cmd
     py -m pip install opencv-python keyboard mss numpy
     ```
  3. Double-click `START.bat` again.
- **First-time calibration:** Open the game, hover your cursor over the middle of the bite sign, and press `F7` to generate `bite.png` and `settings.json`.
- **Automated tests:** None.

---

## 6. Configuration & Security Notes

- **Tokens / env vars / secrets:** None.
- **Must stay out of Git:** `bite.png` and `settings.json` (these are specific to each PC's screen resolution and scaling).
- **Gameplay / safety note:** Screen-based input automation may violate game terms of service; use at your own risk.

---

## 7. Lessons Learned / Future Improvements

### Bugs & Design Decisions
- **Launcher filename drift:** An older `START.bat` referenced `auto_fish.py` instead of `auto_fishing.py`, which triggered a false missing-file message. Keep launcher entrypoints and script filenames aligned.
- **Editor warnings vs. runtime:** VS Code may show yellow import warnings if it is pointed at a Python interpreter that does not have the packages installed, even when `START.bat` runs the script properly.
- **Per-device calibration:** Keeping `bite.png` and `settings.json` out of Git prevents overwriting another user's screen calibration.

### Future Improvements
- Add a `requirements.txt` pinned to tested Windows package versions.
- Save slider changes (`cast_hold`, `click_rate`, `after_catch`) to `settings.json` on exit so they persist across sessions.
- Expose `MATCH` and timeout sliders in the window so users do not have to edit constants in `auto_fishing.py`.