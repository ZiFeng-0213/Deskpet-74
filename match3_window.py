# -*- coding: utf-8 -*-
"""消消乐窗口：无限步数、彩色方块、消除/下落动画 + 英文提示词。"""
import time

from PyQt5.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PyQt5.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget
)

import store
import texts
import theme
from match3_engine import Match3, adjacent
from recharge_window import RechargeWindow
from ui import ThemedWindow

BLOCK_COLORS = ["#d64541", "#e0a82e", "#3fa66b", "#3b7fc4", "#8e5bb5", "#2aa79b"]
BLOCK_OUTLINE = "#5c3a1c"
CLEAR_DURATION = 0.16
FALL_DURATION = 0.26


def draw_block(painter, kind, cx, cy, radius, scale=1.0):
    """彩色圆角方块（所有种类只靠颜色区分）。"""
    if scale <= 0.02:
        return
    color = QColor(BLOCK_COLORS[kind % len(BLOCK_COLORS)])
    r = radius * scale
    rect = QRectF(cx - r, cy - r, 2 * r, 2 * r)

    grad = QLinearGradient(0, cy - r, 0, cy + r)
    grad.setColorAt(0.0, color.lighter(130))
    grad.setColorAt(0.55, color)
    grad.setColorAt(1.0, color.darker(118))

    painter.setPen(QPen(QColor(BLOCK_OUTLINE), max(1.2, 1.1 * scale)))
    painter.setBrush(grad)
    painter.drawRoundedRect(rect, r * 0.30, r * 0.30)

    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(255, 255, 255, 70))
    painter.drawRoundedRect(
        QRectF(cx - r * 0.62, cy - r * 0.74, r * 0.90, r * 0.22), r * 0.10, r * 0.10)


