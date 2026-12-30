# -*- coding: utf-8 -*-
"""桌宠独立进程：桌宠窗口、侧边按钮、右键菜单、账户/超市/游戏入口等。

由总控（main.py）或桌宠托盘启动；支持 --user <id> 指定账号数据目录，
通过本地 QLocalServer 接收总控发来的 show / quit / reload 指令。
"""
import datetime
import os
import random
import subprocess
import sys
import time

from PyQt5.QtCore import QPoint, Qt, QTimer, QUrl
from PyQt5.QtNetwork import QTcpServer, QTcpSocket, QHostAddress
from PyQt5.QtGui import QIcon, QPixmap, QFont, QFontMetrics, QDesktopServices
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QSystemTrayIcon, QMenu, QDesktopWidget, QActionGroup
)

import account
import dialogs
import fortune
import studio
import shredder
import store
import watcher
import texts
import theme
from account_window import AccountWindow
from game.window import GameWindow
from match3_window import Match3Window
from memo_window import MemoWindow
from settings_window import SettingsWindow
from shop_window import ShopWindow
from studio_window import StudioWindow
from music_window import MusicWindow
from notifier import Notifier
from remind_window import RemindWindow
from store import resource_path
from timer_window import TimerWindow
from trail import GlitchTrailOverlay
from weather_window import WeatherWindow
from ui import SpeechBubble, enable_mac_tool_window
from pet_chat import PetChatInput

# 原样保留的占卜窗口标题
FORTUNE_BOX_TITLE = "每日占卜"

TOOLBAR = ["timer", "game", "match3", "memo", "remind", "weather", "music", "studio", "app", "fortune"]

PET_SIZE = 400          # 桌宠图片尺寸
GRAVITY = 2600.0        # 重力加速度（像素/秒²）
RESTITUTION = 0.45      # 落地反弹保留的速度
MAX_THROW = 1600.0      # 甩出去的速度上限
TICK_MS = 33            # 物理刷新间隔（约 30fps，降一点省资源）

PET_PORT = int(os.environ.get("DESKPET_PUBLIC_PET_PORT", "47821") or 47821)


def send_pet_ipc(message, timeout=0.4):
    """给正在运行的桌宠发一条指令；没有桌宠在跑就返回 False。"""
    import socket
    try:
        sock = socket.create_connection(("127.0.0.1", PET_PORT), timeout=timeout)
    except OSError:
        return False
    try:
        sock.sendall(str(message).encode("utf-8"))
    except OSError:
        return False
    finally:
        try:
            sock.close()
        except OSError:
            pass
    return True


