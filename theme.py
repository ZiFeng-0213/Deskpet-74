# -*- coding: utf-8 -*-
"""主题：米白 / 深色两套配色、可调字号与字体。

设置保存在当前账号的 settings.json：
- font_size: 10~24
- theme: "cream"（米白）/ "dark"（深色）
- font_family: 字体家族名（空 = 系统默认）
- font_file: 导入的字体文件路径（可选）
"""
import re

from PyQt5.QtGui import QColor, QFont, QFontDatabase
from PyQt5.QtWidgets import QPushButton

# ---------------- 当前生效的全局颜色（供绘制型控件直接用） ----------------
INK = "#2b1a12"
TEXT = INK
MUTED = "#8a7761"
CREAM = "#fbf5e8"
CREAM_DEEP = "#f1e7d3"
CARD = CREAM
CARD_DEEP = CREAM_DEEP
RED_DEEP = "#4a1013"
RED = "#7c1b22"
RED_HI = "#9c242c"
GOLD = "#c9a227"
GOLD_DIM = "#b08a3a"
GOLD_SOFT = "#e8cd7a"
IVORY = "#fff6e6"
BORDER = GOLD_DIM

# 棋盘 / 气泡用的颜色
BOARD_A = "#fff8ec"
BOARD_B = "#f3e8d4"
BOARD_SEL = "#f3d9a8"
BOARD_LINE = "#d8c49a"
BOARD_OUTER = "#b08a3a"
BOARD_SEL_BORDER = "#7a1a20"
BUBBLE_TOP = "#fbf5e8"
BUBBLE_BOTTOM = "#f1e7d3"
BUBBLE_BORDER = "#b08a3a"
BUBBLE_TEXT = "#2b1a12"

DEFAULT_FONT_SIZE = 18
MIN_FONT_SIZE = 10
MAX_FONT_SIZE = 24
FONT_SIZE = DEFAULT_FONT_SIZE
THEME_NAME = "cream"
FONT_FAMILY = ""
_BASE_APP_FONT = None

