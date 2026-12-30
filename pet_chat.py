# -*- coding: utf-8 -*-
"""桌宠下方的对话输入框：薄薄一条半透明浮层，回车发送。

- 不使用 AI；默认从 texts.PET_CHAT_REPLIES 的短句库里随机回复
- 输入里出现“诡异游戏 / 主神 / 系统”时回复“被消音”并触发乱码特效
- 输入里出现“高考”时回复“高考加油”
- 图层跟随桌宠：压在桌宠上面的页面不会反过来被它盖住
"""
import random
import sys
import time

from PyQt5.QtCore import QEvent, QPoint, QRect, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QPainter, QPalette
from PyQt5.QtWidgets import (
    QApplication, QLineEdit, QVBoxLayout, QWidget
)

import texts
import theme
from ui import place_above_pet, enable_mac_tool_window

GLITCH_GLYPHS = (
    "0x1A", "ERR", "0101", "##", "null", "//", "??", "0xFF", "11", "::",
    "▒", "█", "▓", "//", "??", "ERR",
)
GLITCH_COLORS = ("#d0262f", "#111011", "#35c8ff", "#f4f1ea")


def choose_reply(text):
    """按关键词选择回复，返回 (回复文字, 是否播放乱码特效)。"""
    text = str(text or "")
    for word in getattr(texts, "PET_CHAT_GLITCH_WORDS", ("诡异游戏", "主神", "系统")):
        if word and word in text:
            return getattr(texts, "PET_CHAT_GLITCH_LINE", "……你知道你被消音了吗？"), True
    for word in getattr(texts, "PET_CHAT_GAOKAO_WORDS", ("高考",)):
        if word and word in text:
            return getattr(texts, "PET_CHAT_GAOKAO_LINE", "高考加油"), False
    replies = getattr(texts, "PET_CHAT_REPLIES", None) or ["嗯。"]
    return random.choice(replies), False