class DeskPet(QWidget):
    def __init__(self):
        super().__init__()
        self.timer_window = None
        self.game_window = None
        self.match3_window = None
        self.memo_window = None
        self.remind_window = None
        self.music_window = None
        self.studio_window = None
        self.settings_window = None
        self.weather_window = None
        self.account_window = None
        self.shop_window = None

        settings = store.load("settings.json", {})
        if not isinstance(settings, dict):
            settings = {}
        self.locked = bool(settings.get("locked", False))
        self.watch_on = bool(settings.get("watch", True))
        self.shred_on = bool(settings.get("shred", False))
        shred_method = settings.get("shred_method", "recycle")
        self.shred_method = shred_method if shred_method in ("recycle", "delete") else "recycle"
        self.trail_on = bool(settings.get("trail", True))
        self.watcher = watcher.Watcher()
        self.vx = 0.0
        self.vy = 0.0
        self.grounded = False

        self.init_ui()
        self._build_tray()
        self.notifier = Notifier(self.tray, self.say_text)
        self.bubble = SpeechBubble(self)
        self.chat_input = PetChatInput(self, self.pet_label, self.say_text)
        self.trail = GlitchTrailOverlay(keep_above=self)
        self._update_lock_button()
        self._update_watch_button()
        self._update_shred_actions()
        self._update_account_action()
        self._last_account_tick = time.time()
        self.account_timer = QTimer(self)
        self.account_timer.setInterval(20000)
        self.account_timer.timeout.connect(self._account_tick)
        self.account_timer.start()

        self._studio_was_working = False
        self.studio_timer = QTimer(self)
        self.studio_timer.setInterval(1000)
        self.studio_timer.timeout.connect(self._studio_tick)
        self.studio_timer.start()
        QTimer.singleShot(0, self._studio_tick)

        # 本地 IPC：总控用它来开关/重载桌宠
        self._ipc = QTcpServer(self)
        self._ipc.newConnection.connect(self._on_ipc_connection)
        self._ipc.listen(QHostAddress.LocalHost, PET_PORT)

    def init_ui(self):
        # 窗口属性：无边框、置顶、透明背景
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        enable_mac_tool_window(self)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAcceptDrops(True)

        # 加载图片（打包后也能找到）
        self.pix_normal = QPixmap(resource_path("normal.jpg")).scaled(
            PET_SIZE, PET_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.pix_drag = QPixmap(resource_path("drag.jpg")).scaled(
            PET_SIZE, PET_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        # --- 桌宠本体：静态贴图 ---
        self.pet_label = QLabel(self)
        self.pet_label.setPixmap(self.pix_normal)
        self.pet_label.setAlignment(Qt.AlignCenter)
        self.pet_label.setFixedSize(PET_SIZE, PET_SIZE)
        # 鼠标事件直接交给父窗口，双击/右键菜单和拖拽都更好使
        self.pet_label.setAttribute(Qt.WA_TransparentForMouseEvents)

        # --- 侧边工具栏：长方形文字按钮 ---
        self.tool_buttons = {}
        tool_layout = QVBoxLayout()
        tool_layout.setSpacing(8)
        tool_layout.setContentsMargins(0, 6, 0, 0)

        label_map = {
            "timer": theme.plain(texts.TIMER_TITLE),
            "game": theme.plain(texts.GAME_TITLE),
            "match3": theme.plain(texts.MATCH3_TITLE),
            "memo": theme.plain(texts.MEMO_TITLE),
            "remind": theme.plain(texts.REMIND_TITLE),
            "weather": theme.plain(texts.WEATHER_TITLE),
            "music": theme.plain(texts.MUSIC_TITLE),
            "studio": theme.plain(texts.STUDIO_BUTTON),
            "app": texts.TOOLBAR_BOOK,
            "fortune": texts.TOOLBAR_FORTUNE,
        }
        tool_font = QFont()
        tool_font.setPixelSize(14)
        tool_fm = QFontMetrics(tool_font)
        max_btn_w = 0
        for key in TOOLBAR:
            label = label_map[key] or key
            btn = QPushButton(label)
            btn.setObjectName("toolBtn")
            btn_w = max(72, tool_fm.boundingRect(label).width() + 22)
            btn.setFixedSize(btn_w, 34)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setToolTip(label)
            btn.clicked.connect(lambda _=False, k=key: self._on_tool(k))
            self.tool_buttons[key] = btn
            tool_layout.addWidget(btn)
            max_btn_w = max(max_btn_w, btn_w)

        tool_layout.addStretch(1)

        # 窗口宽度要容得下文字按钮
        self.setFixedSize(max(500, 12 + PET_SIZE + 6 + max_btn_w + 12), 500)

        # --- 右键 / 双击菜单：碎纸机、窥屏与锁定 ---
        self.pet_menu = QMenu(self)

        self.act_account = self.pet_menu.addAction(
            texts.ACCOUNT_MENU.format(balance=account.money(account.load_account().get("balance", 0.0))))
        self.act_account.triggered.connect(lambda *_: self.open_account())
        self.pet_menu.addAction(theme.plain(texts.SHOP_MENU), self.open_shop)
        self.pet_menu.addSeparator()

        self.act_shred = self.pet_menu.addAction(theme.plain(texts.MENU_SHRED))
        self.act_shred.setCheckable(True)
        self.act_shred.setChecked(self.shred_on)
        self.act_shred.triggered.connect(lambda *_: self._toggle_shred())

        self.shred_menu = self.pet_menu.addMenu(theme.plain(texts.MENU_SHRED_METHOD))
        self.shred_group = QActionGroup(self)
        self.shred_group.setExclusive(True)
        self.act_recycle = self.shred_menu.addAction(theme.plain(texts.MENU_SHRED_RECYCLE))
        self.act_recycle.setCheckable(True)
        self.act_recycle.triggered.connect(lambda *_: self._set_shred_method("recycle"))
        self.act_delete = self.shred_menu.addAction(theme.plain(texts.MENU_SHRED_DELETE))
        self.act_delete.setCheckable(True)
        self.act_delete.triggered.connect(lambda *_: self._set_shred_method("delete"))
        self.shred_group.addAction(self.act_recycle)
        self.shred_group.addAction(self.act_delete)
        self.act_recycle.setChecked(self.shred_method != "delete")
        self.act_delete.setChecked(self.shred_method == "delete")

        self.pet_menu.addSeparator()
        self.act_watch = self.pet_menu.addAction(theme.plain(texts.MENU_WATCH))
        self.act_watch.setCheckable(True)
        self.act_watch.setChecked(self.watch_on)
        self.act_watch.triggered.connect(lambda *_: self._toggle_watch())
        self.act_trail = self.pet_menu.addAction(theme.plain(texts.TRAIL_MENU))
        self.act_trail.setCheckable(True)
        self.act_trail.setChecked(self.trail_on)
        self.act_trail.triggered.connect(lambda *_: self._toggle_trail())
        self.act_lock = self.pet_menu.addAction(theme.plain(texts.MENU_LOCK))
        self.act_lock.setCheckable(True)
        self.act_lock.setChecked(self.locked)
        self.act_lock.triggered.connect(lambda *_: self._toggle_lock())
        self.pet_menu.addSeparator()
        self.pet_menu.addAction(theme.plain(texts.MENU_CLOSE_PET), self._close_pet)
        self.pet_menu.addAction(theme.plain(texts.SETTINGS_OPEN), self.open_settings)

        # 主布局
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(6)
        main_layout.addWidget(self.pet_label, 0, Qt.AlignCenter)
        main_layout.addLayout(tool_layout)

        # 拖拽相关变量
        self.drag_start_pos = None
        self.drag_offset = None
        self.is_dragging = False
        self._drag_started = False
        self._last_pos = None
        self._last_time = 0.0
        self._move_vx = 0.0
        self._move_vy = 0.0

        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.setInterval(240)
        self._click_timer.timeout.connect(self.speak)

        # 物理循环
        self.phys_timer = QTimer(self)
        self.phys_timer.setInterval(TICK_MS)
        self.phys_timer.timeout.connect(self._physics_step)

        # 待机时偶尔“信号不稳”抖出一点噪点
        self.idle_timer = QTimer(self)
        self.idle_timer.setInterval(6500)
        self.idle_timer.timeout.connect(self._idle_tick)
        self.idle_timer.start()

        # 窥屏采样
        self.watch_timer = QTimer(self)
        self.watch_timer.setInterval(2500)
        self.watch_timer.timeout.connect(self._watch_tick)
        self.watch_timer.start()

        self.center_bottom()

    def _on_tool(self, key):
        if key == "timer":
            self.open_timer()
        elif key == "game":
            self.open_game()
        elif key == "match3":
            self.open_match3()
        elif key == "memo":
            self.open_memo()
        elif key == "remind":
            self.open_remind()
        elif key == "weather":
            self.open_weather()
        elif key == "music":
            self.open_music()
        elif key == "studio":
            self.open_studio()
        elif key == "app":
            self.open_app()
        elif key == "fortune":
            self.daily_fortune()

    # ======================== 锁 ========================
    def _toggle_lock(self):
        self.locked = not self.locked
        if self.locked:
            self.phys_timer.stop()
            self.vx = self.vy = 0.0
        else:
            self._start_physics()
        self._save_settings()
        self._update_lock_button()
        self.say_text(texts.LOCK_ON if self.locked else texts.LOCK_OFF, 2500)

    def _toggle_trail(self):
        self.trail_on = not self.trail_on
        if not self.trail_on and getattr(self, "trail", None) is not None:
            self.trail.clear()
        self._save_settings()
        if hasattr(self, "act_trail"):
            self.act_trail.setChecked(self.trail_on)

    def _update_lock_button(self):
        if hasattr(self, "act_lock"):
            self.act_lock.setChecked(self.locked)

    def _save_settings(self):
        data = store.load("settings.json", {})
        if not isinstance(data, dict):
            data = {}
        data["locked"] = self.locked
        data["watch"] = self.watch_on
        data["shred"] = self.shred_on
        data["shred_method"] = self.shred_method
        data["trail"] = self.trail_on
        try:
            store.save("settings.json", data)
        except OSError:
            pass

    # ======================== 齐斯的账户 ========================
    def _update_account_action(self):
        if not hasattr(self, "act_account"):
            return
        try:
            state = account.load_account()
            self.act_account.setText(theme.plain(
                texts.ACCOUNT_MENU.format(balance=account.money(state.get("balance", 0.0)))))
        except Exception:
            pass

    def _playing_game(self):
        for win in (self.game_window, self.match3_window):
            if win is not None and win.isVisible():
                return True
        return False

    def _account_tick(self):
        now = time.time()
        try:
            state = account.load_account(now)
        except Exception:
            return
        dt = now - getattr(self, "_last_account_tick", now)
        self._last_account_tick = now
        if dt < 0 or dt > 60.0:
            dt = 0.0
        working = False
        try:
            working = studio.is_working(now)
        except Exception:
            pass
        if dt > 0 and not self._playing_game() and not working:
            account.accrue_work(state, dt, now)
            account.save_state(state)
        self._meal_tick(state, now)

    def _meal_tick(self, state, now):
        if not self.isVisible():
            return
        try:
            _exe, _title, idle, _pid = watcher.foreground()
            if idle is None or float(idle) > account.ACTIVE_IDLE_LIMIT:
                return
        except Exception:
            return
        try:
            code, changed = account.process_meals(
                state, datetime.datetime.fromtimestamp(now))
        except Exception:
            return
        if changed:
            account.save_state(state)
        if not code:
            return
        key = {
            "breakfast": "MEAL_BREAKFAST",
            "lunch": "MEAL_LUNCH",
            "dinner": "MEAL_DINNER",
            "day": "MEAL_DAY",
            "3days": "MEAL_3DAYS",
        }.get(code)
        if key:
            self.say_text(getattr(texts, key), 5000)

    # ======================== 工作室 ========================
    def _on_studio_started(self):
        if self.watch_on:
            self.watch_on = False
            self.watcher = watcher.Watcher()
            self._update_watch_button()
            self._save_settings()
        self._studio_was_working = True
        if hasattr(self, "act_watch"):
            self.act_watch.setEnabled(False)
            self.act_watch.setToolTip(texts.STUDIO_WATCH_LOCKED)
            self.act_watch.setChecked(False)

    def _on_order_finished(self, order):
        self.say_text(texts.STUDIO_SETTLED_LINE.format(
            title=order.get("title", ""), wage=account.money(order.get("wage", 0.0))), 5000)
        self._update_account_action()
        if self.studio_window is not None:
            self.studio_window.on_order_finished(order)

    def _studio_tick(self):
        now = time.time()
        finished = None
        try:
            finished = studio.settle_due(now)
        except Exception:
            finished = None
        working = False
        try:
            working = studio.is_working(now)
        except Exception:
            pass
        if working and self.watch_on:
            self.watch_on = False
            self.watcher = watcher.Watcher()
            self._update_watch_button()
            self._save_settings()
        if hasattr(self, "act_watch"):
            self.act_watch.setEnabled(not working)
            self.act_watch.setToolTip(texts.STUDIO_WATCH_LOCKED if working else "")
            if working:
                self.act_watch.setChecked(False)
        transitioned = working != getattr(self, "_studio_was_working", False)
        self._studio_was_working = working
        if finished is not None:
            self._on_order_finished(finished)
        elif transitioned and self.studio_window is not None:
            self.studio_window.refresh()

    # ======================== 碎纸机 ========================
    def _toggle_shred(self):
        self.shred_on = not self.shred_on
        self._save_settings()
        self._update_shred_actions()
        self.say_text(texts.SHRED_ON_LINE if self.shred_on else texts.SHRED_OFF_LINE, 2600)

    def _set_shred_method(self, method):
        if method not in ("recycle", "delete"):
            method = "recycle"
        changed = self.shred_method != method
        self.shred_method = method
        self._save_settings()
        self._update_shred_actions()
        if changed:
            line = (texts.SHRED_METHOD_DELETE_LINE if method == "delete"
                    else texts.SHRED_METHOD_RECYCLE_LINE)
            self.say_text(line, 2600)

    def _update_shred_actions(self):
        if hasattr(self, "act_shred"):
            self.act_shred.setChecked(self.shred_on)
            self.act_recycle.setChecked(self.shred_method != "delete")
            self.act_delete.setChecked(self.shred_method == "delete")

    @staticmethod
    def _collect_drop_paths(mime):
        files = []
        folders = []
        for url in mime.urls():
            if not url.isLocalFile():
                continue
            path = url.toLocalFile()
            if os.path.isdir(path):
                folders.append(path)
            elif os.path.exists(path):
                files.append(path)
        return files, folders

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        if not event.mimeData().hasUrls():
            event.ignore()
            return
        event.acceptProposedAction()
        if not self.shred_on:
            self.say_text(texts.SHRED_OFF_HINT, 3000)
            return
        files, folders = self._collect_drop_paths(event.mimeData())
        if folders:
            self.say_text(texts.SHRED_NO_FOLDER, 3000)
            return
        if not files:
            self.say_text(texts.SHRED_NO_FILES, 2500)
            return
        self._confirm_shred(files)

    def _confirm_shred(self, files):
        names = [os.path.basename(p) or p for p in files]
        shown = names[:8]
        name_text = "\n".join(shown)
        if len(names) > 8:
            name_text += "\n" + texts.SHRED_MORE.format(n=len(names) - 8)
        if self.shred_method == "delete":
            message = texts.SHRED_CONFIRM_DELETE.format(names=name_text)
        else:
            message = texts.SHRED_CONFIRM_RECYCLE.format(names=name_text)

        if not dialogs.ask_yes_no(
                self, theme.plain(texts.SHRED_TITLE), message,
                yes_text=texts.SHRED_CONFIRM_OK,
                no_text=texts.SHRED_CONFIRM_CANCEL):
            self.say_text(texts.SHRED_CANCEL_LINE, 2200)
            return

        removed, failed = shredder.shred_files(files, self.shred_method)
        if removed:
            if self.shred_method == "delete":
                line = texts.SHRED_DONE_DELETE.format(n=len(removed))
            else:
                line = texts.SHRED_DONE_RECYCLE.format(n=len(removed))
            self.say_text(line, 3500)
        if failed:
            fail_lines = []
            for path, err in failed[:8]:
                fail_lines.append("%s（%s）" % (os.path.basename(path) or path, err))
            if len(failed) > 8:
                fail_lines.append(texts.SHRED_MORE.format(n=len(failed) - 8))
            dialogs.show_warning(self, texts.SHRED_FAIL_TITLE,
                                 texts.SHRED_FAIL_TEXT.format(names="\n".join(fail_lines)))

    # ======================== 窥屏 ========================
    def _toggle_watch(self):
        if not self.watch_on:
            try:
                if studio.is_working():
                    self.say_text(texts.STUDIO_WATCH_LOCKED_LINE, 2800)
                    self._update_watch_button()
                    return
            except Exception:
                pass
        self.watch_on = not self.watch_on
        if not self.watch_on:
            self.watcher = watcher.Watcher()
        self._save_settings()
        self._update_watch_button()
        self.say_text(texts.WATCH_ON_LINE if self.watch_on else texts.WATCH_OFF_LINE, 2500)

    def _update_watch_button(self):
        if hasattr(self, "act_watch"):
            self.act_watch.setChecked(self.watch_on)

    def _watch_tick(self):
        if not self.watch_on or not self.isVisible():
            return
        exe, title, idle, pid = watcher.foreground()
        if pid == os.getpid():
            return
        line = self.watcher.tick(snapshot=(exe, title, idle))
        if line:
            self.say_text(line, 3500)

    # ======================== 物理 ========================
    def _screen_geo(self):
        desk = QDesktopWidget()
        idx = desk.screenNumber(self)
        return desk.availableGeometry(idx)

    def _start_physics(self):
        if self.locked or not self.isVisible():
            return
        self.grounded = False
        self.phys_timer.start()

    def _physics_step(self):
        if self.locked:
            self.phys_timer.stop()
            return
        dt = TICK_MS / 1000.0
        geo = self._screen_geo()
        w, h = self.width(), self.height()
        x = float(self.x())
        y = float(self.y())

        if not self.grounded:
            self.vy += GRAVITY * dt
        x += self.vx * dt
        y += self.vy * dt

        impact_kind = None
        impact_strength = 0.0

        if x < geo.left():
            speed = abs(self.vx)
            if speed > 160:
                impact_kind = "left"
                impact_strength = max(0.35, min(1.0, speed / MAX_THROW))
            x = float(geo.left())
            self.vx = -self.vx * RESTITUTION
        elif x + w > geo.right():
            speed = abs(self.vx)
            if speed > 160:
                impact_kind = "right"
                impact_strength = max(0.35, min(1.0, speed / MAX_THROW))
            x = float(geo.right() - w)
            self.vx = -self.vx * RESTITUTION

        if y + h >= geo.bottom():
            speed = abs(self.vy)
            if speed > 180:
                impact_kind = "ground"
                impact_strength = max(0.35, min(1.0, speed / MAX_THROW))
            y = float(geo.bottom() - h)
            if abs(self.vy) > 140:
                self.vy = -self.vy * RESTITUTION
            else:
                self.vy = 0.0
                self.grounded = True
        else:
            self.grounded = False

        self.vx *= 0.995
        self.move(int(round(x)), int(round(y)))
        if impact_kind is not None:
            self._spawn_impact(impact_kind, impact_strength)
        if self.bubble.isVisible():
            self.bubble.follow(self._anchor())

        if self.grounded and abs(self.vx) < 25:
            self.vx = 0.0
            self.phys_timer.stop()

    def _spawn_impact(self, kind, strength):
        trail = getattr(self, "trail", None)
        if trail is None or not self.trail_on:
            return
        try:
            if kind == "ground":
                point = self.pet_label.mapToGlobal(
                    QPoint(self.pet_label.width() // 2, self.pet_label.height() - 4))
            elif kind == "left":
                point = self.pet_label.mapToGlobal(
                    QPoint(0, self.pet_label.height() // 2))
            elif kind == "right":
                point = self.pet_label.mapToGlobal(
                    QPoint(self.pet_label.width(), self.pet_label.height() // 2))
            else:
                return
            trail.add_impact(point, kind, strength)
        except RuntimeError:
            pass

    def _idle_tick(self):
        if not self.trail_on:
            return
        trail = getattr(self, "trail", None)
        if trail is None or not self.isVisible():
            return
        if getattr(self, "is_dragging", False) or self.phys_timer.isActive():
            return
        if random.random() > 0.35:
            return
        try:
            center = self.pet_label.mapToGlobal(self.pet_label.rect().center())
            trail.add_idle(center, self.pix_normal)
        except RuntimeError:
            pass

    # ======================== 托盘 ========================
    def _build_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(QIcon(self.pix_normal), self)
        self.tray.setToolTip(texts.TRAY_TIP)

        menu = QMenu()
        self.tray_menu = menu  # 留住引用，不然被垃圾回收后右键菜单会消失
        menu.addAction(theme.plain(texts.TRAY_SHOW), self.show_pet)
        menu.addAction(theme.plain(texts.TRAY_OPEN_CONTROL), self.open_control_center)
        menu.addSeparator()
        menu.addAction(theme.plain(texts.TIMER_TITLE), self.open_timer)
        menu.addAction(theme.plain(texts.GAME_TITLE), self.open_game)
        menu.addAction(theme.plain(texts.MATCH3_TITLE), self.open_match3)
        menu.addAction(theme.plain(texts.MEMO_TITLE), self.open_memo)
        menu.addAction(theme.plain(texts.REMIND_TITLE), self.open_remind)
        menu.addAction(theme.plain(texts.WEATHER_TITLE), self.open_weather)
        menu.addAction(theme.plain(texts.MUSIC_TITLE), self.open_music)
        menu.addSeparator()
        menu.addAction(theme.plain(texts.SETTINGS_OPEN), self.open_settings)
        menu.addAction(theme.plain(texts.MENU_CLOSE_PET), self._close_pet)
        menu.addAction(theme.plain(texts.TRAY_QUIT), QApplication.quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.show_pet()

    def show_pet(self):
        self.show()
        self.raise_()
        self.activateWindow()
        chat = getattr(self, "chat_input", None)
        if chat is not None:
            chat.follow_pet()
            chat.show()
        QTimer.singleShot(0, self._sync_bubble_layer)
        if not self.locked:
            self._start_physics()

    def _sync_bubble_layer(self):
        """桌宠被唤起/拖动时，让发言框和输入框重新贴回桌宠所在的图层。"""
        bubble = getattr(self, "bubble", None)
        if bubble is not None and bubble.isVisible():
            try:
                bubble.raise_with_pet()
            except Exception:
                pass
        chat = getattr(self, "chat_input", None)
        if chat is not None:
            try:
                chat.follow_pet()
                if chat.isVisible():
                    chat.place_with_pet()
            except Exception:
                pass

    # ======================== 窗口单例 ========================
    def _show_window(self, window):
        if not getattr(window, "_centered", False):
            self._center(window)
            window._centered = True
        window.show()
        window.raise_()
        window.activateWindow()

    def _center(self, window):
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        frame = window.frameGeometry()
        frame.moveCenter(geo.center())
        window.move(frame.topLeft())

    def open_timer(self):
        if self.timer_window is None:
            self.timer_window = TimerWindow(self.notifier)
        self._show_window(self.timer_window)

    def open_game(self):
        if self.game_window is None:
            self.game_window = GameWindow(self.notifier)
        self._show_window(self.game_window)

    def open_match3(self):
        if self.match3_window is None:
            self.match3_window = Match3Window(self.say_text)
        self._show_window(self.match3_window)

    def open_memo(self):
        if self.memo_window is None:
            self.memo_window = MemoWindow()
        self._show_window(self.memo_window)

    def open_remind(self):
        if self.remind_window is None:
            self.remind_window = RemindWindow(self.notifier)
        self._show_window(self.remind_window)

    def open_music(self):
        if self.music_window is None:
            self.music_window = MusicWindow(self.notifier)
        self._show_window(self.music_window)

    # ======================== 位置 ========================
    def open_studio(self):
        if self.studio_window is None:
            self.studio_window = StudioWindow(
                self.say_text, on_started=self._on_studio_started)
        self._show_window(self.studio_window)

    def open_weather(self):
        if self.weather_window is None:
            self.weather_window = WeatherWindow()
        self._show_window(self.weather_window)

    def open_settings(self):
        if self.settings_window is None:
            self.settings_window = SettingsWindow()
        self._show_window(self.settings_window)

    def open_account(self):
        if self.account_window is None:
            self.account_window = AccountWindow()
        self._show_window(self.account_window)

    def open_shop(self):
        if self.shop_window is None:
            self.shop_window = ShopWindow(self.say_text)
        self._show_window(self.shop_window)

    def center_bottom(self):
        """初始位置放在屏幕右下角"""
        geo = self._screen_geo()
        self.move(geo.right() - self.width() - 40, geo.bottom() - self.height() - 20)

    # ======================== 鼠标事件 ========================
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self._drag_started = False
            self.phys_timer.stop()
            self.drag_start_pos = event.globalPos()
            self.drag_offset = event.globalPos() - self.pos()
            self._last_pos = event.globalPos()
            self._last_time = time.monotonic()
            self._move_vx = self._move_vy = 0.0
            QTimer.singleShot(0, self._sync_bubble_layer)
            event.accept()

    def mouseMoveEvent(self, event):
        if self.is_dragging and event.buttons() & Qt.LeftButton:
            delta = event.globalPos() - self.drag_start_pos
            if not self._drag_started:
                if abs(delta.x()) < 5 and abs(delta.y()) < 5:
                    event.accept()
                    return
                self._drag_started = True
                self.pet_label.setPixmap(self.pix_drag)
            self.move(event.globalPos() - self.drag_offset)

            now = time.monotonic()
            dt = max(0.001, now - self._last_time)
            if self._last_pos is not None:
                self._move_vx = (event.globalPos().x() - self._last_pos.x()) / dt
                self._move_vy = (event.globalPos().y() - self._last_pos.y()) / dt
            self._last_pos = event.globalPos()
            self._last_time = now

            if self.bubble.isVisible():
                self.bubble.follow(self._anchor())
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.is_dragging:
            self.is_dragging = False
            self._drag_started = False
            self.pet_label.setPixmap(self.pix_normal)

            delta = event.globalPos() - self.drag_start_pos
            clicked = abs(delta.x()) < 5 and abs(delta.y()) < 5

            if clicked:
                self._click_timer.start()
            elif not self.locked:
                self.vx = max(-MAX_THROW, min(MAX_THROW, self._move_vx))
                self.vy = max(-MAX_THROW, min(MAX_THROW, self._move_vy))
                self._start_physics()
            event.accept()

    def contextMenuEvent(self, event):
        self._show_menu(event.globalPos())
        event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._click_timer.stop()
            self._show_menu(event.globalPos())
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def _show_menu(self, global_pos):
        self._update_account_action()
        self._update_shred_actions()
        self.act_lock.setChecked(self.locked)
        self.act_watch.setChecked(self.watch_on)
        self.pet_menu.exec_(global_pos)

    # ======================== 与总控通信 / 开关 ========================
    def _on_ipc_connection(self):
        while self._ipc.hasPendingConnections():
            sock = self._ipc.nextPendingConnection()
            sock.readyRead.connect(lambda s=sock: self._read_ipc(s))
            sock.disconnected.connect(sock.deleteLater)
            if sock.bytesAvailable():
                self._read_ipc(sock)

    def _read_ipc(self, sock):
        try:
            data = bytes(sock.readAll()).decode("utf-8", "ignore")
        except Exception:
            return
        for line in data.splitlines():
            cmd = line.strip()
            if cmd:
                self._handle_ipc(cmd)

    def _handle_ipc(self, cmd):
        if cmd == "show":
            self.show_pet()
        elif cmd == "quit":
            self._close_pet()
        elif cmd == "reload":
            self._reload_theme()

    def _reload_theme(self):
        app = QApplication.instance()
        if app is None:
            return
        try:
            theme.apply(app)
            for w in app.topLevelWidgets():
                w.update()
        except Exception:
            pass

    def open_control_center(self):
        try:
            if getattr(sys, "frozen", False):
                args = [sys.executable]
            else:
                main_py = os.path.join(store.app_dir(), "main.py")
                if not os.path.exists(main_py):
                    return
                args = [sys.executable, main_py]
            kwargs = {"cwd": store.app_dir()}
            if os.name == "nt":
                kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
            subprocess.Popen(args, **kwargs)
        except Exception:
            pass

    def _close_pet(self):
        try:
            if getattr(self, "tray", None) is not None:
                self.tray.hide()
            if getattr(self, "bubble", None) is not None:
                self.bubble.hide()
            if getattr(self, "chat_input", None) is not None:
                self.chat_input.hide()
            if getattr(self, "trail", None) is not None:
                self.trail.clear()
            self.account_timer.stop()
            self.phys_timer.stop()
            owner = store.load_base("pet_owner.json", {})
            if isinstance(owner, dict) and owner.get("user_id") == store.USER_ID:
                try:
                    os.remove(os.path.join(store.BASE_DATA_DIR, "pet_owner.json"))
                except OSError:
                    pass
        except Exception:
            pass
        QApplication.quit()

    # ======================== 说话 ========================
    def _anchor(self):
        """桌宠头顶中点（全局坐标），气泡挂在这里。"""
        return self.pet_label.mapToGlobal(QPoint(self.pet_label.width() // 2, 0))

    def speak(self):
        """点击时说话（台词在 texts.CLICK_LINES）；工作时显示在工作。"""
        try:
            if studio.is_working():
                self.say_text(texts.STUDIO_WORKING_CLICK, 3000)
                return
        except Exception:
            pass
        self.say_text(random.choice(texts.CLICK_LINES), 3000)

    def say_text(self, text, ms=3500):
        """在头顶冒一个发言框，ms 毫秒后消失。"""
        self.bubble.say(text, self._anchor(), ms)

    # ======================== 功能 ========================
    def open_app(self):
        """快捷打开软件"""
        url = "https://www.qidian.com/book/1037413009/"  # 改成你想打开的网址
        QDesktopServices.openUrl(QUrl(url))
        self.say_text(texts.BOOK_LINE, 3000)

    def daily_fortune(self):
        """每日占卜：同一天结果固定，一天只出一次。"""
        result, first = fortune.draw()
        if first:
            dialogs.show_info(self, FORTUNE_BOX_TITLE, result)
        else:
            dialogs.show_info(self, FORTUNE_BOX_TITLE, texts.FORTUNE_AGAIN)

    def showEvent(self, event):
        super().showEvent(event)
        chat = getattr(self, "chat_input", None)
        if chat is not None:
            chat.follow_pet()
            chat.show()
            QTimer.singleShot(0, self._sync_bubble_layer)

    def moveEvent(self, event):
        super().moveEvent(event)
        chat = getattr(self, "chat_input", None)
        if chat is not None and self.isVisible():
            chat.follow_pet()
        trail = getattr(self, "trail", None)
        if trail is None or not self.trail_on or not self.isVisible():
            return
        if getattr(self, "is_dragging", False) and not getattr(self, "_drag_started", False):
            return
        try:
            center = self.pet_label.mapToGlobal(self.pet_label.rect().center())
            pixmap = self.pix_drag if getattr(self, "_drag_started", False) else self.pix_normal
            trail.add_point(center, pixmap)
        except RuntimeError:
            pass

    def hideEvent(self, event):
        self.phys_timer.stop()
        if getattr(self, "bubble", None) is not None:
            self.bubble.hide()
        if getattr(self, "chat_input", None) is not None:
            self.chat_input.hide()
        if getattr(self, "trail", None) is not None:
            self.trail.clear()
        super().hideEvent(event)

    def closeEvent(self, event):
        """有托盘就收起来，没托盘就真退出。"""
        if self.tray is not None:
            self.hide()
            event.ignore()
            return
        event.accept()
        QApplication.quit()


# ======================== 主程序 ========================
def main():
    args = sys.argv[1:]
    user_id = ""
    if "--user" in args:
        i = args.index("--user")
        if i + 1 < len(args):
            user_id = args[i + 1]
    if not user_id:
        try:
            import accounts
            u = accounts.remembered_user()
            if u is None:
                users = accounts.list_users()
                u = users[0] if users else None
            if u:
                user_id = u.get("id", "")
        except Exception:
            pass
    if user_id:
        store.set_user(user_id)
    try:
        store.save_base("pet_owner.json", {"user_id": store.USER_ID})
    except Exception:
        pass

    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    theme.apply(app)

    # 已经有一个桌宠在跑：让它显示出来，自己退出
    if send_pet_ipc("show"):
        return

    pet = DeskPet()
    pet.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
