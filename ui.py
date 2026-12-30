# -*- coding: utf-8 -*-
"""通用窗口外壳 + 头顶发言气泡。

ThemedWindow：无边框、米白卡片、金线描边、投影、可拖动、可缩放（拖边缘/角，双击标题栏最大化）。
SpeechBubble：独立浮层，米白底 + 金边 + 牵引线，自动折行，位置固定在桌宠头顶。
"""
import ctypes
import sys
import time

from PyQt5.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PyQt5.QtGui import (QBrush, QColor, QFontMetrics, QLinearGradient, QPainter,
                         QPainterPath, QPen, QPolygonF)
from PyQt5.QtWidgets import (QApplication, QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
                             QLabel, QPushButton, QVBoxLayout, QWidget)

import texts
import theme

RESIZE_BAND = 12

def place_above_pet(win, pet):
    """Windows：把浮动窗放到桌宠正上方的那一层，不越过压在桌宠上面的窗口。

    先找出桌宠在当前 z-order 中紧挨着的上方可见窗口（跳过自己），
    再把 win 插到那个窗口下面；如果桌宠本身就在最上层，就把 win 放到最上层。
    这样桌宠被页面压住时，窗口也跟着压在页面下面，而不是单独冒到页面上面。
    非 Windows 暂时交回调用方处理。
    """
    if sys.platform != "win32" or pet is None:
        return False
    try:
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        GW_HWNDPREV = 3
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_NOACTIVATE = 0x0010

        user32.GetWindow.argtypes = [wintypes.HWND, ctypes.c_uint]
        user32.GetWindow.restype = wintypes.HWND
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.IsWindowVisible.restype = wintypes.BOOL
        user32.SetWindowPos.argtypes = [
            wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, ctypes.c_int, ctypes.c_uint,
        ]
        user32.SetWindowPos.restype = wintypes.BOOL

        win_hwnd = int(win.winId())
        pet_hwnd = int(pet.winId())
        if not win_hwnd or not pet_hwnd:
            return False

        other = user32.GetWindow(pet_hwnd, GW_HWNDPREV)
        while other:
            other_int = int(other)
            if other_int != win_hwnd and user32.IsWindowVisible(other):
                break
            other = user32.GetWindow(other, GW_HWNDPREV)
        insert_after = other if other else ctypes.c_void_p(-1)
        return bool(user32.SetWindowPos(
            win_hwnd, insert_after, 0, 0, 0, 0,
            SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE))
    except Exception:
        return False




def enable_mac_tool_window(widget):
    """macOS 下让 Qt.Tool 浮窗在应用失焦时也保持显示。"""
    if sys.platform != "darwin":
        return
    attr = getattr(Qt, "WA_MacAlwaysShowToolWindow", None)
    if attr is not None:
        try:
            widget.setAttribute(attr, True)
        except Exception:
            pass


class _EntranceSweep(QWidget):
    """窗口打开时闪过的很轻的扫描线。"""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAutoFillBackground(False)
        self.setGeometry(parent.rect())
        self._start = time.monotonic()
        self._duration = 0.28
        self._timer = QTimer(self)
        self._timer.setInterval(25)
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        self.show()
        self.raise_()

    def _tick(self):
        if time.monotonic() - self._start >= self._duration:
            self._timer.stop()
            parent = self.parentWidget()
            if parent is not None and getattr(parent, "_entrance_sweep", None) is self:
                parent._entrance_sweep = None
            self.deleteLater()
            return
        self.update()

    def paintEvent(self, event):
        t = (time.monotonic() - self._start) / self._duration
        t = max(0.0, min(1.0, t))
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)

        band_h = max(36, int(h * 0.22))
        y = int(-band_h + (h + band_h + 24) * t)
        grad = QLinearGradient(0, y, 0, y + band_h)
        grad.setColorAt(0.0, QColor(244, 241, 234, 0))
        grad.setColorAt(0.5, QColor(244, 241, 234, 24))
        grad.setColorAt(1.0, QColor(244, 241, 234, 0))
        painter.fillRect(QRect(0, max(0, y), w, band_h), QBrush(grad))

        colors = (self._white(), self._red(), self._blue())
        alpha = int(78 * (1.0 - t))
        for i in range(3):
            yy = y + 8 + i * 8
            if 0 <= yy < h:
                col = colors[i]
                col.setAlpha(alpha)
                painter.fillRect(0, yy, w, 2, col)
        painter.end()

    @staticmethod
    def _white():
        return QColor("#f4f1ea")

    @staticmethod
    def _red():
        return QColor("#d0262f")

    @staticmethod
    def _blue():
        return QColor("#35c8ff")


def play_entrance(widget):
    try:
        if widget.width() < 80 or widget.height() < 60:
            return
        old = getattr(widget, "_entrance_sweep", None)
        if old is not None:
            try:
                old.deleteLater()
            except RuntimeError:
                pass
        widget._entrance_sweep = _EntranceSweep(widget)
    except RuntimeError:
        pass


