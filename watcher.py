# -*- coding: utf-8 -*-
"""窥屏：读前台窗口的进程名和标题，判断你在用什么，决定要不要说一句。

只在本机做字符串匹配，不截图、不上传、不记录窗口标题。
"""
import ctypes
import os
import random
import re
import subprocess
import sys
import time

import texts

# 多久算「待太久」、多久后再说一次
STAY_SECONDS = 10 * 60
STAY_REPEAT = 15 * 60
IDLE_SECONDS = 12 * 60
GLOBAL_COOLDOWN = 45
KEY_COOLDOWN = 6 * 60
SWITCH_CHANCE = 0.8
MIN_STAY_BEFORE_COMMENT = 15
BACK_CHANCE = 0.8

# 调试模式：一换软件/网页就开口，不做概率和冷却判定。
# 调完想恢复成“偶尔说一句”，把这里改成 False 就行。
IMMEDIATE_MODE = True
IMMEDIATE_DEBOUNCE = 5      # 立刻模式下，两句之间至少隔几秒，防止 alt-tab 刷屏

BROWSERS = {
    "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe",
    "vivaldi.exe", "iexplore.exe", "360se.exe", "360chrome.exe", "qqbrowser.exe",
    "safari.exe",
}

CATEGORY_BY_EXE = {
    "code.exe": "code", "devenv.exe": "code", "pycharm64.exe": "code",
    "idea64.exe": "code", "clion64.exe": "code", "webstorm64.exe": "code",
    "goland64.exe": "code", "rider64.exe": "code", "sublime_text.exe": "code",
    "notepad++.exe": "code", "windowsterminal.exe": "code", "wt.exe": "code",
    "powershell.exe": "code", "cmd.exe": "code","dev-c++":"code",

    "steam.exe": "game", "steamwebhelper.exe": "game", "leagueclient.exe": "game",
    "leagueclientux.exe": "game", "valorant.exe": "game", "cs2.exe": "game",
    "genshinimpact.exe": "game", "yuanshen.exe": "game", "starrail.exe": "game",
    "epicgameslauncher.exe": "game",

    "cloudmusic.exe": "music", "qqmusic.exe": "music", "spotify.exe": "music",
    "kugou.exe": "music", "kuwo.exe": "music", "foobar2000.exe": "music",

    "wechat.exe": "chat", "weixin.exe": "chat", "qq.exe": "chat",
    "telegram.exe": "chat", "discord.exe": "chat", "dingtalk.exe": "chat",
    "feishu.exe": "chat", "lark.exe": "chat",

    "photoshop.exe": "design", "illustrator.exe": "design", "krita.exe": "design",
    "sai2.exe": "design", "clipstudiopaint.exe": "design", "blender.exe": "design",
    "figma.exe": "design", "procreate.exe": "design",

    "winword.exe": "office", "excel.exe": "office", "powerpnt.exe": "office",
    "wps.exe": "office", "et.exe": "office", "wpp.exe": "office",
    "acrobat.exe": "office", "acrord32.exe": "office",

    "potplayermini64.exe": "video", "potplayermini.exe": "video",
    "vlc.exe": "video", "mpv.exe": "video",
    "iqiyi.exe": "video", "youku.exe": "video", "qqlive.exe": "video",

    "explorer.exe": "files",
    "deepseek harness.exe": "dsh",

    # macOS 常见应用（映射到上面已有的大类）
    "xcode": "code", "terminal": "code", "iterm2": "code",
    "pages": "office", "notes": "office", "quicktime": "video",
}

# macOS 前台应用显示名 -> Windows 风格进程名（沿用上面的分类表）
MAC_APP_ALIASES = {
    "google chrome": "chrome.exe", "chrome": "chrome.exe",
    "chromium": "chrome.exe", "microsoft edge": "msedge.exe",
    "safari": "safari.exe", "firefox": "firefox.exe",
    "arc": "chrome.exe", "brave browser": "brave.exe",
    "visual studio code": "code.exe", "code": "code.exe",
    "cursor": "code.exe", "pycharm": "pycharm64.exe",
    "pycharm ce": "pycharm64.exe", "intellij idea": "idea64.exe",
    "intellij idea ce": "idea64.exe", "xcode": "xcode",
    "terminal": "terminal", "iterm2": "iterm2",
    "steam": "steam.exe", "wechat": "wechat.exe", "微信": "wechat.exe",
    "qq": "qq.exe", "telegram": "telegram.exe", "discord": "discord.exe",
    "spotify": "spotify.exe", "music": "music", "notes": "notes",
    "word": "winword.exe", "microsoft word": "winword.exe",
    "excel": "excel.exe", "microsoft excel": "excel.exe",
    "powerpoint": "powerpnt.exe", "microsoft powerpoint": "powerpnt.exe",
    "pages": "pages", "vlc": "vlc.exe", "iina": "vlc.exe",
    "quicktime player": "quicktime", "photoshop": "photoshop.exe",
    "adobe photoshop": "photoshop.exe", "illustrator": "illustrator.exe",
    "adobe illustrator": "illustrator.exe", "blender": "blender.exe",
    "finder": "explorer.exe",
}

