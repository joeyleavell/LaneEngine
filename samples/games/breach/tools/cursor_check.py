"""Checks the mouse lock of a first-person game in its own window, with Windows' own view
of the cursor: starts lane-out/breach/breach.exe, clicks in it, moves the mouse with
SendInput, presses Escape, and reads the cursor's visibility, position and clip
rectangle at each point. It takes the mouse for a few seconds.

    python tools/cursor_check.py [EXE]
"""
import ctypes, ctypes.wintypes as wt, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "lane-out", "breach", "breach.exe")
u32 = ctypes.windll.user32


class CURSORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("flags", wt.DWORD), ("hCursor", wt.HANDLE), ("pt", wt.POINT)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("mi", MOUSEINPUT), ("pad", ctypes.c_byte * 8)]


def cursor():
    ci = CURSORINFO()
    ci.cbSize = ctypes.sizeof(CURSORINFO)
    u32.GetCursorInfo(ctypes.byref(ci))
    clip = wt.RECT()
    u32.GetClipCursor(ctypes.byref(clip))
    return {"showing": bool(ci.flags & 1), "at": (ci.pt.x, ci.pt.y),
            "clip": (clip.left, clip.top, clip.right, clip.bottom)}


def move(dx, dy):
    i = INPUT(type=0, mi=MOUSEINPUT(dx=dx, dy=dy, mouseData=0, dwFlags=0x0001, time=0, dwExtraInfo=0))
    u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))


def click():
    for f in (0x0002, 0x0004):
        i = INPUT(type=0, mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=f, time=0, dwExtraInfo=0))
        u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
        time.sleep(0.03)


def escape():
    u32.keybd_event(0x1B, 0, 0, 0)
    time.sleep(0.03)
    u32.keybd_event(0x1B, 0, 2, 0)


home = wt.POINT()
u32.GetCursorPos(ctypes.byref(home))
p = subprocess.Popen([EXE], cwd=os.path.dirname(os.path.dirname(os.path.abspath(EXE))) + "\\..",
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    hwnd = None
    for _ in range(100):
        time.sleep(0.1)
        hwnd = u32.FindWindowW(None, "Breach")
        if hwnd:
            break
    time.sleep(1.0)
    u32.SetForegroundWindow(hwnd)
    r = wt.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(r))
    u32.SetCursorPos((r.left + r.right) // 2, (r.top + r.bottom) // 2 + 40)
    time.sleep(0.2)
    print("before the click:", cursor())
    click()
    time.sleep(0.3)
    print("after the click: ", cursor())
    seen = []
    for k in range(20):
        move(25, 0)
        time.sleep(0.02)
        seen.append(cursor())
    print("while moving:    ", seen[0], "...", seen[-1])
    print("  positions seen:", sorted({s["at"] for s in seen}), " showing:", {s["showing"] for s in seen})
    escape()
    time.sleep(0.3)
    print("after Escape:    ", cursor())
    a = cursor()["at"]
    for k in range(10):
        move(10, 5)
        time.sleep(0.02)
    b = cursor()["at"]
    print("moved 100, 50 after Escape: from", a, "to", b)
finally:
    p.terminate()
    time.sleep(0.3)
    u32.ClipCursor(None)
    u32.SetCursorPos(home.x, home.y)
