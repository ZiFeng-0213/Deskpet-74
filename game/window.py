# -*- coding: utf-8 -*-
"""对局界面：三条战线 + 手牌 + 战报。点手牌，再点战线就出牌。"""
import random

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QTextEdit,
    QVBoxLayout, QWidget
)

import dialogs
import store
import texts
import theme
from ui import ThemedWindow

from . import ai
from . import cards as card_data
from .engine import Game
from .help import HelpWindow

CARD_W = 84
CARD_H = 104


def card_text(card):
    defn = card_data.BY_NAME.get(card["key"])
    return defn["text"] if defn else ""


class CardTile(QFrame):
    """一张牌的小卡片。"""

    def __init__(self, card, mine, selected=False, on_click=None, parent=None,
                 display_points=None, preview=False):
        super().__init__(parent)
        self.setFixedSize(CARD_W, CARD_H)
        self.setObjectName("cardTile")
        self.setCursor(Qt.PointingHandCursor)
        self._on_click = on_click

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 6)
        lay.setSpacing(2)
        name = QLabel(card["key"])
        name.setWordWrap(True)
        name.setAlignment(Qt.AlignCenter)
        name.setObjectName("cardName")
        value = card["points"] if display_points is None else display_points
        pts_text = "%+d" % value + (" ◆" if card.get("immune") else "")
        if preview:
            pts_text += " *"
        pts = QLabel(pts_text)
        pts.setAlignment(Qt.AlignCenter)
        pts.setObjectName("cardPointsPreview" if preview else "cardPoints")
        lay.addWidget(name, 1)
        lay.addWidget(pts)

        tip = "%s · %+d 点\n%s" % (card["key"], card["points"], card_text(card))
        if preview:
            tip += "\n手牌预览：打出时按弃牌堆总点数的一半结算，当前 +%d。" % value
        self.setToolTip(tip)
        self._paint(mine, selected)

    def _paint(self, mine, selected):
        state = "selected" if selected else ("mine" if mine else "opp")
        self.setProperty("state", state)
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event):
        if self._on_click is not None and event.button() == Qt.LeftButton:
            self._on_click()
            event.accept()
            return
        event.ignore()


class LineColumn(QFrame):
    """一条战线：标题 + 三个位置。"""

    def __init__(self, index, on_click, parent=None):
        super().__init__(parent)
        self.setObjectName("lineCol")
        self.index = index
        self._on_click = on_click

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        head = QHBoxLayout()
        self.title = QLabel(texts.GAME_LINE_NAMES[index])
        self.title.setObjectName("redBold")
        self.owner = QLabel(texts.GAME_OWNER_NONE)
        self.owner.setObjectName("ownerNone")
        head.addWidget(self.title)
        head.addStretch(1)
        head.addWidget(self.owner)
        root.addLayout(head)

        self.score = QLabel("")
        self.score.setObjectName("lineScore")
        root.addWidget(self.score)

        self.slots = QVBoxLayout()
        self.slots.setSpacing(8)
        self.slots.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        root.addLayout(self.slots)
        root.addStretch(1)

        self._paint(None)

    def _paint(self, owner, highlight=False):
        self.setProperty("owner", "0" if owner == 0 else ("1" if owner == 1 else "none"))
        self.setProperty("highlight", bool(highlight))
        self.style().unpolish(self)
        self.style().polish(self)

    def render(self, line, highlight=False):
        owner = line.get("owner")
        self._paint(owner, highlight)
        if owner == 0:
            self.owner.setText(texts.GAME_OWNER_ME)
            owner_name = "owner0"
        elif owner == 1:
            self.owner.setText(texts.GAME_OWNER_OPP)
            owner_name = "owner1"
        else:
            self.owner.setText(texts.GAME_OWNER_NONE)
            owner_name = "ownerNone"
        if self.owner.objectName() != owner_name:
            self.owner.setObjectName(owner_name)
            self.owner.style().unpolish(self.owner)
            self.owner.style().polish(self.owner)

        s0 = sum(c["points"] for c in line["cards"] if c["owner"] == 0)
        s1 = sum(c["points"] for c in line["cards"] if c["owner"] == 1)
        self.score.setText(texts.GAME_LINE_SCORE.format(a="%+d" % s0, b="%+d" % s1)
                           if line["cards"] else "")
        if line["owner"] == 1:
            self.setToolTip(texts.GAME_LINE_LOCKED)
        elif highlight:
            self.setToolTip(texts.GAME_LINE_PICK)
        else:
            self.setToolTip("")

        while self.slots.count():
            item = self.slots.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

        for card in line["cards"]:
            self.slots.addWidget(CardTile(card, card.get("owner") == 0))
        for _ in range(max(0, 3 - len(line["cards"]))):
            slot = QFrame()
            slot.setFixedSize(CARD_W, CARD_H)
            slot.setObjectName("emptySlot")
            self.slots.addWidget(slot)

    def mousePressEvent(self, event):
        if self._on_click is not None and event.button() == Qt.LeftButton:
            self._on_click(self.index)
        event.accept()