PALETTES = {
    "cream": {
        "text": "#2b1a12",
        "muted": "#8a7761",
        "accent": "#7a1a20",
        "owner1": "#9c4a4a",
        "preview": "#9a6a1a",
        "card": "#fbf5e8",
        "card_deep": "#f1e7d3",
        "row_bg": "#fff8ec",
        "row_border": "#d8c49a",
        "input_bg": "#fffaf0",
        "input_focus_bg": "#fffdf7",
        "input_disabled_bg": "#f1e7d3",
        "border": "#b08a3a",
        "border_light": "#d8c9ad",
        "gold": "#c9a227",
        "gold_soft": "#e8cd7a",
        "title": "#e8cd7a",
        "header0": "#5c1218",
        "header1": "#3d0d11",
        "header2": "#2a090c",
        "header_border": "#b08a3a",
        "button_bg": "#fff8ec",
        "button_border": "#b08a3a",
        "button_text": "#3a2416",
        "button_hover_bg": "#f1e2c6",
        "button_pressed_bg": "#e6d5b3",
        "button_disabled_bg": "#efe6d2",
        "button_disabled_border": "#d8c9ad",
        "button_disabled_text": "#a89a86",
        "primary0": "#7c1b22",
        "primary1": "#4a1013",
        "primary_hover0": "#9c242c",
        "primary_hover1": "#5c1218",
        "primary_text": "#fff6e6",
        "primary_disabled_bg": "#d9cdb8",
        "primary_disabled_text": "#9a8d7a",
        "selected_bg": "#7c1b22",
        "selected_border": "#c9a227",
        "selected_text": "#fff3d6",
        "tool_bg": "#fbf5e8",
        "tool_hover": "#f1e2c6",
        "tool_pressed": "#e6d5b3",
        "list_bg": "#fbf5e8",
        "item_text": "#2b1a12",
        "item_hover_bg": "#f1e2c6",
        "item_hover_border": "#c9a227",
        "scroll_bg": "#efe6d2",
        "scroll_handle": "#b08a3a",
        "menu_bg": "#fbf5e8",
        "menu_border": "#b08a3a",
        "menu_text": "#2b1a12",
        "menu_sep": "#d8c9ad",
        "tooltip_bg": "#fbf5e8",
        "tooltip_text": "#2b1a12",
        "msg_bg": "#fbf5e8",
        "msg_text": "#2b1a12",
        "calendar_bg": "#fbf5e8",
        "calendar_view_bg": "#fffaf0",
        "calendar_text": "#2b1a12",
        "textbrowser_bg": "#fbf5e8",
        "textbrowser_border": "#b08a3a",
        "slider_groove": "#e0d3b8",
        "slider_border": "#c9b48a",
        "spin_bg": "#f1e7d3",
        "arrow": "#8a6a2a",
        "selected_card_bg": "#f3d9a8",
        "selected_card_border": "#7a1a20",
        "line_bg": "#fbf5e8",
        "line_highlight": "#f3e6cc",
        "line_highlight_border": "#7a1a20",
        "owner1_border": "#9c4a4a",
        "empty_slot": "#f1e7d3",
        "card_opp": "#efe6d2",
        "hint": "#9a1f26",
        "board_a": "#fff8ec",
        "board_b": "#f3e8d4",
        "board_sel": "#f3d9a8",
        "board_line": "#d8c49a",
        "board_outer": "#b08a3a",
        "board_sel_border": "#7a1a20",
        "bubble_top": "#fbf5e8",
        "bubble_bottom": "#f1e7d3",
        "bubble_border": "#b08a3a",
        "bubble_text": "#2b1a12",
    },
    "dark": {
        "text": "#f3ebdd",
        "muted": "#b6a08a",
        "accent": "#e8cd7a",
        "owner1": "#c98a8a",
        "preview": "#d8a24a",
        "card": "#1b0e0f",
        "card_deep": "#120a0b",
        "row_bg": "#201012",
        "row_border": "#5c3a1c",
        "input_bg": "#120a0b",
        "input_focus_bg": "#170d0e",
        "input_disabled_bg": "#1a1011",
        "border": "#7d6320",
        "border_light": "#45361f",
        "gold": "#c9a227",
        "gold_soft": "#e8cd7a",
        "title": "#e8cd7a",
        "header0": "#5c1218",
        "header1": "#3d0d11",
        "header2": "#2a090c",
        "header_border": "#7d6320",
        "button_bg": "#3a1013",
        "button_border": "#7d6320",
        "button_text": "#f3ebdd",
        "button_hover_bg": "#56161b",
        "button_pressed_bg": "#2e0a0d",
        "button_disabled_bg": "#221012",
        "button_disabled_border": "#45361f",
        "button_disabled_text": "#7a6a5c",
        "primary0": "#7c1b22",
        "primary1": "#4a1013",
        "primary_hover0": "#9c242c",
        "primary_hover1": "#5c1218",
        "primary_text": "#fff6e6",
        "primary_disabled_bg": "#2a1012",
        "primary_disabled_text": "#7a6a5c",
        "selected_bg": "#5c1218",
        "selected_border": "#c9a227",
        "selected_text": "#ffe9b0",
        "tool_bg": "#1b0e0f",
        "tool_hover": "#3d0d11",
        "tool_pressed": "#5c1218",
        "list_bg": "#120a0b",
        "item_text": "#e8dccb",
        "item_hover_bg": "#2a1214",
        "item_hover_border": "#5c3a1c",
        "scroll_bg": "#120a0b",
        "scroll_handle": "#6b4a1e",
        "menu_bg": "#1b0e0f",
        "menu_border": "#c9a227",
        "menu_text": "#f3ebdd",
        "menu_sep": "#7d6320",
        "tooltip_bg": "#1b0e0f",
        "tooltip_text": "#f3ebdd",
        "msg_bg": "#1b0e0f",
        "msg_text": "#f3ebdd",
        "calendar_bg": "#1b0e0f",
        "calendar_view_bg": "#120a0b",
        "calendar_text": "#e8dccb",
        "textbrowser_bg": "#120a0b",
        "textbrowser_border": "#7d6320",
        "slider_groove": "#3a1013",
        "slider_border": "#5c3a1c",
        "spin_bg": "#2a1214",
        "arrow": "#c9a227",
        "selected_card_bg": "#6b1a1f",
        "selected_card_border": "#e8cd7a",
        "line_bg": "#140a0b",
        "line_highlight": "#1c0f10",
        "line_highlight_border": "#e8cd7a",
        "owner1_border": "#8a3a3a",
        "empty_slot": "#120a0b",
        "card_opp": "#221012",
        "hint": "#d8a24a",
        "board_a": "#241012",
        "board_b": "#1b0e0f",
        "board_sel": "#3a1a1c",
        "board_line": "#4a2a22",
        "board_outer": "#b08a3a",
        "board_sel_border": "#e8cd7a",
        "bubble_top": "#241012",
        "bubble_bottom": "#120a0b",
        "bubble_border": "#b08a3a",
        "bubble_text": "#f3ebdd",
    },
}

