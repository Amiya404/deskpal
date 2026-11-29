"""专注时的老式屏保：一张小图在屏幕上弹来弹去（DVD logo 那种）。

自己一个分层窗口，点击穿透，不挡操作。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os
import threading
import time

from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32
winmm = ctypes.windll.winmm

WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008
WS_EX_NOACTIVATE = 0x08000000
WS_POPUP = 0x80000000
ULW_ALPHA = 0x00000002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010
HWND_TOPMOST = wt.HWND(-1)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD),
        ("biWidth", wt.LONG),
        ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD),
        ("biBitCount", wt.WORD),
        ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD),
        ("biXPelsPerMeter", wt.LONG),
        ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD),
        ("biClrImportant", wt.DWORD),
    ]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_byte),
        ("BlendFlags", ctypes.c_byte),
        ("SourceConstantAlpha", ctypes.c_byte),
        ("AlphaFormat", ctypes.c_byte),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]


class SIZE(ctypes.Structure):
    _fields_ = [("cx", wt.LONG), ("cy", wt.LONG)]


WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t)


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", ctypes.c_uint),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wt.HINSTANCE),
        ("hIcon", wt.HICON),
        ("hCursor", wt.HANDLE),
        ("hbrBackground", wt.HBRUSH),
        ("lpszMenuName", wt.LPCWSTR),
        ("lpszClassName", wt.LPCWSTR),
    ]


user32.CreateWindowExW.restype = wt.HWND
user32.CreateWindowExW.argtypes = [
    wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wt.HWND, wt.HMENU, wt.HINSTANCE, ctypes.c_void_p,
]
user32.DefWindowProcW.restype = ctypes.c_ssize_t
user32.DefWindowProcW.argtypes = [wt.HWND, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
user32.UpdateLayeredWindow.argtypes = [
    wt.HWND, wt.HDC, ctypes.POINTER(POINT), ctypes.POINTER(SIZE),
    wt.HDC, ctypes.POINTER(POINT), wt.DWORD, ctypes.POINTER(BLENDFUNCTION), wt.DWORD,
]
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
kernel32.GetModuleHandleW.restype = wt.HINSTANCE
gdi32.CreateCompatibleDC.argtypes = [wt.HDC]
gdi32.CreateCompatibleDC.restype = wt.HDC
gdi32.CreateDIBSection.argtypes = [wt.HDC, ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD]
gdi32.CreateDIBSection.restype = wt.HANDLE
gdi32.SelectObject.argtypes = [wt.HDC, wt.HANDLE]
gdi32.SelectObject.restype = wt.HANDLE
user32.GetDC.argtypes = [wt.HWND]
user32.GetDC.restype = wt.HDC
user32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.LoadCursorW.argtypes = [wt.HINSTANCE, ctypes.c_void_p]


def _premultiply(image: Image.Image) -> bytes:
    data = bytearray(image.tobytes())
    for i in range(3, len(data), 4):
        alpha = data[i]
        if alpha != 255:
            data[i - 3] = data[i - 3] * alpha // 255
            data[i - 2] = data[i - 2] * alpha // 255
            data[i - 1] = data[i - 1] * alpha // 255
    return bytes(data)


class Screensaver:
    def __init__(self, image_path: str, width: int = 190):
        self.image_path = image_path
        self.target_w = width
        self.hwnd = None
        self._running = False
        self._thread = None
        self.x = 0
        self.y = 0
        self.vx = 5
        self.vy = 4
        self._proc = WNDPROC(self._wndproc)

    def _load(self):
        image = Image.open(self.image_path).convert("RGBA")
        ratio = self.target_w / float(image.width)
        image = image.resize((self.target_w, max(1, int(image.height * ratio))), Image.LANCZOS)
        return image

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        hwnd = self.hwnd
        self.hwnd = None
        if hwnd:
            try:
                user32.DestroyWindow(hwnd)
            except Exception:
                pass

    def _create(self):
        image = self._load()
        w, h = image.size
        cls = "DeskPalSaver"
        wc = WNDCLASSW()
        wc.lpfnWndProc = self._proc
        wc.hInstance = kernel32.GetModuleHandleW(None)
        wc.lpszClassName = cls
        wc.hCursor = user32.LoadCursorW(None, 32512)
        saved_rc = user32.RegisterClassW.argtypes
        user32.RegisterClassW.argtypes = None
        user32.RegisterClassW(ctypes.byref(wc))
        user32.RegisterClassW.argtypes = saved_rc

        screen_w = user32.GetSystemMetrics(0)
        screen_h = user32.GetSystemMetrics(1)
        self.x = max(0, (screen_w - w) // 2)
        self.y = max(0, (screen_h - h) // 3)
        self.vx = 6 if (self.x % 2) else 5
        self.vy = 5

        self.hwnd = user32.CreateWindowExW(
            WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE,
            cls, "DeskPalSaver", WS_POPUP,
            self.x, self.y, w, h, None, None, kernel32.GetModuleHandleW(None), None,
        )
        data = _premultiply(image)
        mem_dc = gdi32.CreateCompatibleDC(None)
        bmi = BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.biWidth = w
        bmi.biHeight = -h
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        bits = ctypes.c_void_p()
        dib = gdi32.CreateDIBSection(mem_dc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        gdi32.SelectObject(mem_dc, dib)
        ctypes.memmove(bits, data, len(data))
        blend = BLENDFUNCTION(0, 0, 255, 1)
        size = SIZE(w, h)
        src = POINT(0, 0)
        dst = POINT(self.x, self.y)
        screen_dc = user32.GetDC(None)
        saved = user32.UpdateLayeredWindow.argtypes
        user32.UpdateLayeredWindow.argtypes = None
        user32.UpdateLayeredWindow(
            ctypes.c_void_p(self.hwnd),
            ctypes.c_void_p(screen_dc),
            ctypes.byref(dst),
            ctypes.byref(size),
            ctypes.c_void_p(mem_dc),
            ctypes.byref(src),
            0,
            ctypes.byref(blend),
            ULW_ALPHA,
        )
        user32.UpdateLayeredWindow.argtypes = saved
        user32.ReleaseDC(None, screen_dc)
        user32.ShowWindow(self.hwnd, 8)
        self._w = w
        self._h = h

    def _run(self):
        try:
            self._create()
        except Exception as exc:
            try:
                with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "error.log"), "a", encoding="utf-8") as fh:
                    fh.write("saver %r\n" % (exc,))
            except Exception:
                pass
            self._running = False
            return
        winmm.timeBeginPeriod(1)
        interval = 1.0 / 60.0
        next_at = time.perf_counter()
        while self._running and self.hwnd:
            next_at += interval
            delay = next_at - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            else:
                next_at = time.perf_counter()
            screen_w = user32.GetSystemMetrics(0)
            screen_h = user32.GetSystemMetrics(1)
            self.x += self.vx
            self.y += self.vy
            if self.x <= 0:
                self.x = 0
                self.vx = abs(self.vx)
            elif self.x + self._w >= screen_w:
                self.x = screen_w - self._w
                self.vx = -abs(self.vx)
            if self.y <= 0:
                self.y = 0
                self.vy = abs(self.vy)
            elif self.y + self._h >= screen_h:
                self.y = screen_h - self._h
                self.vy = -abs(self.vy)
            try:
                user32.SetWindowPos(
                    self.hwnd, HWND_TOPMOST, self.x, self.y, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE
                )
            except Exception:
                break

    def _wndproc(self, hwnd, msg, wparam, lparam):
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
