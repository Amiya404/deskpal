"""录制时按时间点给桌宠发消息，做出"点击→专注→公招"的演示。"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

user32 = ctypes.windll.user32
user32.FindWindowW.restype = wt.HWND
user32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
user32.PostMessageW.argtypes = [wt.HWND, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]

WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_COMMAND = 0x0111


def make_lparam(x, y):
    return (y << 16) | (x & 0xFFFF)


def main():
    hwnd = user32.FindWindowW("DeskPalWindow", "DeskPal")
    if not hwnd:
        print("pet window not found")
        return 1
    rect = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w = rect.right - rect.left
    h = rect.bottom - rect.top
    cx, cy = w // 2, h - 90
    print("pet", hex(hwnd), w, h)

    time.sleep(2)
    user32.PostMessageW(hwnd, WM_LBUTTONDOWN, 1, make_lparam(cx, cy))
    time.sleep(0.08)
    user32.PostMessageW(hwnd, WM_LBUTTONUP, 0, make_lparam(cx, cy))
    print("click")

    time.sleep(2.5)
    user32.PostMessageW(hwnd, WM_COMMAND, 2, 0)
    print("focus on")

    time.sleep(6.5)
    user32.PostMessageW(hwnd, WM_COMMAND, 8, 0)
    print("recruit open")

    time.sleep(5)
    user32.PostMessageW(hwnd, WM_COMMAND, 2, 0)
    print("focus off")
    return 0


if __name__ == "__main__":
    sys.exit(main())
