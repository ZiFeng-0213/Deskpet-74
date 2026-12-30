# -*- coding: utf-8 -*-
"""齐斯的工作室：订单页与已完成页。

订单页里可以假装客户下单：填写客户、工作内容、要求和所需时间，自定义工钱（有上限）。
下单后齐斯开始制作，订单结束后自动结算工钱并收进「已完成」。
"""
import datetime
import time

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QPlainTextEdit, QPushButton, QSpinBox, QStackedWidget,
    QVBoxLayout, QWidget
)

import account
import studio
import texts
import theme
from ui import ThemedWindow


class StudioWindow(ThemedWindow):
    def __init__(self, say_cb=None, on_started=None, parent=None):
        super().__init__(texts.STUDIO_TITLE, parent)
        self.say_cb = say_cb
        self.on_started = on_started
        self._last_active_id = None
        self._last_cap = None

        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._tick)

        self.setMinimumSize(900, 640)
        self.resize(1060, 740)
        self._build()
        self.refresh()

    # ---------------- 界面 ----------------
    def _build(self):
        root = self.body

        subtitle = QLabel(texts.STUDIO_SUBTITLE)
        subtitle.setObjectName("muted")
        subtitle.setWordWrap(True)
        root.addWidget(subtitle)

        columns = QHBoxLayout()
        columns.setSpacing(14)
        self.nav = QListWidget()
        self.nav.setMinimumWidth(140)
        self.nav.setSpacing(2)
        self.nav.addItem(texts.STUDIO_TAB_ORDERS)
        self.nav.addItem(texts.STUDIO_TAB_DONE)
        self.nav.currentRowChanged.connect(self._on_nav)
        columns.addWidget(self.nav)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_orders_page())
        self.stack.addWidget(self._build_done_page())
        columns.addWidget(self.stack, 1)
        root.addLayout(columns, 1)

        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

    def _field_label(self, text):
        label = QLabel(text)
        label.setObjectName("muted")
        return label

    def _build_orders_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        # 进行中的订单
        self.active_card = QFrame()
        self.active_card.setObjectName("shopRow")
        al = QVBoxLayout(self.active_card)
        al.setContentsMargins(14, 12, 14, 12)
        al.setSpacing(4)
        heading = QLabel(texts.STUDIO_ACTIVE_HEADING)
        heading.setObjectName("songTitle")
        al.addWidget(heading)
        self.active_title = QLabel("")
        self.active_title.setObjectName("boldLabel")
        self.active_title.setWordWrap(True)
        al.addWidget(self.active_title)
        self.active_client = QLabel("")
        self.active_client.setObjectName("muted")
        self.active_client.setWordWrap(True)
        al.addWidget(self.active_client)
        self.active_meta = QLabel("")
        self.active_meta.setObjectName("muted")
        self.active_meta.setWordWrap(True)
        al.addWidget(self.active_meta)
        self.active_desc = QLabel("")
        self.active_desc.setObjectName("muted")
        self.active_desc.setWordWrap(True)
        al.addWidget(self.active_desc)
        self.active_countdown = QLabel("")
        self.active_countdown.setObjectName("accentBold")
        self.active_countdown.setWordWrap(True)
        al.addWidget(self.active_countdown)
        lay.addWidget(self.active_card)

        # 客户委托表单
        self.form_card = QFrame()
        self.form_card.setObjectName("shopRow")
        fl = QVBoxLayout(self.form_card)
        fl.setContentsMargins(14, 12, 14, 12)
        fl.setSpacing(8)
        form_heading = QLabel(texts.STUDIO_FORM_HEADING)
        form_heading.setObjectName("songTitle")
        fl.addWidget(form_heading)

        row1 = QHBoxLayout()
        row1.setSpacing(10)
        col_client = QVBoxLayout()
        col_client.setSpacing(3)
        col_client.addWidget(self._field_label(texts.STUDIO_CLIENT))
        self.client_edit = QLineEdit()
        self.client_edit.setPlaceholderText(texts.STUDIO_CLIENT_PH)
        theme.fit_input(self.client_edit)
        col_client.addWidget(self.client_edit)
        row1.addLayout(col_client, 1)

        col_title = QVBoxLayout()
        col_title.setSpacing(3)
        col_title.addWidget(self._field_label(texts.STUDIO_WORK_TITLE))
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText(texts.STUDIO_WORK_TITLE_PH)
        theme.fit_input(self.title_edit)
        col_title.addWidget(self.title_edit)
        row1.addLayout(col_title, 2)
        fl.addLayout(row1)

        fl.addWidget(self._field_label(texts.STUDIO_WORK_DESC))
        self.desc_edit = QPlainTextEdit()
        self.desc_edit.setPlaceholderText(texts.STUDIO_WORK_DESC_PH)
        self.desc_edit.setMaximumHeight(86)
        fl.addWidget(self.desc_edit)

        row2 = QHBoxLayout()
        row2.setSpacing(12)
        row2.addWidget(self._field_label(texts.STUDIO_DURATION))
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(studio.MIN_MINUTES, studio.MAX_MINUTES)
        self.duration_spin.setValue(30)
        self.duration_spin.setSuffix(texts.STUDIO_MINUTES_SUFFIX)
        theme.fit_input(self.duration_spin, min_width=110)
        row2.addWidget(self.duration_spin)

        row2.addWidget(self._field_label(texts.STUDIO_WAGE))
        self.wage_spin = QDoubleSpinBox()
        self.wage_spin.setDecimals(2)
        self.wage_spin.setPrefix("¥")
        self.wage_spin.setMinimum(0.01)
        self.wage_spin.setSingleStep(1.0)
        self.wage_spin.setMaximum(studio.wage_cap(30))
        self.wage_spin.setValue(studio.wage_cap(30))
        theme.fit_input(self.wage_spin, min_width=120)
        row2.addWidget(self.wage_spin)
        row2.addStretch(1)
        fl.addLayout(row2)

        self.cap_label = QLabel("")
        self.cap_label.setObjectName("muted")
        self.cap_label.setWordWrap(True)
        fl.addWidget(self.cap_label)

        row3 = QHBoxLayout()
        row3.setSpacing(10)
        self.assign_btn = QPushButton(texts.STUDIO_ASSIGN)
        self.assign_btn.setObjectName("primary")
        theme.fit_button(self.assign_btn)
        self.assign_btn.setCursor(Qt.PointingHandCursor)
        self.assign_btn.clicked.connect(lambda *_: self._assign())
        row3.addWidget(self.assign_btn)
        self.form_hint = QLabel("")
        self.form_hint.setObjectName("muted")
        self.form_hint.setWordWrap(True)
        row3.addWidget(self.form_hint, 1)
        fl.addLayout(row3)
        lay.addWidget(self.form_card)
        lay.addStretch(1)

        self.duration_spin.valueChanged.connect(self._on_duration_changed)
        self._on_duration_changed()
        return page

    def _build_done_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        head = QHBoxLayout()
        head.setSpacing(8)
        title = QLabel(texts.STUDIO_TAB_DONE)
        title.setObjectName("songTitle")
        self.done_count = QLabel("")
        self.done_count.setObjectName("muted")
        head.addWidget(title)
        head.addStretch(1)
        head.addWidget(self.done_count)
        lay.addLayout(head)

        self.done_list = QListWidget()
        self.done_list.setWordWrap(True)
        self.done_list.setSpacing(2)
        self.done_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        lay.addWidget(self.done_list, 1)
        self.done_empty = QLabel(texts.STUDIO_DONE_EMPTY)
        self.done_empty.setObjectName("muted")
        self.done_empty.setAlignment(Qt.AlignCenter)
        self.done_empty.setWordWrap(True)
        lay.addWidget(self.done_empty)
        return page

    def _on_nav(self, row):
        if 0 <= row < self.stack.count():
            self.stack.setCurrentIndex(row)
            if row == 1:
                self._refresh_completed()

    def _on_duration_changed(self, *args):
        cap = studio.wage_cap(self.duration_spin.value())
        old_cap = self._last_cap
        old_value = self.wage_spin.value()
        self.wage_spin.blockSignals(True)
        self.wage_spin.setMaximum(cap)
        if old_cap is None or abs(old_value - old_cap) < 0.005:
            self.wage_spin.setValue(cap)
        elif old_value > cap:
            self.wage_spin.setValue(cap)
        self.wage_spin.blockSignals(False)
        self._last_cap = cap
        self.cap_label.setText(texts.STUDIO_CAP.format(
            cap=account.money(cap), rate=studio.WAGE_CAP_PER_HOUR))

    # ---------------- 刷新 ----------------
    def refresh(self):
        active = studio.active_order()
        self._last_active_id = active.get("id") if active else None
        if active:
            self.active_card.show()
            self.active_title.setText("《%s》" % active.get("title", ""))
            self.active_client.setText(texts.STUDIO_ACTIVE_CLIENT.format(
                client=active.get("client", "")))
            self.active_meta.setText(texts.STUDIO_ACTIVE_META.format(
                minutes=active.get("minutes", 0),
                wage=account.money(active.get("wage", 0.0))))
            desc = active.get("description") or ""
            self.active_desc.setText(texts.STUDIO_ACTIVE_DESC.format(desc=desc) if desc else "")
            self.active_desc.setVisible(bool(desc))
            self._update_countdown(active)
            self.form_card.setEnabled(False)
            self.form_hint.setText(texts.STUDIO_FORM_LOCKED)
        else:
            self.active_card.hide()
            self.form_card.setEnabled(True)
            self.form_hint.setText("")
        self._refresh_completed()

    def _refresh_completed(self):
        orders = studio.completed_orders()
        self.done_count.setText(texts.STUDIO_DONE_COUNT.format(n=len(orders)))
        self.done_list.clear()
        if not orders:
            self.done_list.hide()
            self.done_empty.show()
            return
        self.done_list.show()
        self.done_empty.hide()
        for order in orders:
            when = self._format_time(order.get("completed_at"))
            lines = [
                texts.STUDIO_DONE_TITLE.format(title=order.get("title", "")),
                texts.STUDIO_DONE_META.format(
                    client=order.get("client", ""),
                    wage=account.money(order.get("wage", 0.0)),
                    minutes=order.get("minutes", 0)),
                texts.STUDIO_DONE_TIME.format(time=when),
            ]
            desc = order.get("description") or ""
            if desc:
                lines.append(texts.STUDIO_DONE_DESC.format(desc=desc))
            self.done_list.addItem(QListWidgetItem("\n".join(lines)))

    def _update_countdown(self, active=None):
        active = active or studio.active_order()
        if not active:
            return
        remaining = max(0.0, float(active.get("ends_at", 0.0)) - time.time())
        if remaining <= 0.0:
            self.active_countdown.setText(texts.STUDIO_WAIT_SETTLE)
        else:
            self.active_countdown.setText(texts.STUDIO_REMAINING.format(
                time=self._format_remaining(remaining)))

    def _tick(self):
        active = studio.active_order()
        active_id = active.get("id") if active else None
        if active:
            self._update_countdown(active)
        if active_id != self._last_active_id:
            self.refresh()

    # ---------------- 操作 ----------------
    def _assign(self):
        title = self.title_edit.text().strip()
        client = self.client_edit.text().strip()
        description = self.desc_edit.toPlainText().strip()
        minutes = self.duration_spin.value()
        wage = self.wage_spin.value()
        order, err = studio.create_order(client, title, description, minutes, wage)
        if err:
            messages = {
                "title": texts.STUDIO_ERR_TITLE,
                "time": texts.STUDIO_ERR_TIME,
                "wage": texts.STUDIO_ERR_WAGE.format(
                    cap=account.money(studio.wage_cap(minutes))),
                "busy": texts.STUDIO_ERR_BUSY,
            }
            self.status_label.setText(messages.get(err, texts.STUDIO_ERR_TITLE))
            return
        self.title_edit.clear()
        self.desc_edit.clear()
        if callable(self.on_started):
            try:
                self.on_started()
            except Exception:
                pass
        self.refresh()
        self.status_label.setText(texts.STUDIO_STARTED.format(
            title=order.get("title", ""), minutes=order.get("minutes", 0)))
        self._speak(texts.STUDIO_START_SAY.format(minutes=order.get("minutes", 0)))

    def on_order_finished(self, order):
        self.status_label.setText(texts.STUDIO_FINISHED_STATUS.format(
            title=order.get("title", ""),
            wage=account.money(order.get("wage", 0.0))))
        self.refresh()

    # ---------------- 工具 ----------------
    def _format_remaining(self, seconds):
        total = int(seconds + 0.999)
        hours, rem = divmod(total, 3600)
        minutes, secs = divmod(rem, 60)
        if hours > 0:
            return "%d:%02d:%02d" % (hours, minutes, secs)
        return "%02d:%02d" % (minutes, secs)

    def _format_time(self, ts):
        try:
            dt = datetime.datetime.fromtimestamp(float(ts))
            return "%d年%d月%d日 %02d:%02d" % (dt.year, dt.month, dt.day, dt.hour, dt.minute)
        except (TypeError, ValueError, OSError):
            return "--"

    def _speak(self, line):
        if callable(self.say_cb) and line:
            try:
                self.say_cb(line, 3500)
            except TypeError:
                self.say_cb(line)
            except Exception:
                pass

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()
        self._timer.start()

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def closeEvent(self, event):
        self.hide()
        event.ignore()