QSS_TEMPLATE = """
QWidget {
    color: %(text)s;
    font-size: %(base)dpx;
    %(font_css)s
}
QWidget#controlRoot {
    background-color: %(card)s;
}

QFrame#card {
    background-color: %(card)s;
    border: 1px solid %(border)s;
    border-radius: 12px;
}

QFrame#header {
    background-color: %(header1)s;
    border: 0px;
    border-bottom: 1px solid %(header_border)s;
    border-top-left-radius: 11px;
    border-top-right-radius: 11px;
}

QLabel#winTitle {
    color: %(title)s;
    font-size: %(title_size)dpx;
    font-weight: bold;
}

QLabel#muted {
    color: %(muted)s;
}

QLabel#bigTimer {
    color: %(text)s;
    font-size: %(big)dpx;
    font-weight: bold;
}

QLabel#hint {
    color: %(hint)s;
}

QLabel#songTitle {
    color: %(accent)s;
    font-size: %(song)dpx;
    font-weight: bold;
}

QLabel#cardName {
    color: %(text)s;
    font-size: %(card_name)dpx;
}

QLabel#cardPoints {
    color: %(accent)s;
    font-size: %(card_points)dpx;
    font-weight: bold;
}

QLabel#cardPointsPreview {
    color: %(preview)s;
    font-size: %(card_points)dpx;
    font-weight: bold;
}

QLabel#lineScore {
    color: %(muted)s;
    font-size: %(small)dpx;
}

QLabel#boldLabel {
    font-weight: bold;
}

QLabel#accentBold {
    color: %(accent)s;
    font-weight: bold;
}

QLabel#redBold {
    color: %(accent)s;
    font-weight: bold;
}

QLabel#bodyText {
    color: %(text)s;
}

QLabel#owner0 {
    color: %(accent)s;
}

QLabel#owner1 {
    color: %(owner1)s;
}

QLabel#ownerNone {
    color: %(muted)s;
}

QLabel#weatherDay {
    color: %(text)s;
    padding: 2px 0px;
}

QPushButton {
    background-color: %(button_bg)s;
    border: 1px solid %(button_border)s;
    border-radius: 6px;
    color: %(button_text)s;
    padding: 6px 16px;
}
QPushButton:hover {
    background-color: %(button_hover_bg)s;
    border-color: %(gold)s;
}
QPushButton:pressed {
    background-color: %(button_pressed_bg)s;
}
QPushButton:disabled {
    background-color: %(button_disabled_bg)s;
    border-color: %(button_disabled_border)s;
    color: %(button_disabled_text)s;
}

QPushButton#primary {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 %(primary0)s, stop:1 %(primary1)s);
    border: 1px solid %(gold)s;
    color: %(primary_text)s;
    font-weight: bold;
}
QPushButton#primary:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 %(primary_hover0)s, stop:1 %(primary_hover1)s);
}
QPushButton#primary:disabled {
    background: %(primary_disabled_bg)s;
    border-color: %(gold)s;
    color: %(primary_disabled_text)s;
}

QPushButton#closeBtn {
    background: transparent;
    border: 1px solid %(gold)s;
    border-radius: 4px;
    color: %(title)s;
    padding: 2px 10px;
    font-size: 14px;
}
QPushButton#closeBtn:hover {
    background-color: %(selected_bg)s;
    color: %(selected_text)s;
}

QPushButton#mediaBtn {
    padding: 0px;
    font-size: 15px;
    font-family: "Segoe UI Symbol";
}

QPushButton#lockBtn {
    background-color: %(card)s;
    border: 1px solid %(border)s;
    border-radius: 20px;
    padding: 0px;
    font-size: 15px;
}
QPushButton#lockBtn:hover {
    border-color: %(gold)s;
    background-color: %(tool_hover)s;
}

QPushButton#helpBtn {
    background: %(button_bg)s;
    border: 1px solid %(border)s;
    border-radius: 6px;
    color: %(accent)s;
    padding: 4px 10px;
    font-size: %(base)dpx;
    font-weight: bold;
}
QPushButton#helpBtn:hover {
    border-color: %(gold)s;
    background-color: %(button_hover_bg)s;
}

QPushButton#toolBtn {
    background-color: %(card)s;
    border: 1px solid %(border)s;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 14px;
}
QPushButton#toolBtn:hover {
    border: 1px solid %(gold)s;
    background-color: %(tool_hover)s;
}
QPushButton#toolBtn:pressed {
    background-color: %(tool_pressed)s;
}

QPushButton#tabBtn {
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0px;
    color: %(muted)s;
    padding: 6px 16px 5px 16px;
    font-size: %(title_size)dpx;
    font-weight: bold;
}
QPushButton#tabBtn:hover {
    color: %(accent)s;
    background-color: %(tool_hover)s;
}
QPushButton#tabBtn:checked {
    color: %(accent)s;
    border-bottom: 2px solid %(gold)s;
    background-color: transparent;
}

QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDateEdit, QTimeEdit, QDateTimeEdit, QComboBox {
    background-color: %(input_bg)s;
    border: 1px solid %(border)s;
    border-radius: 6px;
    padding: 6px 10px;
    color: %(text)s;
    selection-background-color: %(selected_bg)s;
    selection-color: %(selected_text)s;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
QSpinBox:focus, QDateEdit:focus, QTimeEdit:focus, QDateTimeEdit:focus, QComboBox:focus {
    border: 1px solid %(gold)s;
    background-color: %(input_focus_bg)s;
}
QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled, QSpinBox:disabled,
QDateEdit:disabled, QTimeEdit:disabled, QDateTimeEdit:disabled, QComboBox:disabled {
    color: %(button_disabled_text)s;
    border-color: %(border_light)s;
    background-color: %(input_disabled_bg)s;
}

QPlainTextEdit#codeEdit {
    font-family: "Consolas", "Courier New", monospace;
}

QTextEdit#readerText, QPlainTextEdit#readerText {
    background-color: %(row_bg)s;
    border: 1px solid %(row_border)s;
    border-radius: 8px;
    padding: 0px;
    font-size: %(reader)dpx;
}
QTextEdit#readerText[immersive="true"], QPlainTextEdit#readerText[immersive="true"] {
    font-size: %(reader_big)dpx;
}
QFrame#notesPanel {
    background-color: %(row_bg)s;
    border: 1px solid %(row_border)s;
    border-radius: 8px;
}
QFrame#specimenColumn {
    background-color: %(row_bg)s;
    border: 1px solid %(row_border)s;
    border-radius: 8px;
}
QListWidget#stageList {
    background-color: transparent;
    border: none;
    padding: 0px;
}
QLabel#readStamp {
    color: %(accent)s;
    border: 2px solid %(accent)s;
    border-radius: 4px;
    padding: 2px 8px;
    font-weight: bold;
}

QTextEdit#logView {
    font-size: %(small)dpx;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox::down-arrow {
    width: 0px;
    height: 0px;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid %(arrow)s;
}
QComboBox QAbstractItemView {
    background-color: %(menu_bg)s;
    border: 1px solid %(menu_border)s;
    color: %(menu_text)s;
    selection-background-color: %(selected_bg)s;
    selection-color: %(selected_text)s;
    outline: none;
}

QSpinBox::up-button, QSpinBox::down-button {
    width: 18px;
    background-color: %(spin_bg)s;
    border-left: 1px solid %(border)s;
}
QSpinBox::up-arrow {
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-bottom: 5px solid %(arrow)s;
}
QSpinBox::down-arrow {
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid %(arrow)s;
}

QDateTimeEdit::drop-down, QDateEdit::drop-down, QTimeEdit::drop-down {
    width: 22px;
    border: none;
}
QDateTimeEdit::down-arrow, QDateEdit::down-arrow, QTimeEdit::down-arrow {
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid %(arrow)s;
}

QSlider::groove:horizontal {
    height: 4px;
    background: %(slider_groove)s;
    border: 1px solid %(slider_border)s;
    border-radius: 3px;
}
QSlider::sub-page:horizontal {
    background: %(gold)s;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 12px;
    height: 12px;
    margin: -6px 0;
    background: %(gold_soft)s;
    border: 1px solid %(border)s;
    border-radius: 6px;
}
QSlider::handle:horizontal:hover {
    background: %(primary_text)s;
}

QListWidget {
    background-color: %(list_bg)s;
    border: 1px solid %(border)s;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}
QListWidget::item {
    color: %(item_text)s;
    padding: 8px 10px;
    border: 1px solid transparent;
    border-radius: 6px;
}
QListWidget::item:hover {
    background-color: %(item_hover_bg)s;
    border: 1px solid %(item_hover_border)s;
}
QListWidget::item:selected {
    background-color: %(selected_bg)s;
    border: 1px solid %(selected_border)s;
    color: %(selected_text)s;
}

QCheckBox {
    spacing: 8px;
    color: %(text)s;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid %(border)s;
    border-radius: 3px;
    background-color: %(input_bg)s;
}
QCheckBox::indicator:checked {
    background-color: %(selected_bg)s;
    border: 1px solid %(gold)s;
}

QScrollBar:vertical {
    background: %(scroll_bg)s;
    width: 10px;
    margin: 2px 2px 2px 2px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: %(scroll_handle)s;
    border-radius: 4px;
    min-height: 26px;
}
QScrollBar::handle:vertical:hover {
    background: %(gold)s;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QScrollBar:horizontal {
    background: %(scroll_bg)s;
    height: 10px;
    margin: 2px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: %(scroll_handle)s;
    border-radius: 4px;
    min-width: 26px;
}
QScrollBar::handle:horizontal:hover {
    background: %(gold)s;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

QMenu {
    background-color: %(menu_bg)s;
    border: 1px solid %(menu_border)s;
    padding: 4px;
    color: %(menu_text)s;
}
QMenu::item {
    padding: 7px 22px 7px 16px;
    border-radius: 5px;
}
QMenu::item:selected {
    background-color: %(selected_bg)s;
    color: %(selected_text)s;
}
QMenu::separator {
    height: 1px;
    background: %(menu_sep)s;
    margin: 4px 8px;
}

QToolTip {
    background-color: %(tooltip_bg)s;
    color: %(tooltip_text)s;
    border: 1px solid %(border)s;
    padding: 4px 8px;
}

QMessageBox {
    background-color: %(msg_bg)s;
}
QMessageBox QLabel {
    color: %(msg_text)s;
}

QCalendarWidget QWidget {
    background-color: %(calendar_bg)s;
    color: %(text)s;
}
QCalendarWidget QAbstractItemView:enabled {
    background-color: %(calendar_view_bg)s;
    color: %(calendar_text)s;
    selection-background-color: %(selected_bg)s;
    selection-color: %(selected_text)s;
    outline: none;
}
QCalendarWidget QToolButton {
    color: %(accent)s;
    background-color: transparent;
    border: none;
}
QCalendarWidget QToolButton:hover {
    background-color: %(tool_hover)s;
    border-radius: 4px;
}
QCalendarWidget QMenu {
    background-color: %(menu_bg)s;
}

QTextBrowser {
    background-color: %(textbrowser_bg)s;
    border: 1px solid %(textbrowser_border)s;
    border-radius: 8px;
    padding: 10px;
    color: %(text)s;
    font-size: %(html)dpx;
}

QFrame#userBubble {
    background-color: %(selected_bg)s;
    border: 1px solid %(selected_border)s;
    border-radius: 10px;
}
QLabel#userBubbleText {
    color: %(selected_text)s;
    background: transparent;
}
QFrame#aiBubble {
    background-color: %(row_bg)s;
    border: 1px solid %(row_border)s;
    border-radius: 10px;
}
QLabel#aiBubbleText {
    color: %(text)s;
    background: transparent;
}

QFrame#qiRecordCard, QFrame#shopRow {
    background-color: %(row_bg)s;
    border: 1px solid %(row_border)s;
    border-radius: 6px;
}

QFrame#cardTile {
    background-color: %(row_bg)s;
    border: 1px solid %(border)s;
    border-radius: 8px;
}
QFrame#cardTile[state="opp"] {
    background-color: %(card_opp)s;
    border-color: %(border)s;
}
QFrame#cardTile[state="selected"] {
    background-color: %(selected_card_bg)s;
    border-color: %(selected_card_border)s;
}

QFrame#lineCol {
    background-color: %(line_bg)s;
    border: 1px solid %(border)s;
    border-radius: 10px;
}
QFrame#lineCol[owner="1"] {
    border-color: %(owner1_border)s;
}
QFrame#lineCol[highlight="true"] {
    background-color: %(line_highlight)s;
    border-color: %(line_highlight_border)s;
}

QFrame#emptySlot {
    background-color: %(empty_slot)s;
    border: 1px dashed %(border)s;
    border-radius: 8px;
}
"""

