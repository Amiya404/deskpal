"""DeskPal · 可露希尔的桌面小精灵。

工程部出品，博士专用。不绑定任何应用，也不占多少内存——毕竟罗德岛的预算得省着花。

  * 逐像素透明、无边框、置顶，空白处点击穿透（绝不挡博士干活）
  * 皮肤包：skins/<id>/skin.json + 逐帧 PNG（想给我换几套衣服都行）
  * 番茄钟、系统状态、台词库、开机自启、陪伴统计（工时我记着呢）
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import io
import json
import os
import datetime
import re

try:
    import webbrowser
except Exception:  # 精简过的运行时可能没带这个模块
    webbrowser = None
import random
import subprocess
import sys
import threading
import time
import winsound

from PIL import Image, ImageChops, ImageDraw, ImageFont

APP_VERSION = "1.0.3"
RELEASES_API = "https://api.github.com/repos/Amiya404/deskpal/releases/latest"
DOWNLOAD_PAGE = "https://github.com/Amiya404/deskpal/releases/latest"
UPDATE_SOURCES = (
    RELEASES_API,
    "https://cdn.jsdelivr.net/gh/Amiya404/deskpal@main/VERSION",
    "https://raw.githubusercontent.com/Amiya404/deskpal/main/VERSION",
)

import data_updater
import achpanel
import infopanel
import recruit
import screensaver

wininet = ctypes.windll.wininet
wininet.InternetGetConnectedState.argtypes = [ctypes.POINTER(ctypes.c_ulong), ctypes.c_ulong]

class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_byte),
        ("BatteryFlag", ctypes.c_byte),
        ("BatteryLifePercent", ctypes.c_byte),
        ("Reserved1", ctypes.c_byte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    ]


APP_NAME = "DeskPal"
BASE = os.path.dirname(os.path.abspath(__file__))
SKINS_DIR = os.path.join(BASE, "skins")
PORTABLE = os.path.join(BASE, "portable.flag")

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32
winmm = ctypes.windll.winmm

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    user32.SetProcessDPIAware()


# ----------------------------------------------------------------- 先把 Win32 的零件摆出来
class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_ubyte),
        ("BlendFlags", ctypes.c_ubyte),
        ("SourceConstantAlpha", ctypes.c_ubyte),
        ("AlphaFormat", ctypes.c_ubyte),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wt.WORD),
        ("biBitCount", wt.WORD),
        ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wt.DWORD),
        ("biClrImportant", wt.DWORD),
    ]


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wt.DWORD),
        ("dwMemoryLoad", wt.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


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
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.GetDC.restype = wt.HDC
user32.GetDC.argtypes = [wt.HWND]
user32.UpdateLayeredWindow.argtypes = [
    wt.HWND, wt.HDC, ctypes.POINTER(POINT), ctypes.POINTER(SIZE),
    wt.HDC, ctypes.POINTER(POINT), wt.DWORD,
    ctypes.POINTER(BLENDFUNCTION), wt.DWORD,
]
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.LoadCursorW.restype = wt.HANDLE
user32.LoadCursorW.argtypes = [wt.HINSTANCE, ctypes.c_void_p]
user32.CreatePopupMenu.restype = wt.HMENU
user32.TrackPopupMenu.restype = ctypes.c_int
user32.TrackPopupMenu.argtypes = [wt.HMENU, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, ctypes.c_void_p]
user32.AppendMenuW.argtypes = [wt.HMENU, ctypes.c_uint, ctypes.c_size_t, wt.LPCWSTR]
user32.DestroyMenu.argtypes = [wt.HMENU]
user32.PostMessageW.argtypes = [wt.HWND, ctypes.c_uint, wt.WPARAM, wt.LPARAM]
user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, ctypes.c_uint, ctypes.c_uint]
user32.DestroyWindow.argtypes = [wt.HWND]
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.DefWindowProcW.argtypes = [wt.HWND, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
user32.DefWindowProcW.restype = ctypes.c_ssize_t
user32.GetSystemMetrics.restype = ctypes.c_int
user32.GetForegroundWindow.restype = wt.HWND
user32.GetWindowLongW.restype = ctypes.c_long
user32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
kernel32.GetModuleHandleW.restype = wt.HINSTANCE
kernel32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
gdi32.CreateCompatibleDC.restype = wt.HDC
gdi32.CreateDIBSection.restype = wt.HBITMAP
gdi32.CreateDIBSection.argtypes = [wt.HDC, ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD]
gdi32.SelectObject.restype = wt.HGDIOBJ
gdi32.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
gdi32.GetStockObject.restype = wt.HGDIOBJ
gdi32.GetStockObject.argtypes = [ctypes.c_int]
gdi32.SetTextColor.restype = wt.DWORD
gdi32.SetTextColor.argtypes = [wt.HDC, wt.DWORD]
gdi32.SetBkMode.restype = ctypes.c_int
gdi32.SetBkMode.argtypes = [wt.HDC, ctypes.c_int]
gdi32.CreateSolidBrush.restype = wt.HBRUSH
gdi32.CreateSolidBrush.argtypes = [wt.DWORD]
gdi32.DeleteObject.restype = wt.BOOL
gdi32.DeleteObject.argtypes = [wt.HGDIOBJ]
user32.FillRect.restype = ctypes.c_int
user32.FillRect.argtypes = [wt.HDC, ctypes.POINTER(wt.RECT), wt.HBRUSH]
user32.DrawTextW.restype = ctypes.c_int
user32.DrawTextW.argtypes = [wt.HDC, wt.LPCWSTR, ctypes.c_int, ctypes.POINTER(wt.RECT), ctypes.c_uint]
user32.InsertMenuItemW.restype = wt.BOOL
user32.InsertMenuItemW.argtypes = [wt.HMENU, ctypes.c_uint, wt.BOOL, ctypes.c_void_p]
user32.SetMenuInfo.restype = wt.BOOL
user32.SetMenuInfo.argtypes = [wt.HMENU, ctypes.c_void_p]
gdi32.CreateFontW.restype = wt.HFONT
gdi32.CreateFontW.argtypes = [ctypes.c_long, ctypes.c_long, ctypes.c_long, ctypes.c_long, ctypes.c_long, wt.DWORD, wt.DWORD, wt.DWORD, wt.DWORD, wt.DWORD, wt.DWORD, wt.DWORD, wt.DWORD, wt.LPCWSTR]

WS_EX_LAYERED = 0x00080000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008
WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000
ULW_ALPHA = 0x00000002
AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_MOUSEMOVE = 0x0200
WM_RBUTTONUP = 0x0205
WM_NCHITTEST = 0x0084
WM_COMMAND = 0x0111
WM_APP_TICK = 0x8001
WM_DEVICECHANGE = 0x0219
WM_HOTKEY = 0x0312
HTTRANSPARENT = -1
HTCLIENT = 1
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010
HWND_TOPMOST = wt.HWND(-1)
CS_DBLCLKS = 0x0008
IDC_ARROW = 32512

BANNER_TYPES = {
    "NORMAL": "标准寻访",
    "DOUBLE": "双 UP 寻访",
    "SINGLE": "单 UP 寻访",
    "CLASSIC": "中坚寻访",
    "CLASSIC_DOUBLE": "中坚双 UP",
    "CLASSIC_ATTAIN": "中坚必得",
    "LIMITED": "限定寻访",
    "LINKAGE": "联动寻访",
    "SPECIAL": "特殊寻访",
    "FESCLASSIC": "庆典寻访",
    "ATTAIN": "必得寻访",
    "BACKFLOW": "回流寻访",
    "GACHAWITHSPECIFIED6": "指定六星",
}

ACHIEVEMENT_NAMES = {
    "week": "七日的坚守与陪伴",
    "month": "不可能的成就",
    "poke100": "我脸上有原石吗？",
    "night": "表演一个嘴冲泡面？",
    "first_focus": "还真是博士",
    "focus100": "巴别塔的老工作狂",
    "pour_over": "可可可露手冲咖啡",
}
ACHIEVEMENTS = [
    ("week", "七日的坚守与陪伴", "连续打开 7 天"),
    ("month", "不可能的成就", "连续打开 30 天"),
    ("poke100", "我脸上有原石吗？", "单日被戳 100 次"),
    ("night", "表演一个嘴冲泡面？", "凌晨 2~5 点在线"),
    ("first_focus", "还真是博士", "完成第一次专注"),
    ("focus100", "巴别塔的老工作狂", "累计专注 100 分钟"),
    ("pour_over", "可可可露手冲咖啡", "买一杯手冲咖啡"),
]
COFFEE_MENU = [
    ("americano", "冰美式", 9),
    ("butter_latte", "小黄油拿铁", 9),
    ("orange_americano", "橙C美式", 9),
    ("hot_cocoa", "热可可", 9),
    ("cappuccino", "卡布奇诺", 9),
    ("yuenyeung", "鸳鸯奶茶", 9),
    ("shecao_water", "崂山白花蛇草水", 9),
    ("pour_over", "可可可露手冲咖啡", 99),
]
COIN_PER_10MIN = 3
FOCUS_OPTIONS = [10, 15, 25, 45, 60]
MF_CHECKED = 0x00000008
MF_SEPARATOR = 0x00000800
MF_GRAYED = 0x00000001
MF_DISABLED = 0x00000002
MF_OWNERDRAW = 0x00000100
MF_POPUP = 0x00000010

MFT_OWNERDRAW = 0x00000100
MFT_SEPARATOR = 0x00000800
MIIM_STATE = 0x00000001
MIIM_ID = 0x00000002
MIIM_SUBMENU = 0x00000004
MIIM_DATA = 0x00000020
MIIM_STRING = 0x00000040
MIIM_FTYPE = 0x00000100
MIM_BACKGROUND = 0x00000002
MIM_STYLE = 0x00000008
MFS_CHECKED = 0x00000008
MFS_GRAYED = 0x00000003
MFS_DISABLED = 0x00000002

WM_MEASUREITEM = 0x002C
WM_DRAWITEM = 0x002B
ODS_SELECTED = 0x0001
ODS_GRAYED = 0x0002
ODS_DISABLED = 0x0004
ODS_CHECKED = 0x0008
ODA_DRAWENTIRE = 0x0001
DT_LEFT = 0x0000
DT_VCENTER = 0x0004
DT_SINGLELINE = 0x0020
DEFAULT_GUI_FONT = 17

MENU_BG = (30, 34, 44)
MENU_TEXT = (232, 240, 250)
MENU_SELECT = (126, 222, 206)
MENU_SELECT_TEXT = (24, 27, 36)
MENU_DISABLED = (138, 153, 173)
MENU_SEP = (70, 78, 92)


class MENUITEMINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint),
        ("fMask", ctypes.c_uint),
        ("fType", ctypes.c_uint),
        ("fState", ctypes.c_uint),
        ("wID", ctypes.c_uint),
        ("hSubMenu", wt.HMENU),
        ("hbmpChecked", wt.HBITMAP),
        ("hbmpUnchecked", wt.HBITMAP),
        ("dwItemData", ctypes.c_size_t),
        ("dwTypeData", wt.LPCWSTR),
        ("cch", ctypes.c_uint),
        ("hbmpItem", wt.HBITMAP),
    ]


class MEASUREITEMSTRUCT(ctypes.Structure):
    _fields_ = [
        ("CtlType", ctypes.c_uint),
        ("CtlID", ctypes.c_uint),
        ("itemID", ctypes.c_uint),
        ("itemWidth", ctypes.c_uint),
        ("itemHeight", ctypes.c_uint),
        ("itemData", ctypes.c_size_t),
    ]


class DRAWITEMSTRUCT(ctypes.Structure):
    _fields_ = [
        ("CtlType", ctypes.c_uint),
        ("CtlID", ctypes.c_uint),
        ("itemID", ctypes.c_uint),
        ("itemAction", ctypes.c_uint),
        ("itemState", ctypes.c_uint),
        ("hwndItem", wt.HWND),
        ("hDC", wt.HDC),
        ("rcItem", wt.RECT),
        ("itemData", ctypes.c_size_t),
    ]


class MENUINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD),
        ("fMask", wt.DWORD),
        ("dwStyle", wt.DWORD),
        ("cyMax", ctypes.c_uint),
        ("hbrBack", wt.HBRUSH),
        ("dwContextHelpID", wt.DWORD),
        ("dwMenuData", ctypes.c_size_t),
    ]


def app_data_dir() -> str:
    if os.path.exists(PORTABLE):
        return BASE
    root = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(root, APP_NAME)


CONFIG_PATH = os.path.join(app_data_dir(), "config.json")
CONFIG_DEFAULTS = {
    "skin": "closure",
    "scale": 1.0,
    "x": None,
    "y": None,
    "autostart": False,
    "focus_minutes": 25,
    "break_minutes": 5,
    "show_status": False,
    "sound": True,
    "clicks": 0,
    "first_run": None,
    "lmd": 0,
    "fullscreen_hide": False,
    "focus_history": {},
    "reminded": {},
}


def load_config() -> dict:
    cfg = dict(CONFIG_DEFAULTS)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8-sig") as fh:
            cfg.update(json.load(fh))
    except Exception:
        pass
    if not cfg.get("first_run"):
        cfg["first_run"] = time.time()
    return cfg


def save_config(cfg: dict) -> None:
    try:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ----------------------------------------------------------------- 皮肤：一套帧图就是一套衣服
class Skin:
    def __init__(self, skin_id: str):
        self.dir = os.path.join(SKINS_DIR, skin_id)
        with open(os.path.join(self.dir, "skin.json"), "r", encoding="utf-8-sig") as fh:
            self.meta = json.load(fh)
        self.id = self.meta.get("id", skin_id)
        self.name = self.meta.get("name", skin_id)
        self.fps = int(self.meta.get("fps", 30))
        self.scale = float(self.meta.get("scale", 1.0))
        self.states = self.meta.get("states") or {}
        self.clip_meta = self.meta.get("clips") or {}
        self.credit = self.meta.get("credit", "")
        self.bubble_width = int(self.meta.get("bubbleWidth", 340))

        self.files = {}
        for name in os.listdir(os.path.join(self.dir, "frames")):
            folder = os.path.join(self.dir, "frames", name)
            if not os.path.isdir(folder):
                continue
            self.files[name] = sorted(f for f in os.listdir(folder) if f.endswith(".png"))

        self.lines = {"idle": [], "click": [], "focus": [], "break": []}
        try:
            with open(os.path.join(self.dir, "lines.json"), "r", encoding="utf-8-sig") as fh:
                loaded = json.load(fh)
            self.lines.update({k: v for k, v in loaded.items() if isinstance(v, (list, dict))})
        except Exception:
            pass

        self.cache = {}
        self.order = []
        sample_name = self.states.get("idle") or next(iter(self.files))
        sample = self.frame(sample_name, 0)
        self.width, self.height = sample.size

    def count(self, clip: str) -> int:
        return len(self.files.get(clip, ()))

    def frame(self, clip: str, index: int):
        files = self.files.get(clip)
        if not files:
            return None
        index %= len(files)
        key = (clip, index)
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        try:
            image = Image.open(os.path.join(self.dir, "frames", clip, files[index])).convert("RGBA")
        except Exception:
            return None
        while len(self.order) > 140:
            old = self.order.pop(0)
            self.cache.pop(old, None)
        self.cache[key] = image
        self.order.append(key)
        return image

    def loop_clip(self, state: str):
        value = self.states.get(state)
        return value if isinstance(value, str) and self.count(value) else None

    def click_clips(self):
        value = self.states.get("click")
        if isinstance(value, str):
            value = [value]
        return [c for c in (value or []) if self.count(c)]


def list_skins():
    if not os.path.isdir(SKINS_DIR):
        return []
    found = []
    for name in sorted(os.listdir(SKINS_DIR)):
        path = os.path.join(SKINS_DIR, name, "skin.json")
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8-sig") as fh:
                    meta = json.load(fh)
                found.append((meta.get("id", name), meta.get("name", name)))
            except Exception:
                continue
    return found


def open_url(url):
    """打开浏览器；运行时里没有 webbrowser 时退回到系统默认程序。"""
    try:
        if webbrowser is not None:
            webbrowser.open(url)
            return True
    except Exception:
        pass
    try:
        os.startfile(url)  # noqa: S606 - Windows 专用
        return True
    except Exception:
        return False


def make_font(size: int):
    for candidate in (
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size)
        except Exception:
            continue
    return ImageFont.load_default()


# ----------------------------------------------------------------- 看看电脑累不累（CPU / 内存）
class SystemStats:
    def __init__(self):
        self.cpu = 0.0
        self.ram = 0.0
        self._last = None
        threading.Thread(target=self._loop, daemon=True).start()

    @staticmethod
    def _filetime(value):
        return value.dwLowDateTime | (value.dwHighDateTime << 32)

    def _sample(self):
        idle = wt.FILETIME()
        kernel = wt.FILETIME()
        user = wt.FILETIME()
        if not kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
            return None
        return (self._filetime(idle), self._filetime(kernel), self._filetime(user))

    def _loop(self):
        while True:
            sample = self._sample()
            if sample:
                if self._last:
                    idle_d = sample[0] - self._last[0]
                    total_d = (sample[1] - self._last[1]) + (sample[2] - self._last[2])
                    if total_d > 0:
                        self.cpu = max(0.0, min(100.0, 100.0 * (1.0 - idle_d / total_d)))
                self._last = sample
            mem = MEMORYSTATUSEX()
            mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
                self.ram = float(mem.dwMemoryLoad)
            time.sleep(1.0)


def _clean_icon(value: str) -> str:
    """注册表的 DisplayIcon 常常是 `"C:\\x\\y.exe",0` 这种，剥一下。"""
    if not value:
        return ""
    head = value.split(",")[0].strip().strip('"')
    return head


def _registry_candidates():
    try:
        import winreg
    except Exception:
        return []
    names = ("鹰角启动器", "明日方舟", "Hypergryph", "Arknights")
    found = []
    roots = (
        (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_READ | winreg.KEY_WOW64_64KEY),
        (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_READ | winreg.KEY_WOW64_32KEY),
        (winreg.HKEY_CURRENT_USER, winreg.KEY_READ),
    )
    sub = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    for hive, flag in roots:
        try:
            base = winreg.OpenKey(hive, sub, 0, flag)
        except OSError:
            continue
        for index in range(512):
            try:
                key_name = winreg.EnumKey(base, index)
            except OSError:
                break
            try:
                with winreg.OpenKey(base, key_name) as item:
                    display = str(winreg.QueryValueEx(item, "DisplayName")[0])
                    if not any(name in display for name in names):
                        continue
                    icon = _clean_icon(str(winreg.QueryValueEx(item, "DisplayIcon")[0]))
                    location = str(winreg.QueryValueEx(item, "InstallLocation")[0])
            except OSError:
                continue
            if icon.lower().endswith(".exe"):
                found.append(icon)
            if location:
                for exe in ("Launcher.exe", "Arknights.exe"):
                    found.append(os.path.join(location, exe))
        base.Close()
    return found


def find_arknights(config_path: str = "") -> str:
    """找明日方舟：配置 > 注册表 > 常见目录 > 盘符浅扫。"""
    candidates = []
    if config_path:
        candidates.append(config_path)
    candidates.extend(_registry_candidates())

    for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if not base:
            continue
        for folder in ("Hypergryph Launcher", "Arknights", "Hypergryph"):
            for exe in ("Launcher.exe", "Arknights.exe"):
                candidates.append(os.path.join(base, folder, exe))
                candidates.append(os.path.join(base, "Programs", folder, exe))

    for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
        drive = letter + ":\\"
        if not os.path.isdir(drive):
            continue
        for rel in (
            "Hypergryph Launcher\\Launcher.exe",
            "Program Files\\Hypergryph Launcher\\Launcher.exe",
            "Arknights\\Arknights.exe",
            "Program Files\\Arknights\\Arknights.exe",
        ):
            candidates.append(os.path.join(drive, rel))

    for candidate in candidates:
        if candidate and os.path.isfile(candidate) and candidate.lower().endswith(".exe"):
            return candidate
    return ""


def autostart_command() -> str:
    python = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runtime", "pythonw.exe")
    if not os.path.isfile(python):
        python = os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "pythonw.exe")
    return '"%s" "%s"' % (python, os.path.join(BASE, "pet.py"))


def set_autostart(enabled: bool):
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        )
        if enabled:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, autostart_command())
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
    except Exception:
        pass


# ----------------------------------------------------------------- 正主：可露希尔本人
class Pet:
    def __init__(self):
        self.cfg = load_config()
        self.skin = Skin(self.cfg.get("skin") or "closure")
        self.scale = float(self.cfg.get("scale") or self.skin.scale)
        self.bubble_h = max(96, int(112 * self.scale))

        self.state = "idle"
        self.clip = self.skin.loop_clip("idle") or next(iter(self.skin.files))
        self.index = 0
        self.one_shot = False

        self.bubble_text = ""
        self.bubble_detail = ""
        self.bubble_until = 0.0
        self.bubble_layer = None

        self.width = int(self.skin.width * self.scale)
        self.height = int(self.skin.height * self.scale) + self.bubble_h
        self.base_w = self.width
        self.base_h = self.height - self.bubble_h
        self.pet_scale = 1.0
        self.x, self.y = self._initial_position()

        self.hwnd = None
        self.mem_dc = None
        self.dib = None
        self.bits = None
        self.screen_dc = None
        self._top_cleared = False

        self.font_scale = float(self.cfg.get("font_scale", 1.0))
        self.font = make_font(max(17, int(21 * self.scale)))
        self.font_small = make_font(max(12, int(14 * self.scale)))
        self.font_hud = make_font(max(16, int(26 * self.scale)))

        self._premul = {}
        self._premul_order = []
        self._lock = threading.Lock()

        self.press_point = None
        self.press_screen = (0, 0)
        self.press_origin = (0, 0)
        self.press_time = 0.0
        self.moved = False

        self.focus_until = 0.0
        self.focus_mode = False
        self.focus_total = 0.0
        self.focus_started = 0.0
        self.break_until = 0.0
        self.focus_distracted = 0
        self._click_times = []
        self.hud_layer = None
        self._hud_key = None
        self.last_interaction = time.time()
        self.next_chatter = time.time() + 90
        self.stats = SystemStats()
        self._running = True
        self.recruit_window = None
        self.saver = None
        self.panel = None
        self.ach_panel = None
        self.banners = self._load_banners()
        self.gacha = self._load_gacha()
        self.events = self._load_data("events_prts.json")
        self._last_night_line = 0.0
        self._last_focus_line = 0.0
        self.sticker_until = 0.0
        self.stickers = self._load_stickers()
        self.mood = float(self.cfg.get("mood", 60.0))
        self.mood_ts = float(self.cfg.get("mood_ts", time.time()))
        self._drag_said = False
        self._last_diary = 0.0
        self._battery_low = False
        self._net_down_said = 0.0
        self._last_vol_warn = 0.0
        self._net_ok = None
        self._drag_from_edge = False
        self._last_fullscreen_check = 0.0
        self._was_fullscreen = False
        self._last_remind_check = 0.0
        self._menu_bufs = []
        self._menu_checked = set()
        self._menu_font = None
        self._menu_brushes = []
        self._touch_day()
        if time.time() - float(self.cfg.get("data_ts") or 0) > 12 * 3600:
            self._refresh_data()

        try:
            user32.RegisterHotKey(None, 101, 0, 0xAF)  # 音量+
        except Exception:
            pass
        self._wndproc = WNDPROC(self.wndproc)
        self._register()
        self._create_window()
        self._create_surface()
        self._tick_thread = threading.Thread(target=self._tick_loop, daemon=True)
        self._tick_thread.start()
        threading.Thread(target=self._idle_loop, daemon=True).start()
        self._prefetch(self.clip)

    # ---------- 先把窗口支起来 ----------
    def _register(self):
        wc = WNDCLASSW()
        wc.lpfnWndProc = self._wndproc
        wc.hInstance = kernel32.GetModuleHandleW(None)
        wc.lpszClassName = "DeskPalWindow"
        wc.hCursor = user32.LoadCursorW(None, IDC_ARROW)
        wc.style = CS_DBLCLKS
        user32.RegisterClassW(ctypes.byref(wc))

    def _create_window(self):
        self.hwnd = user32.CreateWindowExW(
            WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TOPMOST,
            "DeskPalWindow",
            "DeskPal",
            WS_POPUP | WS_VISIBLE,
            self.x,
            self.y,
            self.width,
            self.height,
            None,
            None,
            kernel32.GetModuleHandleW(None),
            None,
        )
        user32.ShowWindow(self.hwnd, 5)

    def _create_surface(self):
        self.mem_dc = gdi32.CreateCompatibleDC(None)
        bmi = BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.biWidth = self.width
        bmi.biHeight = -self.height
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        bmi.biCompression = 0
        bits = ctypes.c_void_p()
        self.dib = gdi32.CreateDIBSection(self.mem_dc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        self.bits = bits
        gdi32.SelectObject(self.mem_dc, self.dib)
        self.win = bytearray(self.width * self.height * 4)
        self.screen_dc = user32.GetDC(None)

    def _apply_geometry(self):
        self.width = int(self.base_w * self.pet_scale)
        self.height = int(self.base_h * self.pet_scale) + self.bubble_h
        self._premul.clear()
        self._premul_order.clear()
        try:
            gdi32.DeleteObject(self.dib)
            gdi32.DeleteDC(self.mem_dc)
            user32.ReleaseDC(None, self.screen_dc)
        except Exception:
            pass
        self._create_surface()
        self._top_cleared = False
        user32.SetWindowPos(
            self.hwnd, HWND_TOPMOST, self.x, self.y, self.width, self.height, SWP_NOACTIVATE
        )

    def _set_pet_scale(self, scale):
        scale = max(1.0, min(1.55, round(float(scale), 2)))
        if abs(scale - self.pet_scale) < 0.02:
            return
        self.pet_scale = scale
        self._apply_geometry()

    def _reset_sizes(self):
        self.scale = 1.0
        self.font_scale = 1.0
        self.cfg["scale"] = 1.0
        self.cfg["font_scale"] = 1.0
        save_config(self.cfg)
        self.bubble_h = max(90, int(112 * self.scale))
        self.base_w = int(self.skin.width * self.scale)
        self.base_h = int(self.skin.height * self.scale)
        self._rebuild_fonts()
        self._apply_geometry()
        self.say("恢复默认大小", 3.0)

    def _change_size(self, delta):
        new_scale = max(0.6, min(2.0, round(self.scale + delta, 2)))
        if abs(new_scale - self.scale) < 0.01:
            return
        self.scale = new_scale
        self.cfg["scale"] = new_scale
        save_config(self.cfg)
        self.bubble_h = max(90, int(112 * self.scale))
        self.base_w = int(self.skin.width * self.scale)
        self.base_h = int(self.skin.height * self.scale)
        self._rebuild_fonts()
        self._apply_geometry()
        self.say("人物大小 %d%%" % int(self.scale * 100), 3.0)

    def _initial_position(self):
        screen_w = user32.GetSystemMetrics(0)
        screen_h = user32.GetSystemMetrics(1)
        x = self.cfg.get("x")
        y = self.cfg.get("y")
        if x is None or y is None or not (0 <= x < screen_w and 0 <= y < screen_h):
            x = screen_w - self.width - 24
            y = screen_h - self.height - 64
        return int(x), int(y)

    def _apply_skin(self, skin_id: str):
        try:
            skin = Skin(skin_id)
        except Exception:
            return
        self.skin = skin
        self.cfg["skin"] = skin_id
        self.scale = float(self.cfg.get("scale") or skin.scale)
        self.width = int(skin.width * self.scale)
        self.height = int(skin.height * self.scale) + self.bubble_h
        self._premul.clear()
        self._premul_order.clear()
        self.state = "idle"
        self.clip = skin.loop_clip("idle") or next(iter(skin.files))
        self.index = 0
        self.one_shot = False
        self._rebuild_surface()
        save_config(self.cfg)
        self.say("换装完毕！博士看看这身怎么样？", 4.0)

    def _rebuild_surface(self):
        bmi = BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.biWidth = self.width
        bmi.biHeight = -self.height
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        bits = ctypes.c_void_p()
        self.dib = gdi32.CreateDIBSection(self.mem_dc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        self.bits = bits
        gdi32.SelectObject(self.mem_dc, self.dib)
        self.win = bytearray(self.width * self.height * 4)
        self.bubble_layer = None
        self._top_cleared = False
        user32.SetWindowPos(self.hwnd, HWND_TOPMOST, self.x, self.y, self.width, self.height, SWP_NOACTIVATE)
        self._prefetch(self.clip)

    # ---------- 动画帧：按需解码，别一次全塞进内存 ----------
    def _premultiply(self, image):
        r, g, b, a = image.split()
        return Image.merge(
            "RGBA",
            (ImageChops.multiply(b, a), ImageChops.multiply(g, a), ImageChops.multiply(r, a), a),
        ).tobytes()

    def _premul_frame(self, clip, index):
        total = max(1, self.skin.count(clip))
        index %= total
        key = (clip, index)
        cached = self._premul.get(key)
        if cached is not None:
            return cached
        image = self.skin.frame(clip, index)
        if image is None:
            return None
        target = (self.width, self.height - self.bubble_h)
        if image.size != target:
            image = image.resize(target, Image.LANCZOS)
        data = self._premultiply(image)
        with self._lock:
            if len(self._premul_order) > 120:
                old = self._premul_order.pop(0)
                self._premul.pop(old, None)
            self._premul[key] = data
            self._premul_order.append(key)
        return data

    def _prefetch(self, clip):
        def work():
            for i in range(self.skin.count(clip)):
                if not self._running or self.clip != clip:
                    return
                self._premul_frame(clip, i)
                time.sleep(0.003)

        threading.Thread(target=work, daemon=True).start()

    # ---------- 气泡：博士，听我说 ----------
    def say(self, text, seconds=6.0, detail=""):
        self.bubble_text = text
        self.bubble_detail = detail
        self.bubble_until = time.time() + seconds
        self._build_bubble()

    def _rebuild_fonts(self):
        self.font = make_font(max(13, int(21 * self.scale * self.font_scale)))
        self.font_small = make_font(max(10, int(14 * self.scale * self.font_scale)))
        self.font_hud = make_font(max(13, int(26 * self.scale * self.font_scale)))
        if self.bubble_text:
            self._build_bubble()

    def _change_font(self, delta):
        self.font_scale = max(0.7, min(1.8, round(self.font_scale + delta, 2)))
        self.cfg["font_scale"] = self.font_scale
        save_config(self.cfg)
        self._rebuild_fonts()
        self.say("字号 %d%%" % int(self.font_scale * 100), 3.0)

    def _build_bubble(self):
        if not self.bubble_text:
            self.bubble_layer = None
            return
        canvas = Image.new("RGBA", (self.width, self.bubble_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        pad = 14
        max_w = min(self.width - 16, int(self.skin.bubble_width * self.scale))

        def wrap(text, font):
            # 中文标点不落到行首；日期/时间这种 ASCII 串不拆开
            limit = max_w - pad * 2 - draw.textlength("，", font=font)
            units, buf = [], ""
            for ch in text:
                if ch.isascii() and (ch.isalnum() or ch in "-:/._+~%"):
                    buf += ch
                    continue
                if buf:
                    units.append(buf)
                    buf = ""
                units.append(ch)
            if buf:
                units.append(buf)

            lines, current = [], ""
            for unit in units:
                if draw.textlength(current + unit, font=font) > limit and current:
                    if unit in "，。！？、；：）】」』…%":
                        current += unit
                        continue
                    lines.append(current)
                    current = unit
                else:
                    current += unit
            if current:
                lines.append(current)
            return lines

        main_lines = wrap(self.bubble_text, self.font)[:3]
        if len(main_lines) == 3:
            wrapped = wrap(self.bubble_text, self.font)
            if len(wrapped) > 3:
                main_lines[-1] = main_lines[-1][:-1] + "…"
        detail_lines = wrap(self.bubble_detail, self.font_small)[:6] if self.bubble_detail else []

        main_h = int(self.font.size * 1.5)
        sub_h = int(self.font_small.size * 1.5)
        box_h = pad * 2 + main_h * len(main_lines) + sub_h * len(detail_lines) - 6
        widths = [draw.textlength(line, font=self.font) for line in main_lines]
        widths += [draw.textlength(line, font=self.font_small) for line in detail_lines]
        box_w = min(max_w, int(max(widths, default=20)) + pad * 2)

        left = (self.width - box_w) // 2
        top = max(2, self.bubble_h - box_h - 8)

        draw.rounded_rectangle(
            [left + 2, top + 3, left + box_w + 2, top + box_h + 3], radius=12, fill=(0, 0, 0, 60)
        )
        draw.rounded_rectangle([left, top, left + box_w, top + box_h], radius=12, fill=(24, 27, 36, 244))
        draw.rounded_rectangle(
            [left, top, left + box_w, top + box_h], radius=12, outline=(255, 255, 255, 40), width=1
        )

        y = top + pad - 2
        for line in main_lines:
            draw.text((left + pad, y), line, font=self.font, fill=(240, 244, 250, 255))
            y += main_h
        for line in detail_lines:
            draw.text((left + pad, y), line, font=self.font_small, fill=(150, 200, 220, 235))
            y += sub_h

        cx = left + box_w // 2
        draw.polygon(
            [(cx - 8, top + box_h), (cx + 8, top + box_h), (cx, top + box_h + 10)], fill=(24, 27, 36, 244)
        )
        self.bubble_layer = self._premultiply(canvas)

    # ---------- 画到屏幕上 ----------
    def _render(self):
        frame = self._premul_frame(self.clip, self.index)
        if frame is None:
            return
        stride = self.width * 4
        offset = self.bubble_h * stride
        self.win[offset:offset + len(frame)] = frame
        if self.bubble_layer is not None:
            self.win[:offset] = self.bubble_layer
            self._top_cleared = False
        elif self.hud_layer is not None:
            self.win[:offset] = self.hud_layer
            self._top_cleared = False
        elif not self._top_cleared:
            self.win[:offset] = bytes(offset)
            self._top_cleared = True
        ctypes.memmove(self.bits, bytes(self.win), len(self.win))
        blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
        size = SIZE(self.width, self.height)
        dst = POINT(self.x, self.y)
        src = POINT(0, 0)
        user32.UpdateLayeredWindow(
            self.hwnd, self.screen_dc, ctypes.byref(dst), ctypes.byref(size),
            self.mem_dc, ctypes.byref(src), 0, ctypes.byref(blend), ULW_ALPHA,
        )

    # ---------- 心跳：30fps，不卡 ----------
    def _tick_loop(self):
        winmm.timeBeginPeriod(1)
        interval = 1.0 / max(10, self.skin.fps)
        schedule = time.perf_counter()
        while self._running:
            schedule += interval
            delay = schedule - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            else:
                schedule = time.perf_counter()
            user32.PostMessageW(self.hwnd, WM_APP_TICK, 0, 0)
        winmm.timeEndPeriod(1)

    def _idle_loop(self):
        while self._running:
            time.sleep(5)
            now = time.time()
            self._check_achievements()
            self._decay_mood(now)
            self._poll_system(now)
            self._check_fullscreen(now)
            self._check_reminders(now)
            if self.mood >= 80 and not self.bubble_text and not self.focus_mode and random.random() < 0.12:
                self.say(random.choice(self.skin.lines.get("happy") or ["博士~ 今天也一起加油吧。"]), 7.0)
                clip = self.skin.loop_clip("happy")
                if clip:
                    self.state = "click"
                    self.clip = clip
                    self.index = 0
                    self.one_shot = True
                    self._prefetch(clip)
            if now >= self.next_chatter and not self.bubble_text:
                pool = self.skin.lines.get("idle") or []
                if pool:
                    self.say(random.choice(pool), 6.0)
                self.next_chatter = now + random.uniform(240, 480)

            if now - self.last_interaction > 600 and not self.focus_mode and not self.bubble_text:
                sleep_clip = self.skin.loop_clip("sleep")
                if sleep_clip and self.state != "sleep":
                    self.state = "sleep"
                    self.clip = sleep_clip
                    self.index = 0
                    self.one_shot = False
                    self._prefetch(self.clip)

    # ---------- 专注：进度条、休息、统计 ----------
    def _focus_stats(self):
        today = time.strftime("%Y-%m-%d")
        stats = self.cfg.get("focus") or {}
        if stats.get("date") != today:
            stats = {"date": today, "rounds": 0, "minutes": 0}
        return stats

    def _tick_focus(self, now):
        if self.focus_mode:
            if now >= self.focus_until:
                self._complete_focus()
            else:
                self._update_hud(now)
        elif self.break_until:
            if now >= self.break_until:
                self.break_until = 0.0
                self.hud_layer = None
                self._hud_key = None
                if self.cfg.get("sound", True):
                    try:
                        winsound.MessageBeep(winsound.MB_ICONASTERISK)
                    except Exception:
                        pass
                self._stop_saver()
                self._set_pet_scale(1.0)
                self.say(random.choice(self.skin.lines.get("break_end") or ["休息结束，回来干活啦！"]), 6.0)
            else:
                self._update_hud(now)
        elif self.hud_layer is not None:
            self.hud_layer = None
            self._hud_key = None

    def _update_hud(self, now):
        if self.focus_mode:
            remaining = max(0, int(self.focus_until - now))
            total = max(1, int(self.focus_total))
            key = ("focus", remaining)
        else:
            remaining = max(0, int(self.break_until - now))
            total = max(1, int(self.cfg.get("break_minutes", 5)) * 60)
            key = ("break", remaining)
        if key == self._hud_key:
            return
        self._hud_key = key
        self.hud_layer = self._premultiply(self._draw_hud(key[0], remaining, total))

    def _start_saver(self):
        path = os.path.join(self.skin.dir, "stickers", "focus_card_cut.png")
        if not os.path.isfile(path):
            return
        try:
            if self.saver is None:
                self.saver = screensaver.Screensaver(path, width=int(280 * self.scale))
            self.saver.start()
        except Exception:
            self.saver = None

    def _stop_saver(self):
        if self.saver is not None:
            try:
                self.saver.stop()
            except Exception:
                pass

    def _hud_icon(self, mode):
        name = "sold_out_cut"
        cache = getattr(self, "_hud_icon_cache", None)
        if cache is None:
            cache = {}
            self._hud_icon_cache = cache
        if name in cache:
            return cache[name]
        image = None
        path = self.stickers.get(name)
        if path:
            try:
                image = Image.open(path).convert("RGBA")
            except Exception:
                image = None
        cache[name] = image
        return image

    def _draw_hud(self, mode, remaining, total):
        canvas = Image.new("RGBA", (self.width, self.bubble_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        pill_w = self.width - int(10 * self.scale)
        pill_h = int(96 * self.scale)
        left = (self.width - pill_w) // 2
        top = 4
        draw.rounded_rectangle(
            [left, top, left + pill_w, top + pill_h], radius=16, fill=(24, 27, 36, 240)
        )
        draw.rounded_rectangle(
            [left, top, left + pill_w, top + pill_h],
            radius=16,
            outline=(255, 255, 255, 40),
            width=1,
        )

        minutes, seconds = divmod(remaining, 60)
        clock = "%02d:%02d" % (minutes, seconds)
        label = ("专注 %s" if mode == "focus" else "休息 %s") % clock

        text_left = left + int(14 * self.scale)
        icon = self._hud_icon(mode)
        if icon is not None:
            icon_h = pill_h - int(18 * self.scale)
            ratio = icon_h / float(icon.height)
            icon_img = icon.resize((max(1, int(icon.width * ratio)), icon_h), Image.LANCZOS)
            canvas.alpha_composite(icon_img, (left + int(8 * self.scale), top + int(9 * self.scale)))
            text_left = left + int(8 * self.scale) + icon_img.width + int(10 * self.scale)

        right_pad = int(16 * self.scale)
        text_w = draw.textlength(label, font=self.font_hud)
        text_x = text_left + max(0, (left + pill_w - right_pad - text_left - text_w) / 2)
        draw.text((text_x, top + int(6 * self.scale)), label, font=self.font_hud, fill=(232, 240, 250, 245))

        bar_l = left + int(16 * self.scale)
        bar_r = left + pill_w - int(16 * self.scale)
        bar_y = top + pill_h - int(22 * self.scale)
        bar_h = int(11 * self.scale)
        draw.rounded_rectangle([bar_l, bar_y, bar_r, bar_y + bar_h], radius=5, fill=(255, 255, 255, 46))
        if total > 0:
            ratio = max(0.0, min(1.0, 1.0 - remaining / float(total)))
            fill_r = bar_l + max(8, (bar_r - bar_l) * ratio)
            if mode == "focus":
                color = (126, 222, 206, 240)
                if remaining <= 60 and int(remaining) % 2 == 0:
                    color = (255, 120, 120, 248)
            else:
                color = (255, 199, 120, 240)
            draw.rounded_rectangle([bar_l, bar_y, fill_r, bar_y + bar_h], radius=5, fill=color)
        return canvas

    def _complete_focus(self):
        minutes = int(round(self.focus_total / 60))
        stats = self._focus_stats()
        stats["rounds"] = int(stats.get("rounds", 0)) + 1
        stats["minutes"] = int(stats.get("minutes", 0)) + minutes
        self.cfg["focus"] = stats
        save_config(self.cfg)
        self._add_mood(8.0)

        coins = (minutes * COIN_PER_10MIN) // 10
        self._add_coins(coins)
        today = time.strftime("%Y-%m-%d")
        hist = self.cfg.get("focus_history") or {}
        day = hist.get(today) or {"rounds": 0, "minutes": 0}
        day["rounds"] = int(day.get("rounds", 0)) + 1
        day["minutes"] = int(day.get("minutes", 0)) + minutes
        hist[today] = day
        self.cfg["focus_history"] = hist
        save_config(self.cfg)

        self.focus_mode = False
        self.focus_total = 0.0
        self.hud_layer = None
        self._hud_key = None

        clips = self.skin.click_clips()
        if clips:
            self.state = "click"
            self.clip = random.choice(clips)
            self.index = 0
            self.one_shot = True
            self._prefetch(self.clip)

        break_minutes = int(self.cfg.get("break_minutes", 5))
        self.break_until = time.time() + break_minutes * 60
        detail = "今天第 %d 轮，+%d 龙门币，休息 %d 分钟" % (stats["rounds"], coins, break_minutes)
        if self.focus_distracted:
            detail += "，中间戳了我 %d 次" % self.focus_distracted
        self.say(random.choice(self.skin.lines.get("focus_done") or ["完成一轮！"]), 9.0, detail)
        if self.cfg.get("sound", True):
            try:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                pass

    def _set_state(self, state):
        clip = self.skin.loop_clip(state) or self.skin.loop_clip("idle")
        if not clip:
            return
        self.state = state
        self.clip = clip
        self.index = 0
        self.one_shot = False
        self._prefetch(clip)

    def _on_tick(self):
        total = max(1, self.skin.count(self.clip))
        if self.one_shot and self.index >= total - 1:
            self._set_state("focus" if self.focus_mode else "idle")
        else:
            self.index = (self.index + 1) % total
        now = time.time()
        if self.sticker_until and now > self.sticker_until:
            self.sticker_until = 0.0
            self.bubble_layer = None
        if self.bubble_text and now > self.bubble_until:
            self.bubble_text = ""
            self.bubble_detail = ""
            self.bubble_layer = None
        if now - self._last_diary > 300:
            self._last_diary = now
            self._write_diary()
        self._tick_focus(now)
        self._render()

    # ---------- 互动：戳我、计时、看状态 ----------
    def _wake(self):
        self.last_interaction = time.time()
        if self.state == "sleep":
            self._set_state("focus" if self.focus_mode else "idle")

    def _on_click(self):
        self._wake()
        now = time.time()
        recent = [t for t in self._click_times if now - t < 2.5]
        recent.append(now)
        self._click_times = recent[-6:]
        rapid = len(recent) >= 4

        if self.focus_mode or self.break_until:
            self.focus_distracted += 1
            clips = self.skin.click_clips()
            if clips:
                self.state = "click"
                self.clip = random.choice(clips)
                self.index = 0
                self.one_shot = True
                self._prefetch(self.clip)
            key = "break_click" if self.break_until else "focus"
            fallback = "你想让我过劳死吗，博士" if self.break_until else "别分心，博士。"
            self.say(random.choice(self.skin.lines.get(key) or [fallback]), 4.5)
            return

        self.cfg["clicks"] = int(self.cfg.get("clicks", 0)) + 1
        day = time.strftime("%Y-%m-%d")
        log = self.cfg.get("click_day") or {}
        if log.get("date") != day:
            log = {"date": day, "n": 0}
        log["n"] = int(log.get("n", 0)) + 1
        self.cfg["click_day"] = log
        save_config(self.cfg)
        self._check_achievements()

        clips = self.skin.click_clips()
        if clips:
            self.state = "click"
            self.clip = random.choice(clips)
            self.index = 0
            self.one_shot = True
            self._prefetch(self.clip)

        self._add_mood(1.0)
        hour = datetime.datetime.now().hour
        if not rapid and self.stickers and random.random() < 0.12:
            if self._say_sticker(random.choice(sorted(self.stickers))):
                return
        if self._mood_is_low() and not rapid:
            self.say(random.choice(self.skin.lines.get("cold") or ["……嗯。"]) , 5.0)
            return
        if rapid:
            pool = self.skin.lines.get("click_rapid") or ["我现在就让凯尔希把你挂舰桥上"]
        elif (hour >= 23 or hour < 5) and time.time() - self._last_night_line > 2700:
            pool = self.skin.lines.get("click_night") or ["哈....欠，博士，要来一杯深夜咖啡吗"]
            self._last_night_line = time.time()
        else:
            pool = self.skin.lines.get("click") or ["烧烤味饼干，来一片？"]
        self.say(random.choice(pool), 5.0)

    def _toggle_focus(self):
        if self.focus_mode:
            spent = int((time.time() - self.focus_started) // 60)
            self.focus_mode = False
            self.focus_total = 0.0
            self.hud_layer = None
            self._hud_key = None
            self._stop_saver()
            self._set_pet_scale(1.0)
            self._set_state("idle")
            self.say(random.choice(self.skin.lines.get("focus_abandon") or ["行，这轮就记 %d 分钟，下次补上。" % spent]), 5.0, "这轮记了 %d 分钟" % spent)
            return
        minutes = int(self.cfg.get("focus_minutes", 25))
        self.focus_mode = True
        self.focus_total = float(minutes * 60)
        self.focus_started = time.time()
        self.focus_distracted = 0
        self._click_times = []
        self.break_until = 0.0
        self.focus_until = self.focus_started + self.focus_total
        self._set_state("focus")
        self._set_pet_scale(1.3)
        self._start_saver()
        clip = self.skin.loop_clip("happy")
        if clip:
            self.state = "click"
            self.clip = clip
            self.index = 0
            self.one_shot = True
            self._prefetch(clip)
        if self.cfg.get("sound", True):
            try:
                winsound.MessageBeep(winsound.MB_OK)
            except Exception:
                pass
        opening = self.skin.lines.get("focus_start") or []
        use_special = opening and (time.time() - self._last_focus_line > 1200) and random.random() < 0.35
        if use_special:
            self._last_focus_line = time.time()
            self.say(random.choice(opening), 7.0, "%d 分钟，到点我叫你" % minutes)
        else:
            self.say("开始专注，%d 分钟。" % minutes, 5.0, "到点我叫你")
        if self.cfg.get("sound", True):
            try:
                winsound.MessageBeep(winsound.MB_OK)
            except Exception:
                pass

    def _show_status(self):
        cpu = int(round(self.stats.cpu))
        ram = int(round(self.stats.ram))
        self.say(
            "CPU %d%% · 内存 %d%%" % (cpu, ram),
            6.0,
            "让我瞧瞧你的显卡多少钱",
        )

    def _play_arknights(self):
        path = find_arknights(str(self.cfg.get("arknights_path") or ""))
        if not path:
            self.say("博士，罗德岛好像炸了", 7.0, "没找到明日方舟，帮我看下它装哪儿了？")
            return
        try:
            subprocess.Popen([path], cwd=os.path.dirname(path))
        except Exception:
            self.say("博士，罗德岛好像炸了", 7.0, "启动失败：%s" % path)
            return
        self.say("走走走，航线批下来了！", 6.0, "正在给你开明日方舟……")

    # ---------- 公招 / 卡池 / 成就 ----------
    def _open_recruit(self):
        if self.recruit_window is None:
            self.recruit_window = recruit.RecruitWindow(self.hwnd)
        self.recruit_window.show()

    @staticmethod
    def _load_banners():
        try:
            with open(os.path.join(BASE, "data", "banners.json"), "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return []

    @staticmethod
    def _load_data(name):
        try:
            with open(os.path.join(BASE, "data", name), "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return []

    @staticmethod
    def _load_gacha():
        try:
            with open(os.path.join(BASE, "data", "gacha_prts.json"), "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return []

    @staticmethod
    def _fmt_left(seconds):
        seconds = int(max(0, seconds))
        days, rest = divmod(seconds, 86400)
        hours, rest = divmod(rest, 3600)
        minutes, _ = divmod(rest, 60)
        if days:
            return "%d 天 %d 小时" % (days, hours)
        if hours:
            return "%d 小时 %d 分" % (hours, minutes)
        return "%d 分钟" % minutes

    def _refresh_data(self, manual=False):
        def work():
            try:
                result = data_updater.update_all(os.path.join(BASE, "data"))
            except Exception:
                result = {"ok": False, "gacha": 0, "events": 0}
            if result.get("ok"):
                self.gacha = self._load_gacha()
                self.events = self._load_data("events_prts.json")
                self.cfg["data_ts"] = time.time()
                save_config(self.cfg)
                if manual:
                    self.say("数据更新好了", 6.0,
                             "卡池 %d 条 · 活动 %d 条" % (result["gacha"], result["events"]))
            elif manual:
                self.say("更新失败", 6.0, "网络不通，先用手上这份")

        threading.Thread(target=work, daemon=True).start()

    def _show_banners(self):
        now = time.time()

        # PRTS 的数据里带卡池正式名和 UP，按结束时间对上就用它
        prts = []
        for item in self.gacha:
            prts.append((item.get("end", 0), item.get("name") or "", item.get("up6") or []))

        def real_name(end_at, fallback):
            for prts_end, name, up in prts:
                if prts_end and abs(prts_end - end_at) <= 3 * 3600:
                    return name, up
            return fallback, []

        entries = []
        for item in self.banners:
            label = BANNER_TYPES.get(item.get("type", ""), "寻访")
            name, up = real_name(item.get("end", 0), label)
            entries.append((item.get("open", 0), item.get("end", 0), name, up))
        for item in self.gacha:
            entries.append((item.get("start", 0), item.get("end", 0), item.get("name") or "寻访", item.get("up6") or []))

        entries = [e for e in entries if 0 < (e[1] - e[0]) <= 400 * 86400]
        alive = [e for e in entries if e[1] > now and e[0] <= now]
        if not alive:
            self.say("卡池数据过期了", 6.0, "右键「刷新卡池 / 活动」试试")
            return

        alive.sort(key=lambda e: e[1])
        rows = []
        for start_at, end_at, name, up in alive[:10]:
            end_text = datetime.datetime.fromtimestamp(end_at).strftime("%m-%d %H:%M")
            left_text = self._fmt_left(end_at - now)
            if up:
                name = "%s · %s" % (name, "、".join(up[:2]))
            rows.append((name, end_text, left_text, end_at - now < 86400))

        if self.panel is None:
            self.panel = infopanel.InfoPanel()
        anchor = (self.x + self.width // 2, self.y)
        try:
            self.panel.show("现在开着 %d 个卡池" % len(alive), rows, anchor=anchor)
        except Exception:
            lines = ["%s · 还有 %s" % (r[0], r[2]) for r in rows[:6]]
            self.say("现在开着 %d 个卡池" % len(alive), 12.0, "；".join(lines))

    def _load_stickers(self):
        folder = os.path.join(self.skin.dir, "stickers")
        found = {}
        for name in ("sold_out", "bargain"):
            path = os.path.join(folder, name + ".png")
            if os.path.isfile(path):
                found[name] = path
        return found

    def _add_mood(self, delta):
        self.mood = max(0.0, min(100.0, self.mood + delta))
        self.mood_ts = time.time()
        self.cfg["mood"] = round(self.mood, 1)
        self.cfg["mood_ts"] = self.mood_ts
        save_config(self.cfg)

    def _decay_mood(self, now):
        idle_hours = (now - self.mood_ts) / 3600.0
        if idle_hours < 0.5:
            return
        loss = min(12.0, idle_hours * 2.0)
        self.mood = max(0.0, self.mood - loss)
        self.mood_ts = now
        self.cfg["mood"] = round(self.mood, 1)
        self.cfg["mood_ts"] = now
        save_config(self.cfg)

    def _mood_is_low(self):
        return self.mood < 30

    def _say_sticker(self, name, seconds=4.5):
        path = self.stickers.get(name)
        if not path:
            return False
        try:
            img = Image.open(path).convert("RGBA")
        except Exception:
            return False
        max_w = self.width - 24
        max_h = self.bubble_h - 26
        ratio = min(max_w / float(img.width), max_h / float(img.height), 1.0)
        if ratio < 1.0:
            img = img.resize((max(1, int(img.width * ratio)), max(1, int(img.height * ratio))), Image.LANCZOS)
        canvas = Image.new("RGBA", (self.width, self.bubble_h), (0, 0, 0, 0))
        left = (self.width - img.width) // 2
        top = max(2, self.bubble_h - img.height - 10)
        canvas.alpha_composite(img, (left, top))
        self.bubble_layer = self._premul_layer(canvas)
        self.bubble_text = ""
        self.bubble_detail = ""
        self.sticker_until = time.time() + seconds
        return True

    def _premul_layer(self, canvas):
        return self._premultiply(canvas)

    def _feed(self):
        feeds = int(self.cfg.get("feeds", 0)) + 1
        self.cfg["feeds"] = feeds
        self._add_mood(6)
        save_config(self.cfg)
        pool = self.skin.lines.get("feed") or ["用你的钱哦博士，狠狠加糖"]
        if feeds >= 3 and feeds % 3 == 0:
            self.say(random.choice(pool), 8.0, "……顺便，去 github.com/Amiya404/deskpal 点个星星嘛")
        else:
            self.say(random.choice(pool), 6.0, "心情 +6（现在 %d）" % int(self.mood))
        if self.skin.loop_clip("celebrate"):
            self.state = "click"
            self.clip = self.skin.loop_clip("celebrate")
            self.index = 0
            self.one_shot = True
            self._prefetch(self.clip)

    # ---------- 系统事件 / 日记 ----------
    def _poll_system(self, now):
        try:
            state = wininet.InternetGetConnectedState(ctypes.byref(ctypes.c_ulong(0)), 0)
        except Exception:
            state = 1
        if self._net_ok is None:
            self._net_ok = bool(state)
        elif self._net_ok and not state and now - self._net_down_said > 300:
            self._net_ok = False
            self._net_down_said = now
            self.say(random.choice(self.skin.lines.get("net_lost") or ["世界上最远的距离是没有网络。。"]), 7.0)
        elif not self._net_ok and state:
            self._net_ok = True

        power = SYSTEM_POWER_STATUS()
        if kernel32.GetSystemPowerStatus(ctypes.byref(power)):
            low = power.ACLineStatus == 0 and power.BatteryLifePercent != 255 and power.BatteryLifePercent < 20
            if low and not self._battery_low:
                self._battery_low = True
                self.say(random.choice(self.skin.lines.get("battery_low") or ["博士！博士！没电了！！"]), 8.0)
            elif not low and power.ACLineStatus == 1:
                self._battery_low = False

        if now - self._last_diary > 600:
            self._last_diary = now
            self._write_diary()

    def _write_diary(self):
        today = time.strftime("%Y-%m-%d")
        clicks = int((self.cfg.get("click_day") or {}).get("n", 0))
        focus = self._focus_stats()
        line = "%s  戳了 %d 次，专注 %d 轮（%d 分钟），心情 %d" % (
            today, clicks, int(focus.get("rounds", 0)), int(focus.get("minutes", 0)), int(self.mood)
        )
        earliest = os.path.join(BASE, "日记.md")
        newest = os.path.join(app_data_dir(), "日记.md")
        old = ""
        for path in (earliest, newest):
            try:
                if os.path.isfile(path):
                    with io.open(path, "r", encoding="utf-8") as fh:
                        old = fh.read()
                    break
            except Exception:
                continue
        rows = [item for item in old.splitlines() if item.strip() and not item.startswith(today)]
        rows.append(line)
        body = "\n".join(rows) + "\n"
        for path in (newest, earliest):
            try:
                tmp = path + ".tmp"
                with io.open(tmp, "w", encoding="utf-8") as fh:
                    fh.write(body)
                os.replace(tmp, path)
                return
            except Exception:
                continue

    def _touch_day(self):
        today = time.strftime("%Y-%m-%d")
        days = self.cfg.get("days") or []
        if today not in days:
            days.append(today)
            days = days[-400:]
            self.cfg["days"] = days
            save_config(self.cfg)
        return days

    def _unlock(self, key):
        got = self.cfg.get("achievements") or {}
        if key in got:
            return False
        got[key] = int(time.time())
        self.cfg["achievements"] = got
        save_config(self.cfg)
        custom = (self.skin.lines.get("achieve") or {}).get(key)
        self.say(custom or ACHIEVEMENT_NAMES.get(key, key), 9.0,
                 "已收入成就册（被戳 %d 次）" % int(self.cfg.get("clicks", 0)))
        return True

    def _check_achievements(self):
        days = self.cfg.get("days") or []
        log = self.cfg.get("click_day") or {}
        focus = self._focus_stats()

        if len(days) >= 7:
            self._unlock("week")
        if len(days) >= 30:
            self._unlock("month")
        if int(log.get("n", 0)) >= 100:
            self._unlock("poke100")
        if int(focus.get("rounds", 0)) >= 1:
            self._unlock("first_focus")
        if int(focus.get("minutes", 0)) >= 100:
            self._unlock("focus100")
        hour = datetime.datetime.now().hour
        if 2 <= hour < 5:
            self._unlock("night")

    def _show_events(self):
        events = self.events
        if not events:
            self.say("活动数据没读到", 6.0, "跑一下 tools/fetch_events.py")
            return
        now = time.time()
        upcoming = [e for e in events if e["start"] > now]
        if upcoming:
            item = min(upcoming, key=lambda e: e["start"])
            when = datetime.datetime.fromtimestamp(item["start"]).strftime("%m-%d %H:%M")
            self.say(item["name"], 9.0,
                     "%s 开始 · 还有 %s" % (when, self._fmt_left(item["start"] - now)))
            return
        started = [e for e in events if e["start"] <= now]
        if started:
            item = max(started, key=lambda e: e["start"])
            when = datetime.datetime.fromtimestamp(item["start"]).strftime("%m-%d %H:%M")
            self.say(item["name"], 9.0,
                     "%s 开始 · 已经 %s 了" % (when, self._fmt_left(now - item["start"])))

    def _show_achievements(self):
        got = self.cfg.get("achievements") or {}
        items = []
        for key, name, hint in ACHIEVEMENTS:
            items.append((key, name, hint, key in got))
        if self.ach_panel is None:
            self.ach_panel = achpanel.AchievementsPanel()
        try:
            self.ach_panel.show(items, anchor=(self.x + self.width // 2, self.y))
        except Exception:
            if not got:
                self.say("成就册还是空的", 6.0, "多陪陪我，或者熬个夜？")
            else:
                names = [ACHIEVEMENT_NAMES.get(k, k) for k in got]
                self.say("已解锁 %d 个成就" % len(names), 9.0, "、".join(names[:4]))

    # ---------- 龙门币 / 咖啡店 / 专注报告 / 全屏 / 提醒 ----------
    def _coins(self):
        return int(self.cfg.get("lmd", 0))

    def _add_coins(self, n):
        self.cfg["lmd"] = max(0, self._coins() + int(n))
        save_config(self.cfg)

    def _spend_coins(self, n):
        self.cfg["lmd"] = max(0, self._coins() - int(n))
        save_config(self.cfg)

    def _buy_coffee(self, key):
        target = next((it for it in COFFEE_MENU if it[0] == key), None)
        if not target:
            return
        _, name, price = target
        if self._coins() < price:
            self.say("龙门币不够哦，别看我，不是我贪的", 5.0,
                     "%s 要 %d 龙门币，你现在只有 %d" % (name, price, self._coins()))
            return
        self._spend_coins(price)
        self._add_mood(15)
        line = (self.skin.lines.get("coffee") or {}).get(key) or "嗝，好喝。"
        self.say(line, 8.0, "%s -%d 龙门币（剩 %d）" % (name, price, self._coins()))
        if key == "pour_over":
            self._unlock("pour_over")
        clip = self.skin.loop_clip("celebrate")
        if clip:
            self.state = "click"
            self.clip = clip
            self.index = 0
            self.one_shot = True
            self._prefetch(clip)

    def _show_focus_report(self):
        hist = self.cfg.get("focus_history") or {}
        days = self.cfg.get("days") or []
        today = time.strftime("%Y-%m-%d")

        today_rounds = int((hist.get(today) or {}).get("rounds", 0))
        today_minutes = int((hist.get(today) or {}).get("minutes", 0))

        now = datetime.datetime.now()
        monday = (now - datetime.timedelta(days=now.weekday())).strftime("%Y-%m-%d")
        week_rounds = week_minutes = 0
        for d, v in hist.items():
            if d >= monday:
                week_rounds += int(v.get("rounds", 0))
                week_minutes += int(v.get("minutes", 0))

        dates = sorted(d for d, v in hist.items() if int(v.get("rounds", 0)) > 0)
        streak = best = 0
        prev = None
        for d in dates:
            if prev is None:
                streak = 1
            else:
                delta = (datetime.datetime.strptime(d, "%Y-%m-%d") - datetime.datetime.strptime(prev, "%Y-%m-%d")).days
                streak = streak + 1 if delta == 1 else 1
            best = max(best, streak)
            prev = d

        self.say(
            "本周专注 %d 次 · 共 %d 分钟" % (week_rounds, week_minutes),
            10.0,
            "今天 %d 次（%d 分钟）· 陪伴 %d 天 · 最长连续 %d 天" % (today_rounds, today_minutes, len(days), best),
        )

    def _is_fullscreen_foreground(self):
        try:
            hwnd = user32.GetForegroundWindow()
            if not hwnd or hwnd == self.hwnd:
                return False
            rect = wt.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            w = rect.right - rect.left
            h = rect.bottom - rect.top
            sw = user32.GetSystemMetrics(0)
            sh = user32.GetSystemMetrics(1)
            style = user32.GetWindowLongW(hwnd, -16)  # GWL_STYLE
            has_caption = bool(style & 0x00C00000)  # WS_CAPTION
            return w >= sw and h >= sh and not has_caption
        except Exception:
            return False

    def _set_topmost(self, on):
        after = HWND_TOPMOST if on else wt.HWND(-2)  # HWND_NOTOPMOST
        try:
            user32.SetWindowPos(self.hwnd, after, self.x, self.y, self.width, self.height, SWP_NOACTIVATE)
        except Exception:
            pass

    def _check_fullscreen(self, now):
        if now - self._last_fullscreen_check < 2:
            return
        self._last_fullscreen_check = now
        if not self.cfg.get("fullscreen_hide"):
            if self._was_fullscreen:
                self._was_fullscreen = False
                self._set_topmost(True)
            return
        full = self._is_fullscreen_foreground()
        if full != self._was_fullscreen:
            self._was_fullscreen = full
            self._set_topmost(not full)

    def _check_reminders(self, now):
        if now - self._last_remind_check < 600:
            return
        self._last_remind_check = now
        reminded = self.cfg.get("reminded") or {}

        def once(key):
            if reminded.get(key):
                return False
            reminded[key] = 1
            self.cfg["reminded"] = reminded
            save_config(self.cfg)
            return True

        for b in self.banners:
            end = b.get("end") or 0
            if not end:
                continue
            left = end - now
            bid = b.get("id") or b.get("name") or str(end)
            name = b.get("name") or "卡池"
            if 0 < left <= 2 * 3600 and once("b:%s:2h" % bid):
                self.say("『%s』还有 %s 就过期了，博士不要忘了抽啊？" % (name, self._fmt_left(left)), 10.0,
                         "什么，没玉？想要可露希尔大减价吗")
            elif 0 < left <= 24 * 3600 and once("b:%s:24h" % bid):
                self.say("『%s』还有 %s 过期，博士不要忘了抽啊？" % (name, self._fmt_left(left)), 10.0,
                         "什么，没玉？想要可露希尔大减价吗")
        for e in self.events:
            start = e.get("start") or 0
            if not start:
                continue
            left = start - now
            eid = e.get("name") or str(start)
            if 0 < left <= 24 * 3600 and once("e:%s:24h" % eid):
                self.say("『%s』还有 %s 就要开始了，博士。" % (e.get("name") or "活动", self._fmt_left(left)), 9.0, "别忘了")

    def _check_update(self, manual=False):
        def work():
            import urllib.request

            tag = ""
            url = DOWNLOAD_PAGE
            for source in UPDATE_SOURCES:
                try:
                    request = urllib.request.Request(source, headers={"User-Agent": "DeskPal/" + APP_VERSION})
                    with urllib.request.urlopen(request, timeout=8) as response:
                        body = response.read().decode("utf-8", "replace").strip()
                    if source == RELEASES_API:
                        info = json.loads(body)
                        tag = (info.get("tag_name") or "").lstrip("v")
                        url = info.get("html_url") or DOWNLOAD_PAGE
                    else:
                        tag = body.splitlines()[0].lstrip("v")
                    if tag:
                        break
                except Exception:
                    continue

            if not tag:
                if manual:
                    self.say("连不上 GitHub，博士你是不是又断网了", 6.0, "过会儿再点「检查更新」试试")
                return

            self.latest_version = tag
            self.latest_url = url
            self.cfg["last_update_check"] = time.time()
            save_config(self.cfg)

            def parts(value):
                return [int(x) for x in re.findall(r"\d+", value)[:3]]

            try:
                has_new = parts(tag) > parts(APP_VERSION)
            except Exception:
                has_new = False

            if has_new:
                self.say(
                    "新的 %s 出了，博士" % tag,
                    10.0,
                    "右键「检查更新」去拿，我不负责帮你自动换装的",
                )
                if manual:
                    open_url(url)
            elif manual:
                self.say("已经是最新的了（%s）" % APP_VERSION, 5.0, "你居然会主动检查更新，博士")

        threading.Thread(target=work, daemon=True).start()

    def _about(self):
        started = float(self.cfg.get("first_run") or time.time())
        minutes = int((time.time() - started) // 60)
        days, rest = divmod(minutes, 1440)
        hours, mins = divmod(rest, 60)
        if days:
            span = "%d 天 %d 小时" % (days, hours)
        elif hours:
            span = "%d 小时 %d 分钟" % (hours, mins)
        else:
            span = "%d 分钟" % mins
        self.say(
            "给博士当了 %s 的助理，被博士戳了 %d 次。" % (span, int(self.cfg.get("clicks", 0))),
            9.0,
            "（医疗费和加班费直接从博士钱包扣除）",
        )

    def _alpha_at(self, cx, cy):
        if cx < 0 or cy < 0 or cx >= self.width or cy >= self.height:
            return 0
        if cy < self.bubble_h:
            return 0
        data = self._premul_frame(self.clip, self.index)
        if not data:
            return 0
        offset = ((cy - self.bubble_h) * self.width + cx) * 4 + 3
        return data[offset] if 0 <= offset < len(data) else 0

    # ---------- 窗口消息 ----------
    def wndproc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == WM_APP_TICK:
                self._on_tick()
                return 0

            if msg == WM_NCHITTEST:
                sx = ctypes.c_short(lparam & 0xFFFF).value
                sy = ctypes.c_short((lparam >> 16) & 0xFFFF).value
                rect = wt.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(rect))
                return HTCLIENT if self._alpha_at(sx - rect.left, sy - rect.top) > 16 else HTTRANSPARENT

            if msg == WM_LBUTTONDOWN:
                self.press_point = (
                    ctypes.c_short(lparam & 0xFFFF).value,
                    ctypes.c_short((lparam >> 16) & 0xFFFF).value,
                )
                self.press_screen = self._cursor()
                self.press_origin = (self.x, self.y)
                self.press_time = time.time()
                self.moved = False
                self._drag_said = False
                user32.SetCapture(hwnd)
                return 0

            if msg == WM_MOUSEMOVE:
                if self.press_point is not None:
                    cx, cy = self._cursor()
                    dx = cx - self.press_screen[0]
                    dy = cy - self.press_screen[1]
                    if abs(dx) + abs(dy) > 4:
                        self.moved = True
                    if not self._drag_said and (abs(dx) + abs(dy)) > 140:
                        edge = cx < 60 or cy < 60 or cx > user32.GetSystemMetrics(0) - 60 or cy > user32.GetSystemMetrics(1) - 60
                        if edge:
                            line = random.choice(self.skin.lines.get("drag_edge") or ["这边是墙，博士。"]) 
                        else:
                            line = random.choice(self.skin.lines.get("drag") or ["博士！我要掉下去了！"])
                        self.say(line, 3.5)
                        self._drag_said = True
                    self.x = self.press_origin[0] + dx
                    self.y = self.press_origin[1] + dy
                    user32.SetWindowPos(hwnd, HWND_TOPMOST, self.x, self.y, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)
                return 0

            if msg == WM_LBUTTONUP:
                if self.press_point is not None:
                    user32.ReleaseCapture()
                    if not self.moved and time.time() - self.press_time < 0.6:
                        self._on_click()
                    else:
                        self.cfg["x"], self.cfg["y"] = self.x, self.y
                        save_config(self.cfg)
                    self.press_point = None
                return 0

            if msg == WM_RBUTTONUP:
                self._show_menu()
                return 0

            if msg == WM_COMMAND:
                self._on_command(wparam & 0xFFFF)
                return 0

            if msg == WM_DEVICECHANGE and wparam == 0x8000:
                self.say(random.choice(self.skin.lines.get("usb") or ["让我看看你U盘里都是什么宝贝"]), 7.0)
                return 0

            if msg == WM_HOTKEY and wparam == 101:
                if time.time() - self._last_vol_warn > 90:
                    self._last_vol_warn = time.time()
                    self.say(random.choice(self.skin.lines.get("volume_up") or ["好吵啊博士"]), 5.0)
                return 0

            if msg == WM_MEASUREITEM:
                mi = ctypes.cast(lparam, ctypes.POINTER(MEASUREITEMSTRUCT)).contents
                mi.itemWidth = 300
                mi.itemHeight = 38
                return 1

            if msg == WM_DRAWITEM:
                di = ctypes.cast(lparam, ctypes.POINTER(DRAWITEMSTRUCT)).contents
                self._draw_menu_item(di)
                return 1

            if msg == WM_CLOSE:
                self._stop_saver()
                self.cfg["x"], self.cfg["y"] = self.x, self.y
                save_config(self.cfg)
                user32.DestroyWindow(hwnd)
                return 0

            if msg == WM_DESTROY:
                self._running = False
                user32.PostQuitMessage(0)
                return 0
        except Exception as exc:
            try:
                with open(os.path.join(BASE, "error.log"), "a", encoding="utf-8") as fh:
                    fh.write("%s %s %s\n" % (time.time(), msg, exc))
            except Exception:
                pass
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    @staticmethod
    def _colorref(c):
        return (c[2] << 16) | (c[1] << 8) | c[0]

    def _append_menu_item(self, menu, index, text, cmd, checked=False, submenu=None, disabled=False):
        buf = ctypes.create_unicode_buffer(text)
        self._menu_bufs.append(buf)
        mii = MENUITEMINFO()
        mii.cbSize = ctypes.sizeof(MENUITEMINFO)
        mii.fMask = MIIM_STRING | MIIM_ID | MIIM_FTYPE | MIIM_STATE | MIIM_DATA
        mii.fType = MFT_OWNERDRAW
        mii.fState = MFS_CHECKED if checked else 0
        if disabled:
            mii.fState |= MFS_GRAYED
        mii.wID = cmd
        mii.dwTypeData = text
        mii.dwItemData = ctypes.addressof(buf)
        if submenu is not None:
            mii.fMask |= MIIM_SUBMENU
            mii.hSubMenu = submenu
            self._menu_submenu_ids.add(cmd)
        user32.InsertMenuItemW(menu, index, True, ctypes.byref(mii))

    def _append_menu_sep(self, menu, index):
        mii = MENUITEMINFO()
        mii.cbSize = ctypes.sizeof(MENUITEMINFO)
        mii.fMask = MIIM_FTYPE
        mii.fType = MFT_SEPARATOR
        user32.InsertMenuItemW(menu, index, True, ctypes.byref(mii))

    def _set_menu_dark(self, menu):
        brush = gdi32.CreateSolidBrush(self._colorref(MENU_BG))
        self._menu_brushes.append(brush)
        info = MENUINFO()
        info.cbSize = ctypes.sizeof(MENUINFO)
        info.fMask = MIM_BACKGROUND
        info.hbrBack = brush
        user32.SetMenuInfo(menu, ctypes.byref(info))

    def _draw_menu_item(self, draw):
        hdc = draw.hDC
        rect = draw.rcItem
        state = draw.itemState
        selected = bool(state & ODS_SELECTED)
        checked = bool(state & ODS_CHECKED)
        disabled = bool(state & (ODS_GRAYED | ODS_DISABLED))
        is_sub = draw.itemID in self._menu_submenu_ids

        bg = MENU_SELECT if selected else MENU_BG
        brush = gdi32.CreateSolidBrush(self._colorref(bg))
        user32.FillRect(hdc, ctypes.byref(rect), brush)
        gdi32.DeleteObject(brush)

        if disabled:
            fg = MENU_DISABLED
        elif selected:
            fg = MENU_SELECT_TEXT
        else:
            fg = MENU_TEXT

        text = ""
        if draw.itemData:
            try:
                text = ctypes.cast(draw.itemData, ctypes.c_wchar_p).value or ""
            except Exception:
                text = ""

        font = self._menu_font
        if not font:
            font = gdi32.CreateFontW(-19, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, "Microsoft YaHei")
            self._menu_font = font
        old = gdi32.SelectObject(hdc, font)
        gdi32.SetBkMode(hdc, 1)  # TRANSPARENT
        gdi32.SetTextColor(hdc, self._colorref(fg))

        label = ("✓ " if checked else "") + text
        tr = wt.RECT(rect.left + 16, rect.top, rect.right - (30 if is_sub else 16), rect.bottom)
        user32.DrawTextW(hdc, label, -1, ctypes.byref(tr), DT_LEFT | DT_VCENTER | DT_SINGLELINE)
        if is_sub:
            ar = wt.RECT(rect.right - 28, rect.top, rect.right - 10, rect.bottom)
            user32.DrawTextW(hdc, "▸", -1, ctypes.byref(ar), 2 | DT_VCENTER | DT_SINGLELINE)
        gdi32.SelectObject(hdc, old)

    def _show_menu(self):
        self._menu_bufs = []
        self._menu_submenu_ids = set()
        self._menu_brushes = []
        subs = []
        menu = user32.CreatePopupMenu()
        self._set_menu_dark(menu)
        idx = 0

        def item(text, cmd, checked=False, submenu=None, disabled=False):
            nonlocal idx
            self._append_menu_item(menu, idx, text, cmd, checked=checked, submenu=submenu, disabled=disabled)
            idx += 1

        def sep():
            nonlocal idx
            self._append_menu_sep(menu, idx)
            idx += 1

        item("龙门币 ×%d" % self._coins(), 0, disabled=True)
        sep()

        skins = user32.CreatePopupMenu()
        subs.append(skins)
        self._set_menu_dark(skins)
        si = 0
        for skin_id, name in list_skins():
            self._append_menu_item(skins, si, name, 100 + si, checked=(skin_id == self.skin.id))
            si += 1
        self._append_menu_sep(skins, si); si += 1
        self._append_menu_item(skins, si, "可露希尔皮肤 999 源石", 200); si += 1
        item("换身衣服", 1001, submenu=skins)
        sep()

        item("别计时了" if self.focus_mode else "开始专注（%d 分钟）" % int(self.cfg.get("focus_minutes", 25)), 2)
        focus_dur = user32.CreatePopupMenu()
        subs.append(focus_dur)
        self._set_menu_dark(focus_dur)
        fi = 0
        for i, m in enumerate(FOCUS_OPTIONS, start=20):
            self._append_menu_item(focus_dur, fi, "%d 分钟" % m, i, checked=(m == int(self.cfg.get("focus_minutes", 25))))
            fi += 1
        item("专注时长", 1002, submenu=focus_dur)
        item("专注报告", 41)
        sep()

        coffee = user32.CreatePopupMenu()
        subs.append(coffee)
        self._set_menu_dark(coffee)
        ci = 0
        for i, (key, name, price) in enumerate(COFFEE_MENU, start=30):
            self._append_menu_item(coffee, ci, "%s（%d）" % (name, price), i)
            ci += 1
        item("喝咖啡", 1003, submenu=coffee)
        item("请可露希尔喝咖啡", 12)
        sep()

        item("公招算一下", 8)
        item("卡池到哪天", 9)
        item("活动到哪天", 11)
        item("刷新卡池 / 活动", 18)
        item("成就", 10)
        sep()

        item("让可露希尔说句话", 4)
        item("想让总工程师给你清灰吗？", 3)
        item("我去！我想打卫戍协议！", 7)
        sep()

        tuning = user32.CreatePopupMenu()
        subs.append(tuning)
        self._set_menu_dark(tuning)
        ti = 0
        self._append_menu_item(tuning, ti, "人物大一点", 15); ti += 1
        self._append_menu_item(tuning, ti, "人物小一点", 16); ti += 1
        self._append_menu_sep(tuning, ti); ti += 1
        self._append_menu_item(tuning, ti, "字体大一点", 13); ti += 1
        self._append_menu_item(tuning, ti, "字体小一点", 14); ti += 1
        self._append_menu_sep(tuning, ti); ti += 1
        self._append_menu_item(tuning, ti, "恢复默认大小", 17); ti += 1
        item("调整", 1004, submenu=tuning)
        item("全屏时自动让位", 40, checked=bool(self.cfg.get("fullscreen_hide")))
        item("开机自动上班", 5, checked=bool(self.cfg.get("autostart")))
        sep()

        item("检查更新", 19)
        item("关于可露希尔", 6)
        sep()
        item("下班了（退出）", 1)

        point = self._cursor()
        user32.SetForegroundWindow(self.hwnd)
        command = user32.TrackPopupMenu(menu, 0x0100, point[0], point[1], 0, self.hwnd, None)
        user32.PostMessageW(self.hwnd, WM_COMMAND, command, 0)
        for sub in subs:
            try:
                user32.DestroyMenu(sub)
            except Exception:
                pass
        user32.DestroyMenu(menu)

    def _on_command(self, command):
        if command == 1:
            self.cfg["x"], self.cfg["y"] = self.x, self.y
            save_config(self.cfg)
            user32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)
        elif command == 2:
            self._toggle_focus()
        elif command == 3:
            self._show_status()
        elif command == 7:
            self._play_arknights()
        elif command == 12:
            self._feed()
        elif command == 15:
            self._change_size(0.1)
        elif command == 16:
            self._change_size(-0.1)
        elif command == 17:
            self._reset_sizes()
        elif command == 13:
            self._change_font(0.1)
        elif command == 14:
            self._change_font(-0.1)
        elif command == 8:
            self._open_recruit()
        elif command == 9:
            self._show_banners()
        elif command == 18:
            self._refresh_data(manual=True)
        elif command == 10:
            self._show_achievements()
        elif command == 11:
            self._show_events()
        elif command == 4:
            pool = self.skin.lines.get("idle") or ["博士，找我？"]
            self.say(random.choice(pool), 5.0)
        elif command == 5:
            enabled = not self.cfg.get("autostart")
            self.cfg["autostart"] = enabled
            set_autostart(enabled)
            save_config(self.cfg)
            self.say("成交！以后开机我自己来上班~" if enabled else "行，那我就不自动上班了（记得叫我）", 4.0)
        elif command == 19:
            self._check_update(manual=True)
        elif command == 6:
            self._about()
        elif command == 200:
            self.say("你觉得这是多少个648，博士~", 8.0, "一次性付款概不退款")
        elif 20 <= command < 20 + len(FOCUS_OPTIONS):
            minutes = FOCUS_OPTIONS[command - 20]
            self.cfg["focus_minutes"] = minutes
            save_config(self.cfg)
            self.say("专注时长改成 %d 分钟了" % minutes, 4.0, "按秒计费哦")
        elif 30 <= command < 30 + len(COFFEE_MENU):
            self._buy_coffee(COFFEE_MENU[command - 30][0])
        elif command == 40:
            enabled = not self.cfg.get("fullscreen_hide")
            self.cfg["fullscreen_hide"] = enabled
            save_config(self.cfg)
            self.say("我将隐遁于黑暗" if enabled else "可露想去哪就去哪！", 4.0)
        elif command == 41:
            self._show_focus_report()
        elif 100 <= command < 200:
            skins = list_skins()
            if command - 100 < len(skins):
                self._apply_skin(skins[command - 100][0])

    @staticmethod
    def _cursor():
        point = POINT()
        user32.GetCursorPos(ctypes.byref(point))
        return point.x, point.y

    def run(self):
        pool = self.skin.lines.get("idle") or ["可露希尔，上班！"]
        self.say(random.choice(pool), 5.0)
        if os.environ.get("PET_DEMO_FOCUS") == "1":
            self._toggle_focus()
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))


def main():
    winmm.timeBeginPeriod(1)
    kernel32.CreateMutexW.restype = wt.HANDLE
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, wt.LPCWSTR]
    kernel32.CreateMutexW(None, False, "DeskPalSingleton")
    if kernel32.GetLastError() == 183:
        return
    Pet().run()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback

        detail = traceback.format_exc()
        try:
            with open(os.path.join(BASE, "crash.log"), "a", encoding="utf-8") as fh:
                fh.write(time.strftime("%Y-%m-%d %H:%M:%S\n") + detail + "\n")
        except Exception:
            pass
        try:
            user32.MessageBoxW(None, "DeskPal 启动失败：\n\n%s\n\n详情已写进 crash.log" % detail[-600:], "DeskPal", 0x10)
        except Exception:
            pass
