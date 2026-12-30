# -*- coding: utf-8 -*-
"""自绘的主题确认/提示弹窗，用来替代系统 QMessageBox。

- 米白 / 暗红黑金两套主题共用同一套 QSS，不再出现系统英文 Yes/No、系统图标和灰白警告框
- 所有按钮文案都是中文：是 / 否 / 确定 / 关闭
- 支持二选一确认、单按钮提示，以及三按钮的自定义选择
"""
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QApplication, QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
    QLabel, QPushButton, QVBoxLayout, QWidget
)

import texts
import theme
from ui import play_entrance


class ThemedMessageDialog(QDialog):
    def __init__(self, parent, title, message, buttons, default_value=None):
        super().__init__(parent)
        self._value = None
        self._default_value = default_value

        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setWindowTitle(theme.plain(title) or texts.DIALOG_TITLE)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(0)

        card = QFrame()
        card.setObjectName("card")
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 170))
        card.setGraphicsEffect(shadow)
        outer.addWidget(card)

        inner = QVBoxLayout(card)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(0)

        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(44)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(16, 0, 8, 0)
        title_label = QLabel(theme.plain(title) or texts.DIALOG_TITLE)
        title_label.setObjectName("winTitle")
        close_btn = QPushButton(texts.CLOSE_BTN)
        close_btn.setObjectName("closeBtn")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.ensurePolished()
        close_btn.setMinimumHeight(26)
        close_btn.clicked.connect(self.reject)
        hl.addWidget(title_label)
        hl.addStretch(1)
        hl.addWidget(close_btn)
        inner.addWidget(header)

        body = QWidget()
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(22, 18, 22, 18)
        body_lay.setSpacing(18)

        msg_label = QLabel(str(message or ""))
        msg_label.setWordWrap(True)
        msg_label.setTextFormat(Qt.PlainText)
        msg_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        msg_label.setMinimumWidth(400)
        msg_label.setMaximumWidth(400)
        body_lay.addWidget(msg_label)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.addStretch(1)
        self._default_btn = None
        for spec in buttons:
            btn = QPushButton(theme.plain(spec.get("label") or texts.DIALOG_OK))
            if spec.get("primary"):
                btn.setObjectName("primary")
            theme.fit_button(btn)
            btn.setCursor(Qt.PointingHandCursor)
            value = spec.get("value")
            btn.clicked.connect(lambda _=False, v=value: self._choose(v))
            btn_row.addWidget(btn)
            if value == default_value:
                self._default_btn = btn
        body_lay.addLayout(btn_row)
        inner.addWidget(body)

        self.adjustSize()
        if self._default_btn is not None:
            self._default_btn.setDefault(True)
            self._default_btn.setFocus()

    def _choose(self, value):
        self._value = value
        self.accept()

    def value(self):
        return self._value

    def reject(self):
        self._value = None
        super().reject()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        self._center_on_parent()
        QTimer.singleShot(0, lambda: play_entrance(self))

    def _center_on_parent(self):
        parent = self.parentWidget()
        if parent is not None:
            target = parent.window()
            if target is not None:
                frame = self.frameGeometry()
                frame.moveCenter(target.frameGeometry().center())
                self.move(frame.topLeft())
                return
        screen = QApplication.primaryScreen()
        if screen is not None:
            frame = self.frameGeometry()
            frame.moveCenter(screen.availableGeometry().center())
            self.move(frame.topLeft())


def _run(parent, title, message, buttons, default_value=None):
    dlg = ThemedMessageDialog(parent, title, message, buttons, default_value)
    dlg.exec_()
    return dlg.value()


def ask_yes_no(parent, title, message, yes_text=None, no_text=None, default_yes=False):
    """中文二选一确认，返回 True/False。默认焦点在「否」上，防止误触。"""
    buttons = [
        {"label": no_text or texts.DIALOG_NO, "value": False, "primary": False},
        {"label": yes_text or texts.DIALOG_YES, "value": True, "primary": True},
    ]
    return _run(parent, title, message, buttons,
                default_value=True if default_yes else False) is True


def show_info(parent, title, message, button_text=None):
    buttons = [{"label": button_text or texts.DIALOG_OK, "value": True, "primary": True}]
    _run(parent, title, message, buttons, default_value=True)


def show_warning(parent, title, message, button_text=None):
    buttons = [{"label": button_text or texts.DIALOG_OK, "value": True, "primary": True}]
    _run(parent, title, message, buttons, default_value=True)


def choose(parent, title, message, options, default_value=None):
    """自定义多按钮选择。

    options: [(按钮文字, 返回值, 是否主按钮), ...]
    返回选中按钮的返回值；点关闭或 Esc 返回 None。
    """
    buttons = []
    for label, value, primary in options:
        buttons.append({"label": label, "value": value, "primary": bool(primary)})
    return _run(parent, title, message, buttons, default_value=default_value)