QSS = ""
EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2300-\u23FF\u25A0-\u25FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]")


def plain(text):
    """去掉字符串里的 emoji / 装饰性符号，用来给标题、按钮显示。"""
    if not text:
        return text or ""
    return EMOJI_RE.sub("", str(text)).strip()


def _apply_palette(name):
    global INK, TEXT, MUTED, CREAM, CREAM_DEEP, CARD, CARD_DEEP, BORDER, GOLD_DIM
    global GOLD_SOFT, BOARD_A, BOARD_B, BOARD_SEL, BOARD_LINE, BOARD_OUTER, BOARD_SEL_BORDER
    global BUBBLE_TOP, BUBBLE_BOTTOM, BUBBLE_BORDER, BUBBLE_TEXT
    p = PALETTES.get(name, PALETTES["cream"])
    INK = p["text"]
    TEXT = p["text"]
    MUTED = p["muted"]
    CREAM = p["card"]
    CREAM_DEEP = p["card_deep"]
    CARD = p["card"]
    CARD_DEEP = p["card_deep"]
    BORDER = p["border"]
    GOLD_DIM = p["border"]
    GOLD_SOFT = p["gold_soft"]
    BOARD_A = p["board_a"]
    BOARD_B = p["board_b"]
    BOARD_SEL = p["board_sel"]
    BOARD_LINE = p["board_line"]
    BOARD_OUTER = p["board_outer"]
    BOARD_SEL_BORDER = p["board_sel_border"]
    BUBBLE_TOP = p["bubble_top"]
    BUBBLE_BOTTOM = p["bubble_bottom"]
    BUBBLE_BORDER = p["bubble_border"]
    BUBBLE_TEXT = p["bubble_text"]