class GameWindow(ThemedWindow):
    def __init__(self, notifier):
        super().__init__(texts.GAME_TITLE)
        self.notifier = notifier
        self.rng = random.Random()
        self.game = None
        self.selected = None
        self._busy = False
        self._result_shown = False
        self.help_window = None

        self._build_body()

        self.columns = []
        for i in range(3):
            col = LineColumn(i, self._on_line_click)
            self.columns.append(col)
            self._lines_row.addWidget(col, 1)

        self.setMinimumSize(760, 560)
        self.resize(1000, 760)
        self._load_or_new()

    # ---------------- 界面 ----------------
    def _build_body(self):
        top = QHBoxLayout()
        top.setSpacing(12)
        self.deck_label = QLabel()
        self.deck_label.setObjectName("muted")
        self.opp_label = QLabel()
        self.opp_label.setObjectName("muted")
        self.turn_label = QLabel()
        self.turn_label.setObjectName("redBold")
        self.new_btn = QPushButton(texts.GAME_NEW)
        self.new_btn.clicked.connect(lambda *_: self._new_game())
        theme.fit_button(self.new_btn)
        self.help_btn = QPushButton(texts.GAME_HELP_BTN)
        self.help_btn.setObjectName("helpBtn")
        theme.fit_button(self.help_btn)
        self.help_btn.setToolTip(theme.plain(texts.HELP_TITLE))
        self.help_btn.setCursor(Qt.PointingHandCursor)
        self.help_btn.clicked.connect(lambda *_: self._open_help())
        self.resign_btn = QPushButton(texts.GAME_RESIGN)
        self.resign_btn.clicked.connect(lambda *_: self._resign())
        theme.fit_button(self.resign_btn)
        top.addWidget(self.deck_label)
        top.addWidget(self.opp_label)
        top.addStretch(1)
        top.addWidget(self.turn_label)
        top.addWidget(self.help_btn)
        top.addWidget(self.resign_btn)
        top.addWidget(self.new_btn)
        self.body.addLayout(top)

        self._lines_row = QHBoxLayout()
        self._lines_row.setSpacing(12)
        self.body.addLayout(self._lines_row, 1)

        hand_head = QLabel(texts.GAME_MY_HAND)
        hand_head.setObjectName("redBold")
        self.body.addWidget(hand_head)

        self.hand_row = QHBoxLayout()
        self.hand_row.setSpacing(8)
        self.body.addLayout(self.hand_row)

        log_head = QLabel(texts.GAME_LOG_TITLE)
        log_head.setObjectName("muted")
        self.body.addWidget(log_head)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFixedHeight(90)
        self.log_view.setObjectName("logView")
        self.body.addWidget(self.log_view)

    # ---------------- 开局 / 读档 ----------------
    def _load_or_new(self):
        saved = store.load("game.json", None)
        ok = (isinstance(saved, dict) and isinstance(saved.get("lines"), list)
              and len(saved["lines"]) == 3 and isinstance(saved.get("hands"), list)
              and len(saved["hands"]) == 2 and not saved.get("over"))
        if ok:
            self.game = Game()
            self.game.state = saved
            self.notifier.pet_say(texts.GAME_RESUME, 3000)
            self._render()
        else:
            self._start_new()

    def _start_new(self):
        self.game = Game()
        self.selected = None
        self._busy = False
        self._result_shown = False
        self._save()
        self.notifier.pet_say(random.choice(texts.GAME_START))
        self._render()

    def _new_game(self):
        if self._busy:
            return
        if not self.game.state["over"]:
            if not dialogs.ask_yes_no(self, texts.GAME_TITLE, texts.GAME_CONFIRM_NEW):
                return
        self._start_new()

    def _open_help(self):
        if self.help_window is None:
            self.help_window = HelpWindow()
        self.help_window.show()
        self.help_window.raise_()
        self.help_window.activateWindow()

    def _resign(self):
        if self._busy or self.game.state["over"]:
            return
        if not dialogs.ask_yes_no(self, texts.GAME_TITLE, texts.GAME_CONFIRM_RESIGN):
            return
        self.game.resign(0)
        self._save()
        self._render()
        self._finish()

    def _save(self):
        try:
            store.save("game.json", self.game.state)
        except OSError:
            pass

    # ---------------- 出牌 ----------------
    def _on_card_click(self, index):
        if self._busy or self.game.state["over"]:
            return
        if self.game.state["turn"] != 0:
            return
        self.selected = None if self.selected == index else index
        self._render()

    def _on_line_click(self, line_index):
        if self._busy or self.selected is None or self.game.state["over"]:
            return
        if self.game.state["turn"] != 0:
            return
        if line_index not in self.game.legal_lines(0):
            return
        card = self.game.hand(0)[self.selected]
        choice = "place"
        if card["effect"] == "explode":
            choice = self._ask_explode(card)
            if choice is None:
                return
        self._play(0, self.selected, line_index, choice)

    def _ask_explode(self, card):
        return dialogs.choose(
            self, texts.GAME_TITLE, "【%s】要自爆吗？" % card["key"],
            [
                (texts.GAME_PLACE, "place", True),
                (texts.GAME_EXPLODE, "explode", False),
                (texts.GAME_CANCEL, None, False),
            ],
            default_value=None,
        )

    def _play(self, p, hand_index, line_index, choice):
        try:
            self.game.play(p, hand_index, line_index, choice)
        except (RuntimeError, ValueError, IndexError):
            return
        self.selected = None
        self._save()
        self._render()
        if self.game.state["over"]:
            self._finish()
            return
        if self.game.state["turn"] == 1:
            self._busy = True
            self._render()
            QTimer.singleShot(450, self._ai_move)

    def _ai_move(self):
        if self.game.state["over"]:
            self._busy = False
            self._render()
            return
        if self.game.state["turn"] != 1:
            self._busy = False
            self._render()
            return
        move = ai.choose(self.game, 1, self.rng)
        if move is None:
            self._busy = False
            self._render()
            return
        self.game.play(1, *move)
        self._save()
        self._render()
        if self.game.state["over"]:
            self._busy = False
            self._finish()
            return
        if self.game.state["turn"] == 1:
            QTimer.singleShot(450, self._ai_move)
        else:
            self._busy = False
            self._render()

    # ---------------- 结算 ----------------
    def _finish(self):
        if self._result_shown:
            return
        self._result_shown = True
        winner = self.game.state["winner"]
        if winner == 0:
            text, lines = texts.GAME_RESULT_WIN, texts.GAME_WIN
        elif winner == 1:
            text, lines = texts.GAME_RESULT_LOSE, texts.GAME_LOSE
        else:
            text, lines = texts.GAME_RESULT_DRAW, texts.GAME_DRAW
        self.notifier.pet_say(random.choice(lines))
        dialogs.show_info(self, texts.GAME_TITLE, text)
        self._render()

    # ---------------- 渲染 ----------------
    def _render(self):
        st = self.game.state
        self.deck_label.setText(texts.GAME_DECK.format(n=len(st["deck"])))
        self.opp_label.setText(texts.GAME_OPP_HAND.format(n=len(st["hands"][1])))
        if st["over"]:
            self.turn_label.setText("")
        elif st["turn"] == 0:
            self.turn_label.setText(texts.GAME_TURN_ME)
        else:
            self.turn_label.setText(texts.GAME_TURN_OPP)

        legal = set()
        if self.selected is not None and st["turn"] == 0 and not st["over"]:
            legal = set(self.game.legal_lines(0))
        for i, col in enumerate(self.columns):
            col.render(st["lines"][i], i in legal)

        while self.hand_row.count():
            item = self.hand_row.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        discard_total = sum(c["points"] for c in st["discard"])
        for idx, card in enumerate(st["hands"][0]):
            kwargs = {}
            if card["effect"] == "scholar":
                kwargs = {"display_points": discard_total // 2, "preview": True}
            tile = CardTile(card, True, self.selected == idx,
                            on_click=lambda i=idx: self._on_card_click(i), **kwargs)
            self.hand_row.addWidget(tile)
        self.hand_row.addStretch(1)

        reveal = st["pending"].get("reveal")
        if reveal and reveal.get("by") == 0 and self.isVisible():
            st["pending"]["reveal"] = None
            self._save()
            names = reveal.get("names", "")
            QTimer.singleShot(0, lambda: dialogs.show_info(
                self, texts.GAME_TITLE, texts.GAME_REVEAL.format(names=names)))
        elif reveal:
            # 对手打出的编剧，对玩家没有意义，直接清掉
            st["pending"]["reveal"] = None

        self.log_view.setPlainText("\n".join(st["log"][-60:]))
        sb = self.log_view.verticalScrollBar()
        sb.setValue(sb.maximum())

    def closeEvent(self, event):
        self._save()
        self.hide()
        event.ignore()
