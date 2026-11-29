"""公开招募计算器：深色卡片风格的自绘窗口 + 保底计算。

数据来自 data/operators.json（tools/fetch_data.py 生成）。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import itertools
import json
import os

from PIL import Image, ImageDraw, ImageFont, ImageWin

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32

PROFESSION_CN = {
    "PIONEER": "先锋",
    "WARRIOR": "近卫",
    "SNIPER": "狙击",
    "TANK": "重装",
    "MEDIC": "医疗",
    "SUPPORT": "辅助",
    "CASTER": "术师",
    "SPECIAL": "特种",
}

TAG_GROUPS = [
    ["高级资深干员", "资深干员", "新手"],
    ["先锋", "近卫", "狙击", "重装", "医疗", "辅助", "术师", "特种"],
    ["近战位", "远程位"],
    ["输出", "防护", "治疗", "支援", "群攻", "削弱", "减速"],
    ["生存", "位移", "召唤", "快速复活", "爆发", "费用回复", "控场", "支援机械", "元素"],
]
TAGS = [t for group in TAG_GROUPS for t in group]

BG = (23, 26, 35)
CARD = (31, 35, 46)
CHIP = (41, 46, 60)
CHIP_HOVER = (52, 58, 74)
ACCENT = (126, 222, 206)
TEXT = (232, 240, 250)
MUTED = (138, 153, 173)
BORDER = (52, 58, 72)


def load_operators():
    try:
        with open(os.path.join(DATA, "operators.json"), "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return []


def _matches(op, tag):
    tags = op.get("tags") or []
    # 这三个是按稀有度特殊判定的标签（PRTS 也是这么算的）
    if tag == "高级资深干员":
        return op.get("rarity", 0) >= 6
    if tag == "资深干员":
        return op.get("rarity", 0) >= 5
    if tag == "新手":
        return op.get("rarity", 0) <= 2
    return tag in tags


def compute(selected, operators=None):
    """勾了哪几个标签，就列出命中其中任意一个的干员，按命中数排序。"""
    ops = operators if operators is not None else load_operators()
    if not ops or not selected:
        return []
    combo = tuple(t for t in TAGS if t in selected)
    allow_top = "高级资深干员" in selected
    scored = []
    for op in ops:
        if not allow_top and op.get("rarity", 0) >= 6:
            continue
        hits = [tag for tag in combo if _matches(op, tag)]
        if not hits:
            continue
        scored.append((len(hits), op))
    if not scored:
        return []
    scored.sort(key=lambda pair: (-pair[0], -pair[1]["rarity"], pair[1]["name"]))
    return [(combo, [op for _, op in scored], [count for count, _ in scored])]


def font(size, bold=False):
    for name in (
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
    ):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    return ImageFont.load_default()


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


WS_OVERLAPPEDWINDOW = 0x00CF0000
WS_VISIBLE = 0x10000000
WM_PAINT = 0x000F
WM_CLOSE = 0x0010
WM_DESTROY = 0x0002
WM_LBUTTONDOWN = 0x0201
WM_MOUSEMOVE = 0x0200
WM_MOUSEWHEEL = 0x020A
WM_ERASEBKGND = 0x0014
WM_KEYDOWN = 0x0100
VK_ESCAPE = 0x1B

class PAINTSTRUCT(ctypes.Structure):
    _fields_ = [
        ("hdc", wt.HDC),
        ("fErase", wt.BOOL),
        ("rcPaint", wt.RECT),
        ("fRestore", wt.BOOL),
        ("fIncUpdate", wt.BOOL),
        ("rgbReserved", ctypes.c_byte * 32),
    ]


user32.CreateWindowExW.restype = wt.HWND
user32.CreateWindowExW.argtypes = [
    wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wt.HWND, wt.HMENU, wt.HINSTANCE, ctypes.c_void_p,
]
user32.DefWindowProcW.argtypes = [wt.HWND, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
user32.DefWindowProcW.restype = ctypes.c_ssize_t
user32.BeginPaint.restype = wt.HDC
user32.BeginPaint.argtypes = [wt.HWND, ctypes.POINTER(PAINTSTRUCT)]
user32.EndPaint.argtypes = [wt.HWND, ctypes.POINTER(PAINTSTRUCT)]
user32.GetClientRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.LoadCursorW.argtypes = [wt.HINSTANCE, ctypes.c_void_p]
kernel32.GetModuleHandleW.restype = wt.HINSTANCE
gdi32.CreateSolidBrush.restype = wt.HBRUSH


class RecruitWindow:
    WIDTH = 760
    HEIGHT = 810

    def __init__(self, owner=None):
        self.owner = owner
        self.hwnd = None
        self.selected = set()
        self.results = []
        self.computed = False
        self.scroll = 0
        self.hover = None
        self.chips = []
        self.buttons = {}
        self.results_rect = (0, 0, 0, 0)
        self.operators = load_operators()
        self._proc = WNDPROC(self._wndproc)
        self.f_title = font(24, True)
        self.f_sub = font(14)
        self.f_chip = font(15)
        self.f_body = font(15)
        self.f_small = font(13)

    # ---------- 窗口 ----------
    def _register(self):
        cls = "DeskPalRecruit2"
        wnd = WNDCLASSW()
        wnd.lpfnWndProc = self._proc
        wnd.hInstance = kernel32.GetModuleHandleW(None)
        wnd.lpszClassName = cls
        wnd.hCursor = user32.LoadCursorW(None, 32512)
        wnd.style = 0x0008
        wnd.hbrBackground = gdi32.CreateSolidBrush(0x00231A17)
        # pet.py 里给 RegisterClassW 设过 argtypes，这里换回通用指针免得类型冲突
        saved = user32.RegisterClassW.argtypes
        user32.RegisterClassW.argtypes = [ctypes.c_void_p]
        user32.RegisterClassW(ctypes.cast(ctypes.byref(wnd), ctypes.c_void_p))
        user32.RegisterClassW.argtypes = saved
        return cls

    def show(self):
        if self.hwnd:
            user32.ShowWindow(self.hwnd, 5)
            user32.SetForegroundWindow(self.hwnd)
            return
        cls = self._register()
        screen_w = user32.GetSystemMetrics(0)
        screen_h = user32.GetSystemMetrics(1)
        x = max(20, (screen_w - self.WIDTH) // 2)
        y = max(20, (screen_h - self.HEIGHT) // 2)
        self.hwnd = user32.CreateWindowExW(
            0, cls, "公开招募 · DeskPal", WS_OVERLAPPEDWINDOW | WS_VISIBLE,
            x, y, self.WIDTH, self.HEIGHT, None, None, kernel32.GetModuleHandleW(None), None,
        )

    # ---------- 布局 ----------
    def _layout(self, w, h):
        self.chips = []
        pad = 24
        col_w = (w - pad * 2 - 3 * 10) // 4
        chip_h = 36
        top = 96
        idx = 0
        for group in TAG_GROUPS:
            for tag in group:
                col = idx % 4
                row = idx // 4
                left = pad + col * (col_w + 10)
                y = top + row * (chip_h + 10)
                self.chips.append((tag, (left, y, left + col_w, y + chip_h)))
                idx += 1

        rows = (idx + 3) // 4
        btn_y = top + rows * (chip_h + 10) + 6
        self.buttons = {
            "clear": (pad, btn_y, pad + 120, btn_y + 42),
        }
        self.results_rect = (pad, btn_y + 54, w - pad, h - 16)

    # ---------- 绘制 ----------
    def _draw(self, w, h):
        img = Image.new("RGB", (w, h), BG)
        draw = ImageDraw.Draw(img)
        self._layout(w, h)

        draw.text((24, 18), "公开招募", font=self.f_title, fill=TEXT)
        draw.text((24, 54), "勾选标签，按保底星级从高到低排", font=self.f_sub, fill=MUTED)

        for tag, (l, t, r, b) in self.chips:
            active = tag in self.selected
            hovered = self.hover == tag
            fill = ACCENT if active else (CHIP_HOVER if hovered else CHIP)
            draw.rounded_rectangle([l, t, r, b], radius=10, fill=fill)
            if not active:
                draw.rounded_rectangle([l, t, r, b], radius=10, outline=BORDER, width=1)
            color = (18, 30, 28) if active else TEXT
            tw = draw.textlength(tag, font=self.f_chip)
            draw.text((l + (r - l - tw) / 2, t + (b - t - 21) / 2), tag, font=self.f_chip, fill=color)

        for name, label, primary in (("clear", "清空", False),):
            l, t, r, b = self.buttons[name]
            fill = ACCENT if primary else CARD
            draw.rounded_rectangle([l, t, r, b], radius=12, fill=fill)
            if not primary:
                draw.rounded_rectangle([l, t, r, b], radius=12, outline=BORDER, width=1)
            color = (18, 30, 28) if primary else TEXT
            tw = draw.textlength(label, font=self.f_body)
            draw.text((l + (r - l - tw) / 2, t + 9), label, font=self.f_body, fill=color)

        l, t, r, b = self.results_rect
        draw.rounded_rectangle([l, t, r, b], radius=14, fill=CARD)
        self._draw_results(draw, l + 18, t + 14, r - 18, b - 14)
        return img

    def _draw_results(self, draw, left, top, right, bottom):
        line_h = 26
        max_w = right - left
        if not self.selected:
            draw.text((left, top), "勾标签就会实时出结果，勾得越多越准。", font=self.f_body, fill=MUTED)
            return
        if not self.results:
            draw.text((left, top), "这几个标签没有匹配的干员，换几个试试。", font=self.f_body, fill=MUTED)
            return

        combo, matched, counts = self.results[0]
        full_hits = sum(1 for c in counts if c == len(combo))
        floor = min(o["rarity"] for o in matched)
        head = "共 %d 人   %s   （全中 %d 人，保底 %s）" % (
            len(matched), " + ".join(combo), full_hits, "★" * floor
        )

        lines = [(head, self.f_body, ACCENT if floor >= 4 else TEXT, 0)]
        current = ""
        for index, (op, hits) in enumerate(zip(matched, counts)):
            piece = "%s(%d)" % (op["name"], hits)
            piece += "、" if index < len(matched) - 1 else ""
            if current and draw.textlength(current + piece, font=self.f_small) > max_w - 16:
                lines.append((current, self.f_small, MUTED, 14))
                current = piece
            else:
                current += piece
        if current:
            lines.append((current, self.f_small, MUTED, 14))

        line_h = 24
        visible = max(1, (bottom - top) // line_h)
        self.scroll = min(self.scroll, max(0, len(lines) - visible))
        y = top
        for text, fnt, color, indent in lines[self.scroll:self.scroll + visible]:
            draw.text((left + indent, y), text, font=fnt, fill=color)
            y += line_h
        if len(lines) > visible:
            draw.text((right - 56, bottom - 14), "滚轮", font=self.f_small, fill=MUTED)

    # ---------- 事件 ----------
    def _hit(self, x, y):
        for tag, (l, t, r, b) in self.chips:
            if l <= x <= r and t <= y <= b:
                return ("chip", tag)
        for name, (l, t, r, b) in self.buttons.items():
            if l <= x <= r and t <= y <= b:
                return ("button", name)
        return (None, None)

    def _wndproc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == WM_PAINT:
                ps = PAINTSTRUCT()
                hdc = user32.BeginPaint(hwnd, ctypes.byref(ps))
                rect = wt.RECT()
                user32.GetClientRect(hwnd, ctypes.byref(rect))
                img = self._draw(rect.right, rect.bottom)
                dib = ImageWin.Dib(img)
                dib.draw(hdc, (0, 0, rect.right, rect.bottom))
                user32.EndPaint(hwnd, ctypes.byref(ps))
                return 0

            if msg == WM_ERASEBKGND:
                return 1

            if msg == WM_MOUSEMOVE:
                x = ctypes.c_short(lparam & 0xFFFF).value
                y = ctypes.c_short((lparam >> 16) & 0xFFFF).value
                kind, value = self._hit(x, y)
                new_hover = value if kind == "chip" else None
                if new_hover != self.hover:
                    self.hover = new_hover
                    user32.InvalidateRect(hwnd, None, True)
                return 0

            if msg == WM_LBUTTONDOWN:
                x = ctypes.c_short(lparam & 0xFFFF).value
                y = ctypes.c_short((lparam >> 16) & 0xFFFF).value
                kind, value = self._hit(x, y)
                if kind == "chip":
                    if value in self.selected:
                        self.selected.discard(value)
                    else:
                        self.selected.add(value)
                    selected = [t for t in TAGS if t in self.selected]
                    self.results = compute(selected, self.operators)
                    self.computed = True
                    self.scroll = 0
                    user32.InvalidateRect(hwnd, None, True)
                elif kind == "button":
                    if value == "clear":
                        self.selected.clear()
                        self.results = []
                        self.computed = False
                    user32.InvalidateRect(hwnd, None, True)
                return 0

            if msg == WM_MOUSEWHEEL:
                delta = ctypes.c_short((wparam >> 16) & 0xFFFF).value
                self.scroll = max(0, self.scroll + (-1 if delta > 0 else 1))
                user32.InvalidateRect(hwnd, None, True)
                return 0

            if msg == WM_KEYDOWN and wparam == VK_ESCAPE:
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
