# -*- coding: utf-8 -*-
"""内置说明窗口：点「?」打开的小手册，内容全部来自 texts.HELP_SECTIONS。"""
from PyQt5.QtWidgets import QTextBrowser

import texts
import theme
from ui import ThemedWindow


def _build_html():
    parts = []
    intro = getattr(texts, "HELP_INTRO", "")
    if intro:
        parts.append('<p style="color:%s; margin:0 0 8px 0;">%s</p>' % (theme.MUTED, intro))
    for title, items in getattr(texts, "HELP_SECTIONS", []):
        parts.append('<h3 style="color:%s; margin:11px 0 4px 0;">%s</h3>'
                     % (theme.BOARD_SEL_BORDER if theme.THEME_NAME == "cream" else theme.GOLD_SOFT, title))
        parts.append('<ul style="margin:0 0 2px 18px;">')
        for item in items:
            parts.append('<li style="color:%s; margin:2px 0;">%s</li>' % (theme.INK, item))
        parts.append('</ul>')
    return "".join(parts)


class HelpWindow(ThemedWindow):
    def __init__(self):
        super().__init__(texts.HELP_TITLE)
        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(False)
        self.browser.setHtml(_build_html())
        self._theme = theme.THEME_NAME
        self.body.addWidget(self.browser, 1)
        self.setMinimumSize(420, 360)
        self.resize(650, 690)

    def showEvent(self, event):
        if getattr(self, "_theme", None) != theme.THEME_NAME:
            self.browser.setHtml(_build_html())
            self._theme = theme.THEME_NAME
        super().showEvent(event)