class _GlitchOverlay(QWidget):
    """盖在输入框上的乱码层，不挡鼠标，只短暂显示。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.hide()
        self._until = 0.0
        self._seed = 1
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    def start(self, ms=900):
        self._until = time.monotonic() + ms / 1000.0
        self._seed = (time.time_ns() & 0xFFFFFFFF) or 1
        parent = self.parentWidget()
        if parent is not None:
            self.setGeometry(parent.rect())
        self.raise_()
        self.show()
        self._timer.start()
        self.update()

    def stop(self):
        self._timer.stop()
        self.hide()

    def _tick(self):
        if time.monotonic() >= self._until:
            self.stop()
            return
        self._seed = (self._seed * 1664525 + 1013904223) & 0xFFFFFFFF
        self.update()

    def paintEvent(self, event):
        if time.monotonic() > self._until:
            return
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0:
            return
        rng = random.Random(self._seed)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        # 错位色带 / 扫描线
        for _ in range(5):
            band = QColor(rng.choice(GLITCH_COLORS))
            band.setAlpha(rng.randint(35, 90))
            y = rng.randint(0, max(0, h - 2))
            bh = rng.randint(1, max(2, h // 5))
            painter.fillRect(QRect(rng.randint(-6, 6), y, w, bh), band)
        for _ in range(8):
            line = QColor(rng.choice(GLITCH_COLORS))
            line.setAlpha(rng.randint(90, 180))
            painter.fillRect(
                QRect(rng.randint(-20, w // 2), rng.randrange(h),
                      rng.randint(18, max(24, w // 2)), 1),
                line,
            )

        # 乱码字符
        font = QFont("Consolas")
        font.setBold(True)
        for _ in range(max(10, w // 28)):
            font.setPixelSize(rng.choice((11, 13, 15, 18)))
            painter.setFont(font)
            color = QColor(rng.choice(GLITCH_COLORS))
            color.setAlpha(rng.randint(150, 245))
            painter.setPen(color)
            painter.drawText(
                rng.randint(-10, max(-10, w - 24)),
                rng.randint(12, max(12, h - 2)),
                rng.choice(GLITCH_GLYPHS),
            )
        painter.end()


class PetChatInput(QWidget):
    """桌宠下方的细长半透明输入框。"""

    HEIGHT = 40
    FONT_PX = 18

    def __init__(self, pet=None, pet_label=None, say_cb=None):
        flags = Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        super().__init__(None, flags)
        enable_mac_tool_window(self)
        self._pet = pet
        self._pet_label = pet_label
        self._say_cb = say_cb
        self._glitch_until = 0.0

        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedSize(
            pet_label.width() if pet_label is not None else 400,
            self.HEIGHT,
        )

        self.edit = QLineEdit(self)
        self.edit.setObjectName("petChatEdit")
        self.edit.setFrame(False)
        self.edit.setMaxLength(160)
        self.edit.setPlaceholderText(
            getattr(texts, "PET_CHAT_PLACEHOLDER", "和齐斯说点什么，按回车发送"))
        self.edit.setStyleSheet(
            "QLineEdit#petChatEdit { background: transparent; border: none; padding: 0 2px; }")
        self.edit.returnPressed.connect(self._submit)
        self.edit.installEventFilter(self)
        self._apply_edit_colors()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(0)
        layout.addWidget(self.edit)

        self.overlay = _GlitchOverlay(self)
        self.overlay.hide()

    # ---------------- 外观 ----------------
    def _apply_edit_colors(self):
        font = self.edit.font()
        font.setPixelSize(self.FONT_PX)
        self.edit.setFont(font)
        palette = self.edit.palette()
        palette.setColor(QPalette.Text, theme.color(theme.INK))
        palette.setColor(QPalette.Base, Qt.transparent)
        placeholder_role = getattr(QPalette, "PlaceholderText", QPalette.Text)
        palette.setColor(placeholder_role, theme.color(theme.MUTED, 185))
        palette.setColor(QPalette.Highlight, theme.color(theme.GOLD, 170))
        palette.setColor(QPalette.HighlightedText, theme.color(theme.INK))
        self.edit.setPalette(palette)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        rect = self.rect().adjusted(1, 1, -1, -1)
        glitching = time.monotonic() < self._glitch_until
        bg = theme.color(theme.CARD_DEEP, 195)
        painter.setPen(Qt.NoPen)
        painter.setBrush(bg)
        painter.drawRoundedRect(rect, 10, 10)
        if glitching:
            painter.setPen(theme.color("#d0262f", 210))
            painter.drawRoundedRect(rect, 10, 10)
            painter.setPen(theme.color("#35c8ff", 150))
            painter.drawLine(2, h // 2, w - 2, h // 2)
        else:
            painter.setPen(theme.color(theme.GOLD, 205))
            painter.drawRoundedRect(rect, 10, 10)
        painter.end()

    def eventFilter(self, obj, event):
        if obj is self.edit and event.type() == QEvent.FocusIn:
            QTimer.singleShot(0, self.place_with_pet)
        return super().eventFilter(obj, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "overlay"):
            self.overlay.setGeometry(self.rect())

    # ---------------- 跟随 / 图层 ----------------
    def follow_pet(self):
        if self._pet_label is None:
            return
        bottom_left = self._pet_label.mapToGlobal(
            QPoint(0, self._pet_label.height()))
        w, h = self.width(), self.height()
        x = bottom_left.x()
        y = bottom_left.y() + 4
        desk = QApplication.desktop()
        idx = desk.screenNumber(bottom_left)
        geo = desk.availableGeometry(idx)
        x = max(geo.left() + 6, min(x, geo.right() - w - 6))
        y = max(geo.top() + 6, min(y, geo.bottom() - h - 6))
        self.move(x, y)

    def place_with_pet(self):
        """和桌宠保持同一图层优先级，不盖住压在桌宠上的页面。"""
        if self._pet is not None and self._pet.isVisible():
            if place_above_pet(self, self._pet):
                return
        self.raise_()

    # ---------------- 发送 / 回复 ----------------
    def _submit(self):
        text = self.edit.text().strip()
        if not text:
            return
        reply, glitch = choose_reply(text)
        self.edit.clear()
        self.edit.setFocus()
        if glitch:
            self.play_glitch()
        self._speak(reply)

    def play_glitch(self, ms=900):
        self._glitch_until = time.monotonic() + ms / 1000.0
        self.overlay.start(ms)
        self.update()
        QTimer.singleShot(ms + 50, self._finish_glitch)

    def _finish_glitch(self):
        if time.monotonic() >= self._glitch_until:
            self.update()

    def _speak(self, line):
        if callable(self._say_cb) and line:
            try:
                self._say_cb(line, 3500)
            except TypeError:
                self._say_cb(line)
            except Exception:
                pass

    # ---------------- 生命周期 ----------------
    def showEvent(self, event):
        super().showEvent(event)
        self._apply_edit_colors()
        self.follow_pet()
        self.overlay.setGeometry(self.rect())
        QTimer.singleShot(0, self.place_with_pet)

    def hideEvent(self, event):
        self.overlay.stop()
        super().hideEvent(event)