# Linux 进程名 / WM_CLASS -> 上面的分类表
LINUX_APP_ALIASES = {
    "code": "code.exe", "code-insiders": "code.exe", "codium": "code.exe",
    "google-chrome": "chrome.exe", "google-chrome-stable": "chrome.exe",
    "chromium": "chrome.exe", "chromium-browser": "chrome.exe",
    "firefox": "firefox.exe", "firefox-esr": "firefox.exe",
    "brave-browser": "brave.exe", "microsoft-edge": "msedge.exe",
    "spotify": "spotify.exe", "steam": "steam.exe",
    "nautilus": "explorer.exe", "dolphin": "explorer.exe",
    "nemo": "explorer.exe", "thunar": "explorer.exe",
    "gnome-terminal-server": "terminal", "gnome-terminal": "terminal",
    "konsole": "terminal", "alacritty": "terminal", "kitty": "terminal",
    "wezterm": "terminal", "xterm": "terminal",
    "wechat": "wechat.exe", "weixin": "wechat.exe",
    "telegram-desktop": "telegram.exe", "discord": "discord.exe",
    "vlc": "vlc.exe", "mpv": "vlc.exe", "totem": "vlc.exe",
    "soffice.bin": "winword.exe", "soffice": "winword.exe",
    "gimp": "photoshop.exe", "inkscape": "illustrator.exe",
    "krita": "krita.exe", "blender": "blender.exe",
}

# 浏览器标题里出现这些词，就当你在那个网站
SITE_KEY_NAMES = {
    "bilibili", "youtube", "zhihu", "weibo", "xhs", "github",
    "pixiv", "qidian", "netflix", "taobao",
}

SITE_RULES = [
    ("bilibili", "bilibili"), ("哔哩哔哩", "bilibili"),
    ("youtube", "youtube"),
    ("知乎", "zhihu"), ("zhihu", "zhihu"),
    ("微博", "weibo"), ("weibo", "weibo"),
    ("小红书", "xhs"),
    ("github", "github"),
    ("pixiv", "pixiv"),
    ("起点", "qidian"), ("qidian", "qidian"),
    ("netflix", "netflix"),
    ("淘宝", "taobao"), ("taobao", "taobao"),
]


# ---------------- 平台探测 ----------------
if sys.platform == "win32":
    from ctypes import wintypes

    _user32 = ctypes.windll.user32
    _kernel32 = ctypes.windll.kernel32

    class _LastInputInfo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

    def _idle_seconds():
        info = _LastInputInfo()
        info.cbSize = ctypes.sizeof(info)
        if not _user32.GetLastInputInfo(ctypes.byref(info)):
            return 0.0
        now = _kernel32.GetTickCount()
        return max(0.0, (now - info.dwTime) / 1000.0)

    def _exe_name(pid):
        handle = _kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ""
        try:
            size = wintypes.DWORD(1024)
            buf = ctypes.create_unicode_buffer(1024)
            if _kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                return os.path.basename(buf.value).lower()
        finally:
            _kernel32.CloseHandle(handle)
        return ""

    def _foreground_windows():
        hwnd = _user32.GetForegroundWindow()
        if not hwnd:
            return "", "", _idle_seconds(), 0
        length = _user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 2)
        _user32.GetWindowTextW(hwnd, buf, length + 2)
        pid = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return _exe_name(pid.value), buf.value, _idle_seconds(), int(pid.value)

else:
    _user32 = None
    _kernel32 = None

    def _idle_seconds():
        return 0.0

    def _exe_name(pid):
        return ""

    def _foreground_windows():
        return "", "", 0.0, 0


def _mac_run_text(cmd, timeout=1.5):
    try:
        out = subprocess.check_output(
            cmd, stderr=subprocess.DEVNULL, timeout=timeout)
        return out.decode("utf-8", "ignore").strip()
    except Exception:
        return ""


