# -*- coding: utf-8 -*-
"""定时提醒：指定日期时间 + 内容，可重复（一次/每天/每周/工作日）。
到点走系统通知；关机或睡眠期间漏掉的，下次启动汇总提醒。"""
import datetime
import random

from PyQt5.QtCore import Qt, QTimer, QDateTime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QComboBox,
    QDateTimeEdit, QListWidget, QListWidgetItem
)

import dialogs
import store
import texts
import theme
from remind_logic import FMT, is_due, next_when, parse_when
from ui import ThemedWindow

REPEAT_MAP = {
    texts.REPEAT_ONCE: "once",
    texts.REPEAT_DAILY: "daily",
    texts.REPEAT_WEEKLY: "weekly",
    texts.REPEAT_WEEKDAY: "weekday",
}


class RemindWindow(ThemedWindow):
    def __init__(self, notifier):
        super().__init__(texts.REMIND_TITLE)
        self.notifier = notifier

        self.items = store.load("reminders.json", [])
        if not isinstance(self.items, list):
            self.items = []

        self._build_body()
        self.setMinimumSize(600, 400)
        self.resize(820, 560)
        self._refresh_list()

        self.check_timer = QTimer(self)
        self.check_timer.timeout.connect(self.tick)
        self.check_timer.start(5000)
        # 启动后 1.2 秒补一次课，把睡觉期间错过的捡出来
        QTimer.singleShot(1200, self.tick)

    # ---------------- 界面 ----------------
    def _build_body(self):
        form = QHBoxLayout()
        form.setSpacing(8)
        self.when_edit = QDateTimeEdit(QDateTime.currentDateTime().addSecs(300))
        self.when_edit.setCalendarPopup(True)
        self.when_edit.setDisplayFormat("yyyy-MM-dd HH:mm")
        theme.fit_input(self.when_edit, min_width=210)

        self.text_edit = QLineEdit()
        self.text_edit.setPlaceholderText(texts.REMIND_TEXT_PLACEHOLDER)
        theme.fit_input(self.text_edit, min_width=240)

        self.repeat_combo = QComboBox()
        self.repeat_combo.addItems(list(REPEAT_MAP.keys()))
        theme.fit_input(self.repeat_combo, min_width=110)

        self.add_btn = QPushButton(texts.BTN_ADD)
        self.add_btn.setObjectName("primary")
        self.add_btn.clicked.connect(lambda *_: self._add())
        theme.fit_button(self.add_btn)

        form.addWidget(self.when_edit, 3)
        form.addWidget(self.text_edit, 4)
        form.addWidget(self.repeat_combo, 2)
        form.addWidget(self.add_btn, 1)
        self.body.addLayout(form)

        self.list_widget = QListWidget()
        self.list_widget.setWordWrap(True)
        self.list_widget.setSpacing(2)
        self.list_widget.setMinimumHeight(120)
        self.body.addWidget(self.list_widget, 1)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.toggle_btn = QPushButton(texts.BTN_TOGGLE)
        self.del_btn = QPushButton(texts.BTN_DELETE)
        self.toggle_btn.clicked.connect(lambda *_: self._toggle())
        self.del_btn.clicked.connect(lambda *_: self._delete())
        theme.fit_button(self.toggle_btn)
        theme.fit_button(self.del_btn)
        btns.addStretch(1)
        btns.addWidget(self.toggle_btn)
        btns.addWidget(self.del_btn)
        self.body.addLayout(btns)

    def _refresh_list(self):
        self.list_widget.clear()
        for r in self.items:
            label = "%s · %s · %s" % (r.get("when", ""), r.get("text", ""),
                                      self._repeat_label(r.get("repeat", "once")))
            if not r.get("enabled", True):
                label += " · " + texts.REMIND_DISABLED_TAG
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, r.get("id"))
            self.list_widget.addItem(item)

    def _repeat_label(self, key):
        for label, k in REPEAT_MAP.items():
            if k == key:
                return label
        return key

    def _selected(self):
        item = self.list_widget.currentItem()
        if item is None:
            return None
        rid = item.data(Qt.UserRole)
        for r in self.items:
            if r.get("id") == rid:
                return r
        return None

    # ---------------- 增删改 ----------------
    def _add(self):
        text = self.text_edit.text().strip()
        if not text:
            self.notifier.pet_say(texts.REMIND_NEED_TEXT)
            return
        when = self.when_edit.dateTime().toString("yyyy-MM-dd HH:mm")
        self.items.append({
            "id": store.new_id(),
            "when": when,
            "text": text,
            "repeat": REPEAT_MAP[self.repeat_combo.currentText()],
            "enabled": True,
        })
        store.save("reminders.json", self.items)
        self.text_edit.clear()
        self._refresh_list()

    def _toggle(self):
        r = self._selected()
        if r is None:
            return
        r["enabled"] = not r.get("enabled", True)
        store.save("reminders.json", self.items)
        self._refresh_list()

    def _delete(self):
        r = self._selected()
        if r is None:
            return
        if not dialogs.ask_yes_no(self, texts.REMIND_TITLE, texts.MEMO_DELETE_CONFIRM):
            return
        self.items.remove(r)
        store.save("reminders.json", self.items)
        self._refresh_list()

    # ---------------- 到点检查 ----------------
    def tick(self):
        now = datetime.datetime.now()
        missed = 0
        changed = False
        for r in list(self.items):
            if not r.get("enabled", True):
                continue
            when = parse_when(r.get("when"))
            if when is None:
                r["enabled"] = False
                changed = True
                continue
            due, late = is_due(when, now)
            if due:
                self.notifier.notify(texts.REMIND_TITLE, r.get("text", ""),
                                     pet_line=random.choice(texts.REMIND_DUE))
            elif late:
                missed += 1
            if due or late:
                nxt = next_when(when, r.get("repeat", "once"), now)
                if nxt is None:
                    r["enabled"] = False
                else:
                    r["when"] = nxt.strftime(FMT)
                changed = True
        if missed:
            msg = texts.REMIND_MISSED.format(n=missed)
            self.notifier.notify(texts.REMIND_TITLE, msg, pet_line=msg)
        if changed:
            store.save("reminders.json", self.items)
            self._refresh_list()

    def closeEvent(self, event):
        self.hide()
        event.ignore()