class ThemedWindow(QWidget):
    """所有功能窗口的壳：卡片 + 标题栏 + 投影。子类往 self.body 里加控件。"""

    def __init__(self, title, parent=None):
        flags = Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        super().__init__(parent, flags)
        enable_mac_tool_window(self)
        title = theme.plain(title)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle(title)
        self.setMouseTracking(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)
        self.card = QFrame()
        self.card.setObjectName("card")
        self.card.setCursor(Qt.ArrowCursor)
        outer.addWidget(self.card)

        shadow = QGraphicsDropShadowEffect(self.card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 170))
        self.card.setGraphicsEffect(shadow)

        inner = QVBoxLayout(self.card)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(0)

        self.header = QFrame()
        self.header.setObjectName("header")
        self.header.setFixedHeight(46)
        hl = QHBoxLayout(self.header)
        hl.setContentsMargins(18, 0, 10, 0)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("winTitle")
        self.title_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.close_btn = QPushButton(texts.CLOSE_BTN)
        self.close_btn.setObjectName("closeBtn")
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.ensurePolished()
        self.close_btn.setMinimumHeight(28)
        self.close_btn.clicked.connect(self.close)
        hl.addWidget(self.title_label)
        hl.addStretch(1)
        hl.addWidget(self.close_btn)
        inner.addWidget(self.header)

        holder = QWidget()
        self.body = QVBoxLayout(holder)
        self.body.setContentsMargins(18, 16, 18, 18)
        self.body.setSpacing(12)
        inner.addWidget(holder)

        self.header.installEventFilter(self)
        self._drag_offset = None

        # 缩放 / 最大化状态
        self._resize_edges = ""
        self._resize_start_global = None
        self._resize_start_geom = None
        self._maximized = False
        self._normal_geometry = None

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, lambda: play_entrance(self))

    # ---------------- 标题栏：拖动 / 双击最大化 ----------------
    def eventFilter(self, obj, event):
        if obj is self.header:
            if event.type() == QEvent.MouseButtonDblClick and event.button() == Qt.LeftButton:
                self._toggle_maximize()
                return True
            if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                self._drag_offset = event.globalPos() - self.frameGeometry().topLeft()
                return True
            if event.type() == QEvent.MouseMove and self._drag_offset is not None:
                if self._maximized:
                    self._maximized = False
                self.move(event.globalPos() - self._drag_offset)
                return True
            if event.type() == QEvent.MouseButtonRelease:
                self._drag_offset = None
                return True
        return super().eventFilter(obj, event)

    def _toggle_maximize(self):
        if self._maximized:
            self._maximized = False
            if self._normal_geometry is not None:
                self.setGeometry(self._normal_geometry)
            return
        self._normal_geometry = QRect(self.geometry())
        self._maximized = True
        desk = QApplication.desktop()
        idx = desk.screenNumber(self)
        self.setGeometry(desk.availableGeometry(idx))

    # ---------------- 边缘 / 角拉伸 ----------------
    def _edges_at(self, pos):
        x, y = pos.x(), pos.y()
        w, h = self.width(), self.height()
        edges = ""
        if x <= RESIZE_BAND:
            edges += "l"
        elif x >= w - RESIZE_BAND - 1:
            edges += "r"
        if y <= RESIZE_BAND:
            edges += "t"
        elif y >= h - RESIZE_BAND - 1:
            edges += "b"
        return edges

    @staticmethod
    def _cursor_for(edges):
        if edges in ("lt", "rb"):
            return Qt.SizeFDiagCursor
        if edges in ("rt", "lb"):
            return Qt.SizeBDiagCursor
        if edges in ("l", "r"):
            return Qt.SizeHorCursor
        if edges in ("t", "b"):
            return Qt.SizeVerCursor
        return None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and not self._maximized:
            edges = self._edges_at(event.pos())
            if edges:
                self._resize_edges = edges
                self._resize_start_global = event.globalPos()
                self._resize_start_geom = QRect(self.geometry())
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._resize_edges and event.buttons() & Qt.LeftButton:
            self._apply_resize(event.globalPos())
            event.accept()
            return
        if not self._maximized:
            edges = self._edges_at(event.pos())
            cursor = self._cursor_for(edges)
            if cursor is not None:
                self.setCursor(cursor)
            else:
                self.unsetCursor()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._resize_edges:
            self._resize_edges = ""
            self._resize_start_global = None
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _apply_resize(self, global_pos):
        delta = global_pos - self._resize_start_global
        g = QRect(self._resize_start_geom)
        min_w = max(self.minimumWidth(), 320)
        min_h = max(self.minimumHeight(), 240)
        edges = self._resize_edges
        if "l" in edges:
            g.setLeft(min(g.left() + delta.x(), g.right() - min_w + 1))
        elif "r" in edges:
            g.setRight(max(g.right() + delta.x(), g.left() + min_w - 1))
        if "t" in edges:
            g.setTop(min(g.top() + delta.y(), g.bottom() - min_h + 1))
        elif "b" in edges:
            g.setBottom(max(g.bottom() + delta.y(), g.top() + min_h - 1))
        self.setGeometry(g)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._maximized:
            return
        # 右下角的小斜线，提示这里可以拉大
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(QPen(theme.color(theme.GOLD_DIM), 1.4))
        w, h = self.width(), self.height()
        for i in (0, 4, 8):
            painter.drawLine(QPointF(w - 5 - i, h - 4), QPointF(w - 4, h - 5 - i))
        painter.end()


