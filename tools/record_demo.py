"""录一段演示：先把其他窗口最小化，起 ffmpeg 录桌面，按时间点操作桌宠，再还原窗口。"""
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import time

BASE = r"C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal"
FFMPEG = os.path.join(BASE, "tools", "ffmpeg", "ffmpeg.exe")
OUT = os.path.join(BASE, "docs", "demo_raw.mp4")

user32 = ctypes.windll.user32
user32.FindWindowW.restype = wt.HWND
user32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
user32.PostMessageW.argtypes = [wt.HWND, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPCWSTR, ctypes.c_int]
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.GetWindowTextLengthW.argtypes = [wt.HWND]

WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_COMMAND = 0x0111
DURATION = 26
SKIP_CLASSES = {"DeskPalWindow", "DeskPalSaver", "DeskPalInfo2", "Progman", "WorkerW", "Shell_TrayWnd"}
ENUM_PROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)


def lparam(x, y):
    return (y << 16) | (x & 0xFFFF)


def top_windows():
    found = []

    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        buf = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, buf, 128)
        if buf.value in SKIP_CLASSES:
            return True
        if user32.GetWindowTextLengthW(hwnd) == 0:
            return True
        found.append(hwnd)
        return True

    user32.EnumWindows(ENUM_PROC(callback), 0)
    return found


def main():
    hwnd = user32.FindWindowW("DeskPalWindow", "DeskPal")
    if not hwnd:
        print("no pet window")
        return 1
    rect = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w = rect.right - rect.left
    h = rect.bottom - rect.top
    cx, cy = w // 2, h - 100
    print("pet", hex(hwnd), w, h, flush=True)

    hidden = top_windows()
    for item in hidden:
        user32.ShowWindow(item, 6)  # SW_MINIMIZE
    time.sleep(1.5)
    print("minimized", len(hidden), flush=True)

    cmd = [
        FFMPEG, "-y", "-f", "gdigrab", "-framerate", "30", "-i", "desktop",
        "-t", str(DURATION), "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "22", "-pix_fmt", "yuv420p", OUT,
    ]
    log = open(os.path.join(BASE, "tools", "ffmpeg_rec.log"), "wb")
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=log)
    print("recording...", flush=True)

    time.sleep(3)
    user32.PostMessageW(hwnd, WM_LBUTTONDOWN, 1, lparam(cx, cy))
    time.sleep(0.08)
    user32.PostMessageW(hwnd, WM_LBUTTONUP, 0, lparam(cx, cy))
    print("click", flush=True)

    time.sleep(3)
    user32.PostMessageW(hwnd, WM_COMMAND, 2, 0)
    print("focus on", flush=True)

    time.sleep(7)
    user32.PostMessageW(hwnd, WM_COMMAND, 8, 0)
    print("recruit", flush=True)

    time.sleep(6)
    user32.PostMessageW(hwnd, WM_COMMAND, 12, 0)
    print("feed", flush=True)

    time.sleep(4)
    user32.PostMessageW(hwnd, WM_COMMAND, 2, 0)
    print("focus off", flush=True)

    proc.wait()
    log.close()

    for item in hidden:
        user32.ShowWindow(item, 9)  # SW_RESTORE
    print("saved", OUT, os.path.getsize(OUT) // 1024, "KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
