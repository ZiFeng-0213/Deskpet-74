# -*- coding: utf-8 -*-
"""消消乐假充值窗口：填金额，由齐斯代付，点付款只扣齐斯账户。"""
import math

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

import account
import texts
import theme
from ui import ThemedWindow


class RechargeWindow(ThemedWindow):
    def __init__(self, say_cb=None):
        super().__init__(texts.RECHARGE_TITLE)
        self._say = say_cb
        self._build()
        self.setMinimumSize(420, 320)
        self.resize(480, 360)
        self._refresh_balance()

    def _build(self):
        self.balance_label = QLabel("")
        self.balance_label.setObjectName("muted")
        self.body.addWidget(self.balance_label)

        self.amount_label = QLabel(texts.RECHARGE_AMOUNT_LABEL)
        self.amount_label.setObjectName("muted")
        self.body.addWidget(self.amount_label)

        self.amount_edit = QLineEdit()
        self.amount_edit.setPlaceholderText(texts.RECHARGE_AMOUNT_PH)
        self.amount_edit.returnPressed.connect(lambda *_: self._pay())
        theme.fit_input(self.amount_edit)
        self.body.addWidget(self.amount_edit)

        self.who_label = QLabel(texts.RECHARGE_WHO_PAYS)
        self.who_label.setObjectName("songTitle")
        self.who_label.setAlignment(Qt.AlignCenter)
        self.body.addWidget(self.who_label)

        self.pay_btn = QPushButton(texts.RECHARGE_PAY)
        self.pay_btn.setObjectName("primary")
        self.pay_btn.clicked.connect(lambda *_: self._pay())
        theme.fit_button(self.pay_btn)
        self.pay_btn.setCursor(Qt.PointingHandCursor)
        self.body.addWidget(self.pay_btn)

        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")
        self.status_label.setWordWrap(True)
        self.body.addWidget(self.status_label)
        self.body.addStretch(1)

    def _refresh_balance(self, state=None):
        if state is None:
            state = account.load_account()
        self.balance_label.setText(
            texts.RECHARGE_BALANCE.format(balance=account.money(state.get("balance", 0.0))))

    def _pay(self):
        raw = self.amount_edit.text().strip().replace("¥", "").replace("￥", "")
        try:
            amount = round(float(raw), 2)
        except (TypeError, ValueError):
            amount = None
        if amount is None or not math.isfinite(amount) or amount <= 0:
            self.status_label.setText(texts.RECHARGE_INVALID)
            return

        state = account.load_account()
        ok, code = account.pay_recharge(state, amount)
        if not ok:
            if code == "no_money":
                self.status_label.setText(texts.RECHARGE_NO_MONEY)
                self._speak(texts.RECHARGE_NO_MONEY_SAY)
            else:
                self.status_label.setText(texts.RECHARGE_INVALID)
            self._refresh_balance(state)
            return

        account.save_state(state)
        self._refresh_balance(state)
        self.status_label.setText(texts.RECHARGE_OK)
        self._speak(texts.RECHARGE_OK_SAY.format(amount=account.money(amount)))
        self.amount_edit.clear()

    def _speak(self, line):
        if self._say is not None and line:
            try:
                self._say(line, 3500)
            except Exception:
                pass

    def showEvent(self, event):
        super().showEvent(event)
        self._refresh_balance()

    def closeEvent(self, event):
        self.hide()
        event.ignore()
