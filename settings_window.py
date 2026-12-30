# -*- coding: utf-8 -*-
"""设置窗口：界面字号（立即生效并保存）。"""
from PyQt5.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout
)

import store
import texts
import theme
from ui import ThemedWindow


class SettingsWindow(ThemedWindow):
    def __init__(self):
        super().__init__(texts.SETTINGS_TITLE)
        self._build()
        self.setMinimumSize(460, 260)
        self.resize(560, 320)

    def _build(self):
        self.body.addWidget(self._label(texts.SETTINGS_FONT))

        row = QHBoxLayout()
        row.setSpacing(10)
        self.font_spin = QSpinBox()
        self.font_spin.setRange(theme.MIN_FONT_SIZE, theme.MAX_FONT_SIZE)
        self.font_spin.setValue(theme.FONT_SIZE)
        self.font_spin.setSuffix(" px")
        theme.fit_input(self.font_spin, min_width=110)

        self.reset_btn = QPushButton(texts.SETTINGS_RESET)
        theme.fit_button(self.reset_btn)
        self.reset_btn.clicked.connect(lambda *_: self.font_spin.setValue(theme.DEFAULT_FONT_SIZE))

        row.addWidget(self.font_spin)
        row.addWidget(self.reset_btn)
        row.addStretch(1)
        self.body.addLayout(row)

        hint = QLabel(texts.SETTINGS_FONT_HINT)
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        self.body.addWidget(hint)

        self.preview = QLabel(texts.SETTINGS_PREVIEW)
        self.preview.setWordWrap(True)
        self.preview.setObjectName("bodyText")
        self.body.addWidget(self.preview)
        self.body.addStretch(1)

        self.font_spin.valueChanged.connect(self._on_font_changed)

    def _label(self, text):
        label = QLabel(text)
        label.setObjectName("muted")
        return label

    def _on_font_changed(self, value):
        self._save(int(value))
        app = QApplication.instance()
        if app is not None:
            theme.apply(app, font_size=int(value))

    def _save(self, value):
        data = store.load("settings.json", {})
        if not isinstance(data, dict):
            data = {}
        data["font_size"] = value
        try:
            store.save("settings.json", data)
        except OSError:
            pass

    def showEvent(self, event):
        super().showEvent(event)
        self.font_spin.blockSignals(True)
        self.font_spin.setValue(theme.FONT_SIZE)
        self.font_spin.blockSignals(False)

    def closeEvent(self, event):
        self.hide()
        event.ignore()