def _mac_exe_for(app_name):
    low = (app_name or "").strip().lower()
    if not low:
        return ""
    if low in MAC_APP_ALIASES:
        return MAC_APP_ALIASES[low]
    # 去掉常见后缀后再匹配一次
    for suffix in (" mac", " macos", " for mac"):
        if low.endswith(suffix):
            low = low[:-len(suffix)].strip()
            break
    return MAC_APP_ALIASES.get(low, low)


def _mac_front_app():
    script = (
        'tell application "System Events"\n'
        '  set p to first application process whose frontmost is true\n'
        '  set n to name of p\n'
        '  try\n'
        '    set t to name of front window of p\n'
        '  on error\n'
        '    set t to ""\n'
        '  end try\n'
        '  return n & linefeed & t\n'
        'end tell'
    )
    raw = _mac_run_text(["osascript", "-e", script], timeout=1.5)
    if raw:
        parts = raw.splitlines()
        name = parts[0].strip() if parts else ""
        title = parts[1].strip() if len(parts) > 1 else ""
        if name:
            return name, title
    # 如果 System Events 没授权，至少用 lsappinfo 尝试拿前台应用名
    front = _mac_run_text(["lsappinfo", "front"], timeout=1.0)
    if front:
        info = _mac_run_text(["lsappinfo", "info", "-only", "name", front], timeout=1.0)
        m = re.search(r'"name"="([^"]+)"', info)
        if m:
            return m.group(1), ""
    return "", ""


def _mac_idle_seconds():
    raw = _mac_run_text(["ioreg", "-c", "IOHIDSystem", "-d", "4"], timeout=1.0)
    m = re.search(r'"HIDIdleTime"\s*=\s*(\d+)', raw)
    if not m:
        return 0.0
    try:
        return int(m.group(1)) / 1e9
    except (TypeError, ValueError):
        return 0.0


def _foreground_macos():
    name, title = _mac_front_app()
    if not name:
        return "", "", _mac_idle_seconds(), 0
    return _mac_exe_for(name), title, _mac_idle_seconds(), 0


def _linux_exe_for(name):
    low = (name or "").strip().lower()
    if not low:
        return ""
    if low in LINUX_APP_ALIASES:
        return LINUX_APP_ALIASES[low]
    for suffix in (".desktop",):
        if low.endswith(suffix):
            low = low[:-len(suffix)]
    return LINUX_APP_ALIASES.get(low, low)


def _linux_idle_seconds():
    raw = _mac_run_text(["xprintidle"], timeout=0.8)
    if not raw:
        return 0.0
    try:
        return max(0.0, int(raw.strip()) / 1000.0)
    except (TypeError, ValueError):
        return 0.0


def _linux_foreground():
    """X11：用 xprop 读取活动窗口标题 / PID，再查 /proc 里的进程名。"""
    idle = _linux_idle_seconds()
    if not os.environ.get("DISPLAY"):
        return "", "", idle, 0
    root = _mac_run_text(["xprop", "-root", "_NET_ACTIVE_WINDOW"], timeout=1.2)
    m = re.search(r"window id #\s*(0x[0-9a-fA-F]+)", root or "")
    if not m:
        return "", "", idle, 0
    wid = m.group(1)
    props = _mac_run_text([
        "xprop", "-id", wid,
        "_NET_WM_NAME", "WM_NAME", "_NET_WM_PID", "WM_CLASS",
    ], timeout=1.2)
    title = ""
    tm = re.search(r'_NET_WM_NAME\([^)]*\)\s*=\s*"(.*)"', props or "")
    if not tm:
        tm = re.search(r'WM_NAME\([^)]*\)\s*=\s*"(.*)"', props or "")
    if tm:
        title = tm.group(1).replace('\\"', '"').replace("\\\\", "\\")

    pid = 0
    pm = re.search(r'_NET_WM_PID\([^)]*\)\s*=\s*(\d+)', props or "")
    if pm:
        pid = int(pm.group(1))

    exe = ""
    if pid:
        try:
            comm = open("/proc/%d/comm" % pid, encoding="utf-8", errors="ignore").read().strip()
            exe = _linux_exe_for(comm)
        except OSError:
            pass
    if not exe:
        cm = re.search(r'WM_CLASS\([^)]*\)\s*=\s*"([^"]*)",\s*"([^"]*)"', props or "")
        if cm:
            exe = _linux_exe_for(cm.group(2) or cm.group(1))
    return exe, title, idle, pid


