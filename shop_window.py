# -*- coding: utf-8 -*-
"""楼下超市：用齐斯账户里的钱买东西，买食物当场吃掉，买完齐斯会说话。"""
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
)

import account
import texts
import theme
from ui import ThemedWindow

ITEM_TEXT = {
    "egg_pancake": ("SHOP_ITEM_EGG", "SHOP_ITEM_EGG_DESC", "SHOP_SAY_EGG"),
    "instant_noodle": ("SHOP_ITEM_NOODLE", "SHOP_ITEM_NOODLE_DESC", "SHOP_SAY_NOODLE"),
    "chocolate": ("SHOP_ITEM_CHOCOLATE", "SHOP_ITEM_CHOCOLATE_DESC", "SHOP_SAY_CHOCOLATE"),
    "cake": ("SHOP_ITEM_CAKE", "SHOP_ITEM_CAKE_DESC", "SHOP_SAY_CAKE"),
    "rose": ("SHOP_ITEM_ROSE", "SHOP_ITEM_ROSE_DESC", "SHOP_SAY_ROSE"),
}


class ShopWindow(ThemedWindow):
    def __init__(self, say_cb=None):
        super().__init__(texts.SHOP_TITLE)
        self._say = say_cb
        self.names = {}
        self.buttons = {}
        self._build()
        self.setMinimumSize(520, 480)
        self.resize(620, 560)
        self._timer = QTimer(self)
        self._timer.setInterval(30000)
        self._timer.timeout.connect(self._refresh)
        self._refresh()

    def _build(self):
        self.balance_label = QLabel("")
        self.balance_label.setObjectName("songTitle")
        self.body.addWidget(self.balance_label)

        self.info_label = QLabel(texts.SHOP_INFO)
        self.info_label.setObjectName("muted")
        self.info_label.setWordWrap(True)
        self.body.addWidget(self.info_label)

        for key in account.ITEM_ORDER:
            name_key, desc_key, say_key = ITEM_TEXT[key]
            name = getattr(texts, name_key)
            desc = getattr(texts, desc_key)
            self.names[key] = name

            row = QFrame()
            row.setObjectName("shopRow")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(12, 8, 10, 8)
            rl.setSpacing(10)

            left = QVBoxLayout()
            left.setSpacing(2)
            name_label = QLabel(name)
            name_label.setObjectName("boldLabel")
            desc_label = QLabel(desc)
            desc_label.setObjectName("muted")
            desc_label.setWordWrap(True)
            left.addWidget(name_label)
            left.addWidget(desc_label)
            rl.addLayout(left, 1)

            price = QLabel(account.money(account.PRICES[key]))
            price.setObjectName("accentBold")
            rl.addWidget(price)

            btn = QPushButton(texts.SHOP_BUY)
            btn.setObjectName("primary" if key == "egg_pancake" else "")
            theme.fit_button(btn)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, k=key: self._buy(k))
            rl.addWidget(btn)
            self.buttons[key] = btn
            self.body.addWidget(row)

        self.body.addStretch(1)
        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")
        self.status_label.setWordWrap(True)
        self.body.addWidget(self.status_label)

    def _refresh(self):
        state = account.load_account()
        self.balance_label.setText(
            texts.SHOP_BALANCE.format(balance=account.money(state.get("balance", 0.0))))
        egg_ok = account.egg_available()
        if "egg_pancake" in self.buttons:
            self.buttons["egg_pancake"].setEnabled(egg_ok)
            self.buttons["egg_pancake"].setToolTip(
                "" if egg_ok else texts.SHOP_EGG_LIMIT)

    def _buy(self, key):
        state = account.load_account()
        name = self.names.get(key, key)
        ok, code = account.buy_item(state, key, name)
        if ok:
            account.save_state(state)
            self._refresh()
            self.status_label.setText(texts.SHOP_BOUGHT.format(item=name))
            self._speak(key)
            return
        if code == "egg_closed":
            self.status_label.setText(texts.SHOP_EGG_CLOSED)
            self._speak_text(texts.SHOP_SAY_EGG_CLOSED)
        elif code == "no_money":
            self.status_label.setText(texts.SHOP_NO_MONEY)
            self._speak_text(texts.SHOP_SAY_NO_MONEY)
        else:
            self.status_label.setText(texts.SHOP_NO_MONEY)
        self._refresh()

    def _speak(self, key):
        if key in ITEM_TEXT:
            self._speak_text(getattr(texts, ITEM_TEXT[key][2]))

    def _speak_text(self, line):
        if self._say is not None and line:
            try:
                self._say(line, 3500)
            except Exception:
                pass

    def showEvent(self, event):
        super().showEvent(event)
        self._refresh()
        self._timer.start()

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def closeEvent(self, event):
        self.hide()
        event.ignore()
