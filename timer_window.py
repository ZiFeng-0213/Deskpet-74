# -*- coding: utf-8 -*-
"""番茄钟：倒计时 / 到点时刻两种模式。
到点弹系统通知，并继续正计时显示「超时 X 分」，手动结束才落记录；提前完成会被夸。
"""
import datetime
import random
import time

from PyQt5.QtCore import Qt, QTimer, QTime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QSpinBox, QTimeEdit, QComboBox
)

import store
import texts
import theme
from ui import ThemedWindow

IDLE = "idle"
RUNNING = "running"
PAUSED = "paused"
OVERTIME = "overtime"


def fmt(sec):
    sec = int(max(0, sec))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    if h:
        return "%d:%02d:%02d" % (h, m, s)
    return "%02d:%02d" % (m, s)


class TimerWindow(ThemedWindow):
    def __init__(self, notifier):
        super().__init__(texts.TIMER_TITLE)
        self.notifier = notifier

        self.state = IDLE
        self.planned_sec = 0
        self.end_at = None          # 倒计时模式：monotonic 时间点
        self.paused_remain = 0.0
        self.clock_target = None    # 到点模式：datetime
        self.remain_sec = 0.0
        self.overtime_start = None
        self.started_at = None
        self.record_name = ""

        self._build_body()
        self.setMinimumSize(360, 360)
        self.resize(480, 480)

        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self._tick)
        self.tick_timer.start(200)
        self._preview_idle()

    # ---------------- 界面 ----------------
    def _build_body(self):
        self.now_label = QLabel()
        self.now_label.setObjectName("muted")
        self.now_label.setAlignment(Qt.AlignRight)
        self.body.addWidget(self.now_label)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText(texts.TIMER_NAME_PLACEHOLDER)
        theme.fit_input(self.name_edit)
        self.body.addWidget(self.name_edit)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.mode_combo = QComboBox()
        self.mode_combo.addItems([texts.MODE_COUNTDOWN, texts.MODE_CLOCK])
        self.mode_combo.currentIndexChanged.connect(lambda *_: self._on_mode_changed())
        theme.fit_input(self.mode_combo, min_width=150)

        self.minutes_spin = QSpinBox()
        self.minutes_spin.setRange(1, 600)
        self.minutes_spin.setValue(25)
        self.minutes_spin.setSuffix(" 分钟")
        self.minutes_spin.valueChanged.connect(lambda *_: self._preview_idle())
        theme.fit_input(self.minutes_spin, min_width=120)

        self.time_edit = QTimeEdit(QTime.currentTime().addSecs(300))
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.timeChanged.connect(lambda *_: self._preview_idle())
        theme.fit_input(self.time_edit, min_width=110)

        row.addWidget(self.mode_combo, 3)
        row.addWidget(self.minutes_spin, 2)
        row.addWidget(self.time_edit, 2)
        self.body.addLayout(row)
        self.time_edit.hide()

        self.big_label = QLabel("25:00")
        self.big_label.setObjectName("bigTimer")
        self.big_label.setAlignment(Qt.AlignCenter)
        self.body.addWidget(self.big_label)

        self.hint_label = QLabel("")
        self.hint_label.setObjectName("hint")
        self.hint_label.setAlignment(Qt.AlignCenter)
        self.body.addWidget(self.hint_label)
        self.body.addStretch(1)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.start_btn = QPushButton(texts.BTN_START)
        self.start_btn.setObjectName("primary")
        self.pause_btn = QPushButton(texts.BTN_PAUSE)
        self.finish_btn = QPushButton(texts.BTN_FINISH_EARLY)
        self.abort_btn = QPushButton(texts.BTN_ABORT)
        self.start_btn.clicked.connect(lambda *_: self._on_start())
        self.pause_btn.clicked.connect(lambda *_: self._on_pause())
        self.finish_btn.clicked.connect(lambda *_: self._on_finish())
        self.abort_btn.clicked.connect(lambda *_: self._on_abort())
        for b in (self.start_btn, self.pause_btn, self.finish_btn, self.abort_btn):
            theme.fit_button(b)
            btns.addWidget(b)
        self.body.addLayout(btns)

        self._update_buttons()

    def _is_clock_mode(self):
        return self.mode_combo.currentIndex() == 1

    def _on_mode_changed(self):
        clock = self._is_clock_mode()
        self.time_edit.setVisible(clock)
        self.minutes_spin.setVisible(not clock)
        self._preview_idle()

    # ---------------- 状态显示 ----------------
    def _preview_idle(self):
        if self.state != IDLE:
            return
        if self._is_clock_mode():
            self.big_label.setText(texts.TIMER_CLOCK_PREVIEW.format(
                time=self.time_edit.time().toString("HH:mm")))
        else:
            self.big_label.setText(fmt(self.minutes_spin.value() * 60))

    def _update_buttons(self):
        s = self.state
        self.start_btn.setEnabled(s in (IDLE, PAUSED))
        self.finish_btn.setEnabled(s in (RUNNING, PAUSED, OVERTIME))
        self.abort_btn.setEnabled(s != IDLE)
        self.start_btn.setText(texts.BTN_RESUME if s == PAUSED else texts.BTN_START)
        self.finish_btn.setText(texts.BTN_END if s == OVERTIME else texts.BTN_FINISH_EARLY)
        theme.fit_button(self.start_btn)
        theme.fit_button(self.finish_btn)
        self.pause_btn.setEnabled(s == RUNNING and self.clock_target is None)
        self.name_edit.setEnabled(s == IDLE)
        self.mode_combo.setEnabled(s == IDLE)
        self.minutes_spin.setEnabled(s == IDLE)
        self.time_edit.setEnabled(s == IDLE)

    # ---------------- 计时 ----------------
    def _tick(self):
        self.now_label.setText(texts.TIMER_NOW.format(
            time=QTime.currentTime().toString("hh:mm:ss")))

        if self.state == RUNNING:
            if self.clock_target is not None:
                remain = (self.clock_target - datetime.datetime.now()).total_seconds()
            else:
                remain = self.end_at - time.monotonic()
            self.remain_sec = remain
            if remain <= 0:
                self._on_due()
            else:
                self.big_label.setText(fmt(remain))
        elif self.state == OVERTIME:
            over = time.monotonic() - self.overtime_start
            self.big_label.setText(texts.TIMER_OVERTIME.format(time=fmt(over)))

    def _on_start(self):
        if self.state == PAUSED:
            self.end_at = time.monotonic() + self.paused_remain
            self.state = RUNNING
            self._update_buttons()
            return
        if self.state != IDLE:
            return

        name = self.name_edit.text().strip()
        if not name:
            self.notifier.pet_say(texts.TIMER_NEED_NAME)
            return

        self.record_name = name
        self.started_at = datetime.datetime.now()
        if self._is_clock_mode():
            t = self.time_edit.time()
            target = datetime.datetime.combine(
                datetime.date.today(), datetime.time(t.hour(), t.minute()))
            if target <= datetime.datetime.now():
                target += datetime.timedelta(days=1)
            self.clock_target = target
            self.planned_sec = int((target - datetime.datetime.now()).total_seconds())
            self.end_at = None
        else:
            self.clock_target = None
            self.planned_sec = self.minutes_spin.value() * 60
            self.end_at = time.monotonic() + self.planned_sec
        self.remain_sec = self.planned_sec

        self.state = RUNNING
        self.overtime_start = None
        self.hint_label.setText("")
        self._update_buttons()
        self.notifier.pet_say(random.choice(texts.TIMER_START))

    def _on_pause(self):
        if self.state != RUNNING or self.clock_target is not None:
            return
        self.paused_remain = max(0.0, self.end_at - time.monotonic())
        self.state = PAUSED
        self.big_label.setText(fmt(self.paused_remain))
        self._update_buttons()

    def _on_due(self):
        self.state = OVERTIME
        self.overtime_start = time.monotonic()
        self.remain_sec = 0
        self.big_label.setText(texts.TIMER_OVERTIME.format(time=fmt(0)))
        self.hint_label.setText(texts.TIMER_DUE_HINT)
        self._update_buttons()
        self.notifier.notify(
            texts.TIMER_TITLE,
            texts.TIMER_DUE_BODY.format(name=self.record_name),
            pet_line=random.choice(texts.TIMER_DUE),
        )

    def _on_finish(self):
        if self.state in (RUNNING, PAUSED):
            elapsed = max(0.0, self.planned_sec - self.remain_sec)
            self._record("early" if self.remain_sec > 0.5 else "done", elapsed, 0.0)
            self.notifier.pet_say(random.choice(texts.TIMER_EARLY))
            self._reset()
        elif self.state == OVERTIME:
            over = time.monotonic() - self.overtime_start
            self._record("overtime", self.planned_sec, over)
            self.notifier.pet_say(texts.TIMER_OVERTIME_END.format(n=int(over // 60)))
            self._reset()

    def _on_abort(self):
        if self.state == IDLE:
            return
        elapsed = max(0.0, self.planned_sec - self.remain_sec)
        self._record("aborted", elapsed, 0.0)
        self.notifier.pet_say(texts.TIMER_ABORT)
        self._reset()

    def _reset(self):
        self.state = IDLE
        self.end_at = None
        self.clock_target = None
        self.overtime_start = None
        self.remain_sec = 0
        self.hint_label.setText("")
        self._update_buttons()
        self._preview_idle()

    def _record(self, status, elapsed, overtime):
        history = store.load("timer_history.json", [])
        if not isinstance(history, list):
            history = []
        history.append({
            "id": store.new_id(),
            "name": self.record_name,
            "mode": "clock" if self._is_clock_mode() else "countdown",
            "planned_sec": int(self.planned_sec),
            "elapsed_sec": int(elapsed),
            "overtime_sec": int(overtime),
            "status": status,
            "started_at": self.started_at.strftime("%Y-%m-%d %H:%M:%S") if self.started_at else "",
            "ended_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        try:
            store.save("timer_history.json", history)
        except OSError:
            pass

    # 关窗口只是藏起来，计时不中断，托盘里还能点开
    def closeEvent(self, event):
        self.hide()
        event.ignore()