def foreground():
    """返回 (exe 名, 窗口标题, 空闲秒数, 进程号)。"""
    if sys.platform == "win32":
        return _foreground_windows()
    if sys.platform == "darwin":
        return _foreground_macos()
    if sys.platform.startswith("linux"):
        return _linux_foreground()
    return "", "", 0.0, 0


# ---------------- 分类 ----------------
def classify(exe, title):
    """把前台窗口归到一个键上，认不出就返回 other。"""
    if not exe:
        return None
    title_low = (title or "").lower()
    if exe in BROWSERS:
        for needle, key in SITE_RULES:
            if needle in title_low:
                return key
        return "browser"
    return CATEGORY_BY_EXE.get(exe, "other")


# ---------------- 说话逻辑 ----------------
class Watcher:
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.key = None
        self.base = None
        self.since = 0.0
        self.last_spoke = -10 ** 9
        self.last_key_spoke = {}
        self.stay_spoken = -10 ** 9
        self.was_idle = False

    def _lines(self, table, key):
        lines = table.get(key) or []
        if lines:
            return lines
        extra = getattr(texts, "WATCH_EXTRA", {}).get(key) or {}
        return extra.get("long", []) if table is texts.WATCH_LONG else extra.get("now", [])

    def _can_speak(self, now, key):
        if now - self.last_spoke < GLOBAL_COOLDOWN:
            return False
        if now - self.last_key_spoke.get(key, -10 ** 9) < KEY_COOLDOWN:
            return False
        return True

    def _speak(self, now, key, line):
        self.last_spoke = now
        self.last_key_spoke[key] = now
        return line

    def tick(self, snapshot=None, now=None):
        """返回要说的一句话（没有就返回 None）。snapshot 可注入方便测试。"""
        now = time.monotonic() if now is None else now
        exe, title, idle = snapshot if snapshot else foreground()[:3]

        # 长时间没动
        if idle >= IDLE_SECONDS:
            if not self.was_idle:
                self.was_idle = True
                if texts.WATCH_IDLE and self._can_speak(now, "idle"):
                    return self._speak(now, "idle", self.rng.choice(texts.WATCH_IDLE))
            return None

        if self.was_idle:
            self.was_idle = False
            if self.rng.random() < BACK_CHANCE and self._can_speak(now, "back"):
                return self._speak(now, "back", self.rng.choice(texts.WATCH_BACK))
            return None

        key = classify(exe, title)
        if key is None:
            return None
        base = "browser" if key in SITE_KEY_NAMES else key

        # 切换到另一个大类
        if base != self.base:
            first = self.base is None
            prev_duration = now - self.since
            self.base = base
            self.key = key
            self.since = now
            self.stay_spoken = -10 ** 9

            if IMMEDIATE_MODE:
                if now - self.last_spoke < IMMEDIATE_DEBOUNCE:
                    return None
                lines = self._lines(texts.WATCH_LINES, key)
                if not lines:
                    return None
                return self._speak(now, key, self.rng.choice(lines))

            if first or prev_duration < MIN_STAY_BEFORE_COMMENT:
                return None
            if self.rng.random() > SWITCH_CHANCE:
                return None
            if not self._can_speak(now, key):
                return None
            lines = self._lines(texts.WATCH_LINES, key)
            if not lines:
                return None
            return self._speak(now, key, self.rng.choice(lines))

        # 浏览器里换站点：只更新台词用的 key，不重置计时
        if key != self.key:
            self.key = key
            if IMMEDIATE_MODE:
                if now - self.last_spoke < IMMEDIATE_DEBOUNCE:
                    return None
                lines = self._lines(texts.WATCH_LINES, key)
                if lines:
                    return self._speak(now, key, self.rng.choice(lines))
            elif self.rng.random() <= 0.9 and self._can_speak(now, key):
                lines = self._lines(texts.WATCH_LINES, key)
                if lines:
                    return self._speak(now, key, self.rng.choice(lines))

        duration = now - self.since
        if duration >= STAY_SECONDS and now - self.stay_spoken >= STAY_REPEAT:
            self.stay_spoken = now
            if not self._can_speak(now, key):
                return None
            lines = self._lines(texts.WATCH_LONG, key) or self._lines(texts.WATCH_LINES, key)
            if not lines:
                return None
            return self._speak(now, key, self.rng.choice(lines))
        return None