class SpeechBubble(QWidget):
    """桌宠的发言框：独立浮层，不会挡住鼠标，自动关。"""

    PAD = 14
    MAX_TEXT_W = 320

    def __init__(self, pet=None):
        flags = Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        super().__init__(None, flags)
        enable_mac_tool_window(self)
        self._pet = pet
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_ShowWithoutActivating)

        self._text = ""
        self._bubble_w = 0
        self._bubble_h = 0
        self._font = self.font()
        self._font.setPointSize(10)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    # ---------------- 对外 ----------------
    def say(self, text, anchor_global, ms=3500):
        """anchor_global 是桌宠头顶中点的全局坐标（QPoint）。"""
        self._text = text
        self._measure()
        total_h = int(self._bubble_h * 2) + 10   # 气泡 + 约等于气泡高的间隔 + 尾巴
        self.resize(int(self._bubble_w), total_h)
        self._place(anchor_global)
        self.show()
        self.raise_with_pet()
        self._timer.start(ms)

    def follow(self, anchor_global):
        """桌宠被拖动时跟着走。"""
        if self.isVisible():
            self._place(anchor_global)

    def raise_with_pet(self):
        """和桌宠保持同一图层优先级：贴在桌宠正上方，不单独冒到页面上面。"""
        if self._pet is not None and self._pet.isVisible():
            if place_above_pet(self, self._pet):
                return
        self.raise_()

    # ---------------- 尺寸与位置 ----------------
    def _measure(self):
        fm = QFontMetrics(self._font)
        rect = fm.boundingRect(QRect(0, 0, self.MAX_TEXT_W, 10000),
                               Qt.TextWordWrap | Qt.AlignLeft, self._text)
        text_w = max(40, min(self.MAX_TEXT_W, rect.width()))
        self._bubble_w = text_w + self.PAD * 2
        self._bubble_h = rect.height() + self.PAD * 2

    def _place(self, anchor_global):
        w, h = self.width(), self.height()
        cx = anchor_global.x()
        x = int(cx - w / 2)
        y = int(anchor_global.y() - h)

        desk = QApplication.desktop()
        idx = desk.screenNumber(QPoint(int(cx), int(anchor_global.y())))
        geo = desk.screenGeometry(idx)
        x = max(geo.left() + 6, min(x, geo.right() - w - 6))
        y = max(geo.top() + 6, y)
        self.move(x, y)

    # ---------------- 绘制 ----------------
    def paintEvent(self, event):
        if not self._text:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        w, h = self._bubble_w, self._bubble_h
        rect = QRectF(1.0, 1.0, w - 2.0, h - 2.0)

        path = QPainterPath()
        path.addRoundedRect(rect, 10, 10)

        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, theme.color(theme.BUBBLE_TOP))
        grad.setColorAt(1.0, theme.color(theme.BUBBLE_BOTTOM))
        painter.fillPath(path, grad)

        painter.setPen(QPen(theme.color(theme.BUBBLE_BORDER), 1.6))
        painter.drawPath(path)

        painter.setPen(QPen(theme.color(theme.GOLD, 150), 1.0))
        painter.drawRoundedRect(rect.adjusted(4, 4, -4, -4), 8, 8)

        # 牵引线 + 末端小菱角，指向桌宠头顶
        cx = w / 2.0
        top = h + 2.0
        bottom = self.height() - 10.0
        painter.setPen(QPen(theme.color(theme.BUBBLE_BORDER), 1.0))
        painter.drawLine(QPointF(cx, top), QPointF(cx, bottom - 4))
        painter.setPen(Qt.NoPen)
        painter.setBrush(theme.color(theme.BUBBLE_BORDER))
        painter.drawPolygon(QPolygonF([
            QPointF(cx, bottom - 6),
            QPointF(cx + 3.5, bottom - 1),
            QPointF(cx, bottom + 4),
            QPointF(cx - 3.5, bottom - 1),
        ]))

        painter.setPen(QPen(theme.color(theme.BUBBLE_TEXT)))
        painter.setFont(self._font)
        text_rect = QRectF(self.PAD, self.PAD, w - 2 * self.PAD, h - 2 * self.PAD)
        painter.drawText(text_rect, Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignVCenter, self._text)
        painter.end()
