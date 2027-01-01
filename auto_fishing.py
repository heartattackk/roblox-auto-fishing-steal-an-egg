"""Auto fishing for Steal An Egg (Windows). Reads the screen and uses the mouse.
F7 = save the bite sign (put your mouse on the middle of it)
F6 = start/pause (put your mouse on the water first)
F8 = quit
Each computer must press F7 once. Do not copy bite.png or settings.json to another PC.
"""
import ctypes
import json
import os
import threading
import time
import tkinter as tk
from ctypes import wintypes

import cv2
import keyboard
import mss
import numpy as np

# keeps mouse and screenshot positions equal, also with two monitors
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    ctypes.windll.user32.SetProcessDPIAware()

# makes short sleeps accurate, needed for fast clicking
try:
    ctypes.windll.winmm.timeBeginPeriod(1)
except (AttributeError, OSError):
    pass

# ===== SETTINGS (change these if needed) =====
SIZES = [1.0, 0.95, 1.05, 0.9, 1.1, 0.8, 1.25]  # extra size guesses for the sign
CLICK_HOLD = 0.06    # longest time the button stays down on each click
CAST_HOLD = 1.10     # slider start: seconds to hold the click when casting
BITE_TIMEOUT = 20    # seconds to wait for a fish before casting again
REEL_TIMEOUT = 20    # max seconds of reeling
CLICKS_PER_SEC = 20  # slider start
MATCH = 0.80         # lower it if the bite is not detected
AFTER_CATCH = 4.0    # slider start: pause after a fish
BOX = 80             # size of the F7 picture in a 1080 pixel high window
CAST_LIMITS = (0.1, 3.0)
RATE_LIMITS = (3, 40)
AFTER_LIMITS = (1.0, 15.0)
# =============================================

FOLDER = os.path.dirname(os.path.abspath(__file__))
BITE_FILE = os.path.join(FOLDER, "bite.png")
SETTINGS_FILE = os.path.join(FOLDER, "settings.json")
MSS = getattr(mss, "MSS", None) or mss.mss  # works with old and new mss
user32 = ctypes.windll.user32


def clamp(value, limits, default):
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if value != value:  # NaN
        return default
    return min(max(value, limits[0]), limits[1])


saved = {}           # things that belong to this computer only
try:
    with open(SETTINGS_FILE, encoding="utf-8") as file:
        saved = json.load(file)
except (OSError, ValueError, RecursionError):
    pass
if not isinstance(saved, dict):
    saved = {}

BITE = None
# a picture without saved window size came from an older version: do not trust it
height = saved.get("bite_height")
if isinstance(height, (int, float)) and height > 0 and os.path.exists(BITE_FILE):
    try:
        BITE = cv2.imdecode(np.fromfile(BITE_FILE, np.uint8), cv2.IMREAD_GRAYSCALE)
    except (OSError, ValueError, cv2.error):
        BITE = None

running = False
water = None
status = "Stopped"
catches = 0
quit_now = False
good_size = 1.0
score = 0.0
cast_hold = clamp(saved.get("cast_hold"), CAST_LIMITS, CAST_HOLD)
after_catch = clamp(saved.get("after_catch"), AFTER_LIMITS, AFTER_CATCH)
click_rate = int(clamp(saved.get("click_rate"), RATE_LIMITS, CLICKS_PER_SEC))


def say(text):
    global status
    status = text


def store():
    with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
        json.dump(saved, file)


def mouse_position():
    point = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(point))
    return point.x, point.y


def game_area():
    """Where the inside of the Roblox window is on the screen, or None."""
    game = user32.FindWindowW(None, "Roblox")
    if not game or user32.IsIconic(game):
        return None
    rect = wintypes.RECT()
    corner = wintypes.POINT(0, 0)
    if not user32.GetClientRect(game, ctypes.byref(rect)):
        return None
    if not user32.ClientToScreen(game, ctypes.byref(corner)):
        return None
    if rect.right < 200 or rect.bottom < 200:
        return None
    return {"left": corner.x, "top": corner.y, "width": rect.right, "height": rect.bottom}


# send the mouse straight through Windows, which games usually accept
def press():
    user32.mouse_event(0x0002, 0, 0, 0, 0)  # left button down


def release():
    user32.mouse_event(0x0004, 0, 0, 0, 0)  # left button up


