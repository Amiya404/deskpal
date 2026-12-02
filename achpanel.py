"""成就面板：一个可点击关闭的分层窗口，列出全部成就。"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt

from PIL import Image, ImageChops, ImageDraw, ImageFont

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32

BG = (23, 26, 35)
CARD = (31, 35, 46)
TEXT = (232, 240, 250)
MUTED = (138, 153, 173)
ACCENT = (126, 222, 206)
GOLD = (255, 199, 120)
LOCK = (90, 100, 118)

WS_EX_LAYERED = 0x00080000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008
WS_EX_NOACTIVATE = 0x08000000
WS_POPUP = 0x80000000
ULW_ALPHA = 0x00000002
SWP_NOACTIVATE = 0x0010
HWND_TOPMOST = wt.HWND(-1)
WM_CLOSE = 0x0010
WM_DESTROY = 0x0002
WM_LBUTTONDOWN = 0x0201


class POINT(ctypes.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]


class SIZE(ctypes.Structure):
    _fields_ = [("cx", wt.LONG), ("cy", wt.LONG)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_byte), ("BlendFlags", ctypes.c_byte),
        ("SourceConstantAlpha", ctypes.c_byte), ("AlphaFormat", ctypes.c_byte),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD),
    ]


WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t)


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", ctypes.c_uint), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
        ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
        ("lpszClassName", wt.LPCWSTR),
    ]


user32.CreateWindowExW.restype = wt.HWND
user32.CreateWindowExW.argtypes = [
    wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wt.HWND, wt.HMENU, wt.HINSTANCE, ctypes.c_void_p,
]
user32.DefWindowProcW.argtypes = [wt.HWND, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
user32.DefWindowProcW.restype = ctypes.c_ssize_t
user32.LoadCursorW.argtypes = [wt.HINSTANCE, ctypes.c_void_p]
user32.GetDC.argtypes = [wt.HWND]
user32.GetDC.restype = wt.HDC
user32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
kernel32.GetModuleHandleW.restype = wt.HINSTANCE
gdi32.CreateCompatibleDC.argtypes = [wt.HDC]
gdi32.CreateCompatibleDC.restype = wt.HDC
gdi32.CreateDIBSection.argtypes = [wt.HDC, ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD]
gdi32.CreateDIBSection.restype = wt.HANDLE
gdi32.SelectObject.argtypes = [wt.HDC, wt.HANDLE]
gdi32.SelectObject.restype = wt.HANDLE


def _font(size, bold=False):
    for name in ("C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _premultiply(image):
    r, g, b, a = image.split()
    return Image.merge("RGBA", (ImageChops.multiply(b, a), ImageChops.multiply(g, a), ImageChops.multiply(r, a), a)).tobytes()


class AchievementsPanel:
    """items: [(key, name, hint, unlocked_bool), ...]"""

    def __init__(self):
        self.hwnd = None
        self.items = []
        self.width = 460
        self.x = 0
        self.y = 0
        self.f_title = _font(22, True)
        self.f_row = _font(17)
        self.f_hint = _font(13)
        self.f_prog = _font(14)
        self._proc = WNDPROC(self._wndproc)

    def _image(self):
        items = self.items
        w = self.width
        unlocked = sum(1 for it in items if it[3])
        h = 92 + len(items) * 56 + 44
        img = Image.new("RGB", (w, h), BG)
        draw = ImageDraw.Draw(img)
        pad = 22
        draw.text((pad, 16), "成就册", font=self.f_title, fill=TEXT)
        draw.text((pad, 52), "点一下关掉", font=self.f_hint, fill=MUTED)

        y = 82
        for key, name, hint, got in items:
            color = ACCENT if got else LOCK
            draw.rounded_rectangle([pad - 8, y - 4, w - pad + 8, y + 42], radius=9, fill=CARD)
            mark = "✓" if got else "🔒"
            draw.text((pad, y), mark, font=self.f_row, fill=color)
            label = name if got else "？？？"
            draw.text((pad + 30, y), label, font=self.f_row, fill=TEXT if got else MUTED)
            draw.text((pad + 30, y + 24), hint, font=self.f_hint, fill=MUTED)
            y += 56

        draw.text((pad, y + 4), "已解锁 %d / %d" % (unlocked, len(items)), font=self.f_prog, fill=GOLD)
        return img

    def _paint(self):
        img = self._image()
        w, h = img.size
        self.width = w
        data = _premultiply(img.convert("RGBA"))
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
            ctypes.c_void_p(self.hwnd), ctypes.c_void_p(screen_dc),
            ctypes.byref(dst), ctypes.byref(size),
            ctypes.c_void_p(mem_dc), ctypes.byref(src), 0, ctypes.byref(blend), ULW_ALPHA,
        )
        user32.UpdateLayeredWindow.argtypes = saved
        user32.ReleaseDC(None, screen_dc)

    def show(self, items, anchor=None):
        self.items = items
        screen_w = user32.GetSystemMetrics(0)
        screen_h = user32.GetSystemMetrics(1)
        w = self.width
        h = 92 + len(items) * 56 + 44
        if anchor:
            ax, ay = anchor
            self.x = max(12, min(screen_w - w - 12, ax - w // 2))
            self.y = max(12, ay - h - 14)
        else:
            self.x = max(20, (screen_w - w) // 2)
            self.y = max(20, (screen_h - h) // 3)

        if self.hwnd:
            user32.SetWindowPos(self.hwnd, HWND_TOPMOST, self.x, self.y, w, h, SWP_NOACTIVATE)
            self._paint()
            user32.ShowWindow(self.hwnd, 8)
            return

        cls = "DeskPalAch"
        wc = WNDCLASSW()
        wc.lpfnWndProc = self._proc
        wc.hInstance = kernel32.GetModuleHandleW(None)
        wc.lpszClassName = cls
        wc.hCursor = user32.LoadCursorW(None, 32512)
        saved = user32.RegisterClassW.argtypes
        user32.RegisterClassW.argtypes = None
        user32.RegisterClassW(ctypes.byref(wc))
        user32.RegisterClassW.argtypes = saved

        self.hwnd = user32.CreateWindowExW(
            WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE,
            cls, "成就册", WS_POPUP,
            self.x, self.y, w, h, None, None, kernel32.GetModuleHandleW(None), None,
        )
        user32.ShowWindow(self.hwnd, 8)
        self._paint()

    def close(self):
        if self.hwnd:
            user32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)

    def _wndproc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == WM_LBUTTONDOWN:
                user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
                return 0
            if msg == WM_CLOSE:
                user32.DestroyWindow(hwnd)
                return 0
            if msg == WM_DESTROY:
                self.hwnd = None
                return 0
        except Exception:
            pass
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