def build_qss(font_size=FONT_SIZE, theme_name="cream", font_family=""):
    name = theme_name if theme_name in PALETTES else "cream"
    p = dict(PALETTES[name])
    base = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, int(font_size)))
    family = (font_family or "").strip().replace('"', "").replace("'", "")
    font_css = ('font-family: "%s";' % family) if family else ""
    values = dict(p)
    values.update({
        "base": base,
        "title_size": max(12, base + 1),
        "big": int(round(base * 40.0 / 13.0)),
        "song": base + 2,
        "card_name": max(10, min(16, base - 1)),
        "card_points": max(16, min(26, base + 7)),
        "small": max(10, base - 2),
        "html": max(11, base - 1),
        "reader": min(MAX_FONT_SIZE, base + 1),
        "reader_big": min(MAX_FONT_SIZE, base + 3),
        "font_css": font_css,
    })
    return QSS_TEMPLATE % values


def _apply_fit(btn, extra=0):
    btn.ensurePolished()
    fm = btn.fontMetrics()
    text = btn.text() or " "
    width = fm.boundingRect(text).width() + 40 + extra
    height = max(34, fm.height() + 18)
    btn.setMinimumWidth(max(72, width))
    btn.setMinimumHeight(height)


def refresh_fits(app):
    """字号变了以后，重新量一遍所有按钮，免得文字被截。"""
    for w in app.allWidgets():
        if isinstance(w, QPushButton):
            extra = w.property("fit_extra")
            if extra is not None:
                w.ensurePolished()
                _apply_fit(w, int(extra))