def nudge(pause=0.01):
    for step in (4, -4):  # real movement so Roblox notices the mouse
        user32.mouse_event(0x0001, step, 0, 0, 0)
        if pause:
            time.sleep(pause)


def point_at(x, y):
    user32.SetCursorPos(x, y)
    time.sleep(0.03)
    nudge()


def focus_roblox():
    game = user32.FindWindowW(None, "Roblox")
    if game and user32.GetForegroundWindow() != game:
        user32.SetForegroundWindow(game)
        time.sleep(0.3)


def toggle():
    global running, water
    if running:
        running = False
        say("Stopped")
    elif game_area() is None:
        say("Open Roblox first")
    elif BITE is None:
        say("First save the bite sign (F7)")
    else:
        water = mouse_position()
        running = True
        say("Started")


def save_bite():
    global BITE, good_size
    area = game_area()
    if area is None:
        say("Open Roblox first")
        return
    x, y = mouse_position()
    inside_x = area["left"] <= x < area["left"] + area["width"]
    inside_y = area["top"] <= y < area["top"] + area["height"]
    if not (inside_x and inside_y):
        say("Put the mouse inside Roblox")
        return
    # the picture grows with the window, so it covers the same part on any screen
    size = max(32, round(BOX * area["height"] / 1080))
    size = min(size, area["width"], area["height"])
    left = min(max(x - size // 2, area["left"]), area["left"] + area["width"] - size)
    top = min(max(y - size // 2, area["top"]), area["top"] + area["height"] - size)
    box = {"left": left, "top": top, "width": size, "height": size}
    try:
        with MSS() as grabber:
            shot = np.array(grabber.grab(box))
        picture = cv2.cvtColor(shot, cv2.COLOR_BGRA2GRAY)
        if picture.std() < 5:  # one flat colour would match almost anything
            say("Picture is blank, try again")
            return
        cv2.imencode(".png", picture)[1].tofile(BITE_FILE)
        saved["bite_height"] = area["height"]
        store()
    except Exception as error:
        say("Could not save the bite sign")
        print(error)
        return
    BITE = picture
    good_size = 1.0
    say("Bite sign saved")


def find_sign(gray, sign, base, first, level):
    """Return (best match, size that gave it)."""
    best, best_size = 0.0, first
    for size in [first] + [s for s in SIZES if s != first]:
        scale = base * size
        width, height = round(sign.shape[1] * scale), round(sign.shape[0] * scale)
        if min(width, height) < 8 or height > gray.shape[0] or width > gray.shape[1]:
            continue
        method = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
        resized = cv2.resize(sign, (width, height), interpolation=method)
        found = cv2.matchTemplate(gray, resized, cv2.TM_CCOEFF_NORMED).max()
        if found > best:
            best, best_size = float(found), size
        if found >= level:
            break
    return best, best_size


def sees_bite(screen):
    global good_size, score
    area = game_area()
    if area is None:
        return False
    gray = cv2.cvtColor(np.array(screen.grab(area)), cv2.COLOR_BGRA2GRAY)
    base = area["height"] / saved["bite_height"]  # bigger window, bigger sign
    score, size = find_sign(gray, BITE, base, good_size, MATCH)
    if score >= MATCH:
        good_size = size
        return True
    return False


def wait(seconds):
    end = time.time() + seconds
    while running and time.time() < end:
        time.sleep(0.05)


def sleep_until(moment):
    left = moment - time.perf_counter()
    if left > 0:
        time.sleep(left)


def click(due):
    """Click once at time `due`. Return when the next click is due."""
    period = 1 / click_rate
    sleep_until(due)
    nudge(0)
    press()
    try:
        sleep_until(time.perf_counter() + min(CLICK_HOLD, period / 2))
    finally:
        release()
    # keep a steady beat; after a stall, carry on without a burst of clicks
    return max(due + period, time.perf_counter() + period * 0.4)


def finish():
    global catches
    if running:
        catches += 1
    say("Next cast soon")
    wait(after_catch)


def reel():
    """Click until the sign is gone. The screen is checked in another thread."""
    done = threading.Event()
    errors = []

    def watch():
        try:
            with MSS() as grabber:
                last_seen, misses = time.perf_counter(), 0
                while not done.is_set():
                    if sees_bite(grabber):
                        last_seen, misses = time.perf_counter(), 0
                    else:
                        misses += 1
                        if misses >= 2 and time.perf_counter() - last_seen >= 1.0:
                            break
                    done.wait(0.25)
        except Exception as error:
            errors.append(error)
        finally:
            done.set()

    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    due = time.perf_counter()
    end = due + REEL_TIMEOUT
    try:
        while running and not done.is_set() and time.perf_counter() < end:
            if game_area() is None:
                break
            due = click(due)
    finally:
        done.set()
        watcher.join()
    if errors:
        raise errors[0]


def fish(screen):
    say("Casting")
    focus_roblox()
    point_at(*water)
    time.sleep(0.2)
    press()
    try:
        end = time.perf_counter() + cast_hold
        while running and time.perf_counter() < end:
            time.sleep(0.005)  # small steps so the release is on time
    finally:
        release()
    wait(1.0)
    say("Waiting for a bite")

    end = time.time() + BITE_TIMEOUT
    while running and time.time() < end:
        if game_area() is None:
            return
        if sees_bite(screen):
            break
        say(f"Waiting for a bite (match {score:.0%})")
        print(f"match: {score:.2f}")
        time.sleep(0.05)
    else:
        say("No bite seen, casting again")
        wait(1.0)
        return
    if not running:
        return

    say("Reeling")
    point_at(*water)
    reel()
    if game_area() is not None:
        finish()


def worker():
    global running
    with MSS() as screen:
        while not quit_now:
            if running:
                try:
                    if game_area() is None:  # never click on other programs
                        running = False
                        say("Roblox window not found")
                    else:
                        fish(screen)
                        if not running:
                            say("Stopped")
                except Exception as error:  # show it, then stop
                    running = False
                    say(f"Error: {error}"[:40])
                    print(error)
                    release()
            time.sleep(0.05)


def countdown(n, action):
    """Buttons wait 3 seconds so you can move the mouse back to the game."""
    if n:
        say(f"Move mouse into place... {n}")
        window.after(1000, countdown, n - 1, action)
    else:
        action()


def start_button():
    if not running:
        countdown(3, toggle)


def stop_button():
    if running:
        toggle()


def close():
    global running, quit_now
    running = False
    quit_now = True
    release()
    window.destroy()


def set_cast(value):
    global cast_hold
    cast_hold = clamp(value, CAST_LIMITS, CAST_HOLD)


def set_rate(value):
    global click_rate
    click_rate = int(clamp(value, RATE_LIMITS, CLICKS_PER_SEC))


def set_after(value):
    global after_catch
    after_catch = clamp(value, AFTER_LIMITS, AFTER_CATCH)


def refresh():
    label.config(text=status)
    counter.config(text=f"Catches (estimate): {catches}")
    window.after(100, refresh)


window = tk.Tk()
window.title("Auto Fishing")
window.attributes("-topmost", True)
window.resizable(False, False)
window.protocol("WM_DELETE_WINDOW", close)
label = tk.Label(window, font=("Segoe UI", 12, "bold"), width=30, pady=8)
label.pack()
counter = tk.Label(window)
counter.pack()
for text, command in (
    ("Start  (F6)", start_button),
    ("Stop  (F6)", stop_button),
    ("Save bite sign  (F7)", lambda: countdown(3, save_bite)),
    ("Quit  (F8)", close),
):
    tk.Button(window, text=text, command=command, width=24).pack(pady=2)

for text, limits, step, start, command in (
    ("Cast hold (seconds)", CAST_LIMITS, 0.05, cast_hold, set_cast),
    ("Clicks per second", RATE_LIMITS, 1, click_rate, set_rate),
    ("Wait after a fish (seconds)", AFTER_LIMITS, 0.5, after_catch, set_after),
):
    slider = tk.Scale(window, label=text, from_=limits[0], to=limits[1], resolution=step,
                      orient="horizontal", length=240, command=command)
    slider.set(start)
    slider.pack()

# hotkeys run in another thread, so hand the work to the window
quit_key = threading.Event()
keyboard.add_hotkey("f6", toggle)
keyboard.add_hotkey("f7", save_bite)
keyboard.add_hotkey("f8", quit_key.set)


def check_quit():
    if quit_key.is_set():
        close()
    else:
        window.after(100, check_quit)


threading.Thread(target=worker, daemon=True).start()
refresh()
check_quit()
window.mainloop()