class BoardWidget(QWidget):
    def __init__(self, game, on_swap, parent=None):
        super().__init__(parent)
        self.game = game
        self.on_swap = on_swap
        self.selected = None
        self.display = None
        self._busy = False

        self._phases = []
        self._phase_idx = 0
        self._stage = "clear"
        self._t = 0.0
        self._last = 0.0
        self._on_done = None
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

        self._word = None
        self._word_alpha = 0.0
        self._word_timer = QTimer(self)
        self._word_timer.setInterval(35)
        self._word_timer.timeout.connect(self._fade_word)

        self.setMinimumSize(360, 360)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)

    # ---------------- 动画状态 ----------------
    def is_busy(self):
        return self._busy

    def play_animation(self, phases, word_text=None, on_done=None):
        if not phases:
            if on_done:
                on_done()
            return
        self._phases = phases
        self._phase_idx = 0
        self._stage = "clear"
        self._t = 0.0
        self._on_done = on_done
        self._busy = True
        self.selected = None
        self.display = [row[:] for row in phases[0]["before_clear"]]
        self._last = time.perf_counter()
        self._timer.start()
        if word_text:
            self._word = word_text
            self._word_alpha = 1.0
            self._word_timer.start()
        self.update()

    def _tick(self):
        now = time.perf_counter()
        dt = min(0.06, now - self._last)
        self._last = now
        duration = CLEAR_DURATION if self._stage == "clear" else FALL_DURATION
        self._t += dt / duration
        if self._t >= 1.0:
            if self._stage == "clear":
                self._stage = "fall"
                self._t = 0.0
                self.display = [row[:] for row in self._phases[self._phase_idx]["before_fill"]]
            else:
                self._phase_idx += 1
                if self._phase_idx >= len(self._phases):
                    self._finish()
                    return
                self.display = [
                    row[:] for row in self._phases[self._phase_idx - 1]["after_fill"]
                ]
                self._stage = "clear"
                self._t = 0.0
        self.update()

    def _finish(self):
        self._timer.stop()
        self._busy = False
        self.display = None
        self._phases = []
        self.update()
        cb = self._on_done
        self._on_done = None
        if cb:
            cb()

    def _fade_word(self):
        self._word_alpha -= 0.055
        if self._word_alpha <= 0:
            self._word_alpha = 0.0
            self._word = None
            self._word_timer.stop()
        self.update()

    # ---------------- 鼠标 ----------------
    def _geom(self):
        w, h = self.width(), self.height()
        side = max(40.0, min(w, h) - 8.0)
        cell = side / float(max(self.game.rows, self.game.cols))
        ox = (w - side) / 2.0
        oy = (h - side) / 2.0
        return ox, oy, cell, side

    def _cell_at(self, pos):
        ox, oy, cell, _side = self._geom()
        if cell <= 0:
            return None
        c = int((pos.x() - ox) // cell)
        r = int((pos.y() - oy) // cell)
        if 0 <= r < self.game.rows and 0 <= c < self.game.cols:
            return (r, c)
        return None

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        if self._busy or self.game.over:
            return
        cell = self._cell_at(event.pos())
        if cell is None:
            return
        if self.selected is None:
            self.selected = cell
            self.update()
        elif self.selected == cell:
            self.selected = None
            self.update()
        elif adjacent(self.selected, cell):
            a, b = self.selected, cell
            self.selected = None
            self.update()
            self.on_swap(a, b)
        else:
            self.selected = cell
            self.update()
        event.accept()

    # ---------------- 绘制 ----------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        ox, oy, cell, side = self._geom()
        rows, cols = self.game.rows, self.game.cols
        radius = cell * 0.34

        board = self.display if self.display is not None else self.game.board

        # 格子底
        for r in range(rows):
            for c in range(cols):
                x = ox + c * cell
                y = oy + r * cell
                bg = QColor(theme.BOARD_A) if (r + c) % 2 == 0 else QColor(theme.BOARD_B)
                if self.selected == (r, c):
                    bg = QColor(theme.BOARD_SEL)
                painter.setPen(QPen(QColor(theme.BOARD_LINE), 1.0))
                painter.setBrush(bg)
                painter.drawRoundedRect(QRectF(x + 1.5, y + 1.5, cell - 3, cell - 3), 5, 5)

        if self._busy and self._phases:
            phase = self._phases[self._phase_idx]
            if self._stage == "clear":
                t = self._t
                e = t * t
                cleared = set(phase["cleared"])
                for r in range(rows):
                    for c in range(cols):
                        kind = board[r][c]
                        if kind is None or kind < 0:
                            continue
                        cx = ox + c * cell + cell / 2.0
                        cy = oy + r * cell + cell / 2.0
                        scale = (1.0 - e) if (r, c) in cleared else 1.0
                        draw_block(painter, kind, cx, cy, radius, scale)
            else:
                # 下落：旧方块从原位置滑到新位置，新方块从棋盘上方掉进来
                t = self._t
                e = t * t
                before = phase["before_fill"]
                after = phase["after_fill"]
                painter.save()
                painter.setClipRect(QRectF(ox, oy, side, side))
                for c in range(cols):
                    existing = [(r, before[r][c]) for r in range(rows)
                                if before[r][c] not in (None, -1)]
                    missing = rows - len(existing)
                    for k, (from_row, kind) in enumerate(existing):
                        to_row = missing + k
                        cur = from_row + (to_row - from_row) * e
                        cx = ox + c * cell + cell / 2.0
                        cy = oy + cur * cell + cell / 2.0
                        draw_block(painter, kind, cx, cy, radius)
                    for i in range(missing):
                        kind = after[i][c]
                        if kind is None or kind < 0:
                            continue
                        from_row = i - missing
                        cur = from_row + (i - from_row) * e
                        cx = ox + c * cell + cell / 2.0
                        cy = oy + cur * cell + cell / 2.0
                        draw_block(painter, kind, cx, cy, radius)
                painter.restore()
        else:
            for r in range(rows):
                for c in range(cols):
                    kind = board[r][c]
                    if kind is None or kind < 0:
                        continue
                    cx = ox + c * cell + cell / 2.0
                    cy = oy + r * cell + cell / 2.0
                    draw_block(painter, kind, cx, cy, radius)

        # 选中框
        if self.selected is not None and not self._busy:
            r, c = self.selected
            x = ox + c * cell
            y = oy + r * cell
            painter.setPen(QPen(QColor(theme.BOARD_SEL_BORDER), 2.6))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(x + 2, y + 2, cell - 4, cell - 4), 5, 5)

        # 棋盘外框
        painter.setPen(QPen(QColor(theme.BOARD_OUTER), 1.5))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(QRectF(ox + 0.75, oy + 0.75, side - 1.5, side - 1.5), 8, 8)

        # 英文提示词
        if self._word and self._word_alpha > 0:
            painter.save()
            painter.setOpacity(self._word_alpha)
            font = QFont(self.font())
            font.setBold(True)
            font.setPixelSize(max(24, int(cell * 0.82)))
            painter.setFont(font)
            fm = painter.fontMetrics()
            tw = fm.boundingRect(self._word).width()
            th = fm.height()
            cx = ox + side / 2.0
            cy = oy + side * 0.42
            padx, pady = 16, 8
            pill = QRectF(cx - tw / 2.0 - padx, cy - th / 2.0 - pady,
                          tw + padx * 2, th + pady * 2)
            painter.setPen(QPen(QColor(theme.BOARD_OUTER), 2))
            pill_bg = QColor(theme.CARD)
            pill_bg.setAlpha(238)
            painter.setBrush(pill_bg)
            painter.drawRoundedRect(pill, 12, 12)
            painter.setPen(QColor(theme.BOARD_SEL_BORDER))
            painter.drawText(pill, Qt.AlignCenter, self._word)
            painter.restore()

        painter.end()


class Match3Window(ThemedWindow):
    def __init__(self, say_cb=None):
        super().__init__(texts.MATCH3_TITLE)
        self.game = Match3(1)
        self._best = self._load_best()
        self._animating = False
        self._say_cb = say_cb
        self._recharge_window = None
        self._build()
        self.setMinimumSize(460, 560)
        self.resize(540, 660)
        self._refresh()

    # ---------------- 界面 ----------------
    def _build(self):
        top = QHBoxLayout()
        top.setSpacing(10)
        self.level_label = QLabel("")
        self.level_label.setObjectName("songTitle")
        self.score_label = QLabel("")
        self.moves_label = QLabel("")
        self.moves_label.setObjectName("muted")
        top.addWidget(self.level_label)
        top.addStretch(1)
        top.addWidget(self.score_label)
        top.addWidget(self.moves_label)
        self.recharge_btn = QPushButton(texts.MATCH3_RECHARGE)
        theme.fit_button(self.recharge_btn)
        self.recharge_btn.setCursor(Qt.PointingHandCursor)
        self.recharge_btn.clicked.connect(lambda *_: self._open_recharge())
        top.addWidget(self.recharge_btn)
        self.body.addLayout(top)

        self.best_label = QLabel("")
        self.best_label.setObjectName("muted")
        self.body.addWidget(self.best_label)

        self.board_widget = BoardWidget(self.game, self._on_swap)
        self.body.addWidget(self.board_widget, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        self.restart_btn = QPushButton(texts.MATCH3_RESTART)
        self.new_btn = QPushButton(texts.MATCH3_NEW)
        self.next_btn = QPushButton(texts.MATCH3_NEXT)
        self.next_btn.setObjectName("primary")
        for b in (self.restart_btn, self.new_btn, self.next_btn):
            theme.fit_button(b)
            b.setCursor(Qt.PointingHandCursor)
        self.restart_btn.clicked.connect(lambda *_: self._restart())
        self.new_btn.clicked.connect(lambda *_: self._new_game())
        self.next_btn.clicked.connect(lambda *_: self._next_level())
        bottom.addWidget(self.restart_btn)
        bottom.addWidget(self.new_btn)
        bottom.addStretch(1)
        bottom.addWidget(self.next_btn)
        self.body.addLayout(bottom)

        self.status_label = QLabel(texts.MATCH3_HINT)
        self.status_label.setObjectName("muted")
        self.status_label.setWordWrap(True)
        self.body.addWidget(self.status_label)

    # ---------------- 刷新 ----------------
    def _refresh(self):
        self.level_label.setText(texts.MATCH3_LEVEL.format(n=self.game.level))
        self.score_label.setText(texts.MATCH3_SCORE.format(
            score=self.game.score, target=self.game.target))
        self.moves_label.setText(texts.MATCH3_UNLIMITED)
        self.best_label.setText(texts.MATCH3_BEST.format(
            level=self._best.get("level", 0), score=self._best.get("score", 0)))
        self.restart_btn.setEnabled(not self._animating)
        self.new_btn.setEnabled(not self._animating)
        self.next_btn.setEnabled(bool(self.game.won) and not self._animating)
        self.board_widget.update()

    # ---------------- 操作 ----------------
    def _on_swap(self, a, b):
        if self._animating or self.game.over:
            return
        res = self.game.try_swap(a, b)
        if not res.get("valid"):
            self.status_label.setText(texts.MATCH3_INVALID)
            self._refresh()
            return

        chain = max(1, int(res.get("chain", 1)))
        words = getattr(texts, "MATCH3_WORDS", None) or ["Good!", "Great!", "Well done!"]
        word = words[min(chain - 1, len(words) - 1)]

        msg = texts.MATCH3_GAIN.format(
            n=res.get("cleared", 0), chain=chain, points=res.get("points", 0))
        if res.get("reshuffled"):
            msg += "  " + texts.MATCH3_NOMOVE
        if self.game.won:
            msg = texts.MATCH3_WIN + "  " + msg
            self._update_best()
        self.status_label.setText(msg)

        self._animating = True
        self._refresh()
        self.board_widget.play_animation(
            res.get("phases") or [], word_text=word, on_done=self._anim_done)

    def _anim_done(self):
        self._animating = False
        self._refresh()

    def _restart(self):
        if self._animating:
            return
        self.game.restart()
        self.status_label.setText(texts.MATCH3_HINT)
        self._refresh()

    def _new_game(self):
        if self._animating:
            return
        self.game.start_level(1)
        self.status_label.setText(texts.MATCH3_HINT)
        self._refresh()

    def _next_level(self):
        if self._animating or not self.game.won:
            return
        self.game.next_level()
        self.status_label.setText(texts.MATCH3_HINT)
        self._refresh()

    # ---------------- 充值 ----------------
    def _open_recharge(self):
        if self._recharge_window is None:
            self._recharge_window = RechargeWindow(say_cb=self._say_cb)
        w = self._recharge_window
        w.show()
        w.raise_()
        w.activateWindow()

    # ---------------- 存档 ----------------
    def _load_best(self):
        data = store.load("match3.json", {})
        if not isinstance(data, dict):
            data = {}
        return {
            "level": int(data.get("level", 0) or 0),
            "score": int(data.get("score", 0) or 0),
        }

    def _update_best(self):
        changed = False
        if self.game.level > self._best.get("level", 0):
            self._best["level"] = self.game.level
            changed = True
        if self.game.score > self._best.get("score", 0):
            self._best["score"] = self.game.score
            changed = True
        if changed:
            try:
                store.save("match3.json", self._best)
            except OSError:
                pass

    def closeEvent(self, event):
        self.hide()
        event.ignore()