def _load_settings():
    try:
        import store
        data = store.load("settings.json", {})
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def apply(app, font_size=None, theme_name=None, font_family=None):
    """给整个程序套上样式表。参数为 None 时读当前账号的设置。"""
    global FONT_SIZE, THEME_NAME, FONT_FAMILY, QSS, _BASE_APP_FONT
    if _BASE_APP_FONT is None:
        _BASE_APP_FONT = QFont(app.font())
    settings = _load_settings()

    if font_size is None:
        try:
            font_size = int(settings.get("font_size", DEFAULT_FONT_SIZE))
        except (TypeError, ValueError):
            font_size = DEFAULT_FONT_SIZE
    FONT_SIZE = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, int(font_size)))

    if theme_name is None:
        theme_name = settings.get("theme", "cream")
    THEME_NAME = theme_name if theme_name in PALETTES else "cream"

    if font_family is None:
        font_family = settings.get("font_family", "")
    FONT_FAMILY = str(font_family or "").strip()

    font_file = str(settings.get("font_file") or "").strip()
    if font_file:
        try:
            import os
            if os.path.exists(font_file):
                QFontDatabase.addApplicationFont(font_file)
        except Exception:
            pass

    if FONT_FAMILY:
        try:
            f = QFont(FONT_FAMILY)
            f.setPointSize(10)
            app.setFont(f)
        except Exception:
            pass
    elif _BASE_APP_FONT is not None:
        try:
            app.setFont(QFont(_BASE_APP_FONT))
        except Exception:
            pass

    _apply_palette(THEME_NAME)
    QSS = build_qss(FONT_SIZE, THEME_NAME, FONT_FAMILY)
    app.setStyleSheet(QSS)
    app.processEvents()
    refresh_fits(app)


def set_font_size(app, font_size):
    apply(app, font_size=font_size)


def fit_button(btn, extra=0):
    """按字体实际宽度给按钮留够空间，避免文字被截。"""
    btn.setProperty("fit_extra", int(extra))
    _apply_fit(btn, extra)


def fit_input(widget, min_width=0, min_height=36):
    """输入类组件的最小高度，保证内边距 + 文字不被压扁。"""
    widget.setMinimumHeight(min_height)
    if min_width:
        widget.setMinimumWidth(min_width)


def color(hex_str, alpha=None):
    c = QColor(hex_str)
    if alpha is not None:
        c.setAlpha(alpha)
    return c
