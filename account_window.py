# -*- coding: utf-8 -*-
"""齐斯账户窗口：余额、今日收支、工作进度、最近流水。"""
import datetime

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget

import account
import texts
import theme
from ui import ThemedWindow


class AccountWindow(ThemedWindow):
    def __init__(self):
        super().__init__(texts.ACCOUNT_TITLE)
        self._build()
        self.setMinimumSize(460, 420)
        self.resize(580, 540)
        self.refresh()

    def _build(self):
        self.balance_label = QLabel("")
        self.balance_label.setObjectName("bigTimer")
        self.balance_label.setAlignment(Qt.AlignCenter)
        self.body.addWidget(self.balance_label)

        self.today_label = QLabel("")
        self.today_label.setAlignment(Qt.AlignCenter)
        self.body.addWidget(self.today_label)

        self.info_label = QLabel("")
        self.info_label.setObjectName("muted")
        self.info_label.setWordWrap(True)
        self.body.addWidget(self.info_label)

        self.work_label = QLabel("")
        self.work_label.setObjectName("muted")
        self.work_label.setWordWrap(True)
        self.body.addWidget(self.work_label)

        head = QHBoxLayout()
        head.setSpacing(8)
        self.record_head = QLabel(texts.ACCOUNT_RECORD_TITLE)
        self.record_head.setObjectName("songTitle")
        self.refresh_btn = QPushButton(texts.ACCOUNT_REFRESH)
        theme.fit_button(self.refresh_btn)
        self.refresh_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_btn.clicked.connect(lambda *_: self.refresh())
        head.addWidget(self.record_head)
        head.addStretch(1)
        head.addWidget(self.refresh_btn)
        self.body.addLayout(head)

        self.tx_list = QListWidget()
        self.tx_list.setWordWrap(True)
        self.tx_list.setSpacing(2)
        self.body.addWidget(self.tx_list, 1)

    def refresh(self):
        state = account.load_account()
        self.balance_label.setText(
            texts.ACCOUNT_BALANCE.format(balance=account.money(state.get("balance", 0.0))))
        income, spent = account.today_summary(state)
        self.today_label.setText(texts.ACCOUNT_TODAY.format(
            income=account.money(income), spend=account.money(spent)))
        self.info_label.setText(texts.ACCOUNT_INFO.format(
            base=account.money(account.DAILY_BASE),
            hourly=account.money(account.HOURLY_WAGE)))
        minutes = int(float(state.get("work_seconds", 0.0)) // 60)
        self.work_label.setText(texts.ACCOUNT_WORK.format(
            minutes=minutes, hourly=account.money(account.HOURLY_WAGE)))

        self.tx_list.clear()
        txs = list(reversed(state.get("transactions", [])))
        if not txs:
            self.tx_list.addItem(texts.ACCOUNT_EMPTY)
            return
        for tx in txs:
            try:
                when = datetime.datetime.fromtimestamp(float(tx.get("ts", 0))).strftime("%m-%d %H:%M")
            except (TypeError, ValueError, OSError):
                when = "--"
            amt = float(tx.get("amount", 0) or 0)
            sign = "+" if amt >= 0 else "-"
            self.tx_list.addItem("%s  %s  %s%s" % (
                when, tx.get("note", ""), sign, account.money(abs(amt))))

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def closeEvent(self, event):
        self.hide()
        event.ignore()
