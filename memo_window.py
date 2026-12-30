# -*- coding: utf-8 -*-
"""日志 / 备忘录 + 齐斯的本子。

顶部两栏：日志 | 齐斯的本子。
日志：左边列表右边编辑，输入停顿 0.8 秒自动存盘，可以搜、可以置顶。
齐斯的本子：左边固定两本《死得好惨》《齐斯会怎么死》，右边一条记录一条记录显示；
新记录可加可删，原作记录不可改不可删。
"""
import datetime

from PyQt5.QtCore import QDate, Qt, QTimer
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QTextEdit, QCheckBox,
    QStackedWidget, QButtonGroup, QScrollArea, QFrame, QDateEdit
)

import dialogs
import qi_notebook_data
import store
import texts
import theme
from ui import ThemedWindow


class MemoWindow(ThemedWindow):
    def __init__(self):
        super().__init__(texts.MEMO_TITLE)

        self.memos = store.load("memos.json", [])
        if not isinstance(self.memos, list):
            self.memos = []
        self.current_id = None
        self._loading = False

        self.books = qi_notebook_data.load_data()
        self.current_book = qi_notebook_data.DEATH

        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.timeout.connect(self._flush)

        self._build_body()
        self.setMinimumSize(700, 500)
        self.resize(1000, 680)
        self._refresh_list()
        self.book_list.setCurrentRow(0)
        self._refresh_records()
        self._sync_date_defaults()

    # ---------------- 界面 ----------------
    def _build_body(self):
        # 顶部分页：日志 | 齐斯的本子
        tab_row = QHBoxLayout()
        tab_row.setSpacing(4)
        self.tab_group = QButtonGroup(self)
        self.tab_group.setExclusive(True)
        self.tab_btn_memo = QPushButton(texts.MEMO_TITLE)
        self.tab_btn_books = QPushButton(texts.QI_TAB)
        for i, btn in enumerate((self.tab_btn_memo, self.tab_btn_books)):
            btn.setObjectName("tabBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            self.tab_group.addButton(btn, i)
            tab_row.addWidget(btn)
        self.tab_btn_memo.setChecked(True)
        tab_row.addStretch(1)
        self.body.addLayout(tab_row)

        self.pages = QStackedWidget()
        self.memo_page = self._build_memo_page()
        self.books_page = self._build_books_page()
        self.pages.addWidget(self.memo_page)
        self.pages.addWidget(self.books_page)
        self.body.addWidget(self.pages, 1)
        self.tab_btn_memo.clicked.connect(lambda *_: self.pages.setCurrentIndex(0))
        self.tab_btn_books.clicked.connect(lambda *_: self.pages.setCurrentIndex(1))

    def _build_memo_page(self):
        page = QWidget()
        columns = QHBoxLayout(page)
        columns.setContentsMargins(0, 6, 0, 0)
        columns.setSpacing(14)

        left = QVBoxLayout()
        left.setSpacing(8)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(texts.MEMO_SEARCH_PLACEHOLDER)
        self.search_edit.textChanged.connect(lambda *_: self._refresh_list())
        theme.fit_input(self.search_edit)
        left.addWidget(self.search_edit)

        self.list_widget = QListWidget()
        self.list_widget.setWordWrap(True)
        self.list_widget.setSpacing(2)
        self.list_widget.setMinimumWidth(200)
        self.list_widget.currentItemChanged.connect(self._on_select)
        left.addWidget(self.list_widget, 1)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.new_btn = QPushButton(texts.BTN_NEW)
        self.new_btn.setObjectName("primary")
        self.del_btn = QPushButton(texts.BTN_DELETE)
        self.new_btn.clicked.connect(lambda *_: self._new_memo())
        self.del_btn.clicked.connect(lambda *_: self._delete_memo())
        theme.fit_button(self.new_btn)
        theme.fit_button(self.del_btn)
        btns.addWidget(self.new_btn)
        btns.addWidget(self.del_btn)
        btns.addStretch(1)
        left.addLayout(btns)
        columns.addLayout(left, 2)

        right = QVBoxLayout()
        right.setSpacing(8)
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText(texts.MEMO_TITLE_PLACEHOLDER)
        self.title_edit.textChanged.connect(lambda *_: self._on_edit())
        theme.fit_input(self.title_edit)
        right.addWidget(self.title_edit)

        self.body_edit = QTextEdit()
        self.body_edit.setPlaceholderText(texts.MEMO_BODY_PLACEHOLDER)
        self.body_edit.textChanged.connect(lambda *_: self._on_edit())
        self.body_edit.setMinimumHeight(160)
        right.addWidget(self.body_edit, 1)

        bottom = QHBoxLayout()
        self.pin_box = QCheckBox(texts.BTN_PIN)
        self.pin_box.toggled.connect(self._on_pin)
        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")
        bottom.addWidget(self.pin_box)
        bottom.addStretch(1)
        bottom.addWidget(self.status_label)
        right.addLayout(bottom)
        columns.addLayout(right, 5)

        self._set_editor_enabled(False)
        return page

    def _build_books_page(self):
        page = QWidget()
        columns = QHBoxLayout(page)
        columns.setContentsMargins(0, 6, 0, 0)
        columns.setSpacing(14)

        # 左边一列：固定两本
        left = QVBoxLayout()
        left.setSpacing(8)
        self.book_list = QListWidget()
        self.book_list.setWordWrap(True)
        self.book_list.setSpacing(2)
        self.book_list.setMinimumWidth(190)
        for title in (texts.QI_BOOK_DEATH, texts.QI_BOOK_QISI):
            self.book_list.addItem(QListWidgetItem(title))
        self.book_list.currentRowChanged.connect(self._on_book_changed)
        left.addWidget(self.book_list, 1)
        columns.addLayout(left, 2)

        # 右边：记录列表 + 添加栏
        right = QVBoxLayout()
        right.setSpacing(8)
        self.book_title = QLabel(texts.QI_BOOK_DEATH)
        self.book_title.setObjectName("songTitle")
        right.addWidget(self.book_title)

        self.book_hint = QLabel(texts.QI_DEATH_HINT_SIMPLE)
        self.book_hint.setObjectName("muted")
        self.book_hint.setWordWrap(True)
        right.addWidget(self.book_hint)

        self.records_scroll = QScrollArea()
        self.records_scroll.setWidgetResizable(True)
        self.records_scroll.setFrameShape(QFrame.NoFrame)
        self.records_scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }")
        self.records_host = QWidget()
        self.records_host.setObjectName("recordsHost")
        self.records_host.setStyleSheet("QWidget#recordsHost { background: transparent; }")
        self.records_layout = QVBoxLayout(self.records_host)
        self.records_layout.setContentsMargins(0, 0, 4, 0)
        self.records_layout.setSpacing(8)
        self.records_layout.addStretch(1)
        self.records_scroll.setWidget(self.records_host)
        right.addWidget(self.records_scroll, 1)

        # 添加记录的表单：两本各一套，按当前书切换
        self.form_stack = QStackedWidget()
        death_form = QWidget()
        dv = QVBoxLayout(death_form)
        dv.setContentsMargins(0, 4, 0, 0)
        dv.setSpacing(6)
        death_row1 = QHBoxLayout()
        death_row1.setSpacing(8)
        self.death_date_edit = self._make_date_edit()
        self.death_who_edit = QLineEdit()
        self.death_who_edit.setPlaceholderText(texts.QI_DEATH_WHO_PH)
        self.death_who_edit.returnPressed.connect(lambda *_: self._add_record())
        theme.fit_input(self.death_who_edit)
        death_row1.addWidget(self.death_date_edit)
        death_row1.addWidget(self.death_who_edit, 1)
        dv.addLayout(death_row1)

        death_row2 = QHBoxLayout()
        death_row2.setSpacing(8)
        self.death_cause_edit = QLineEdit()
        self.death_cause_edit.setPlaceholderText(texts.QI_DEATH_CAUSE_PH)
        self.death_cause_edit.returnPressed.connect(lambda *_: self._add_record())
        theme.fit_input(self.death_cause_edit)
        self.add_death_btn = QPushButton(texts.QI_ADD)
        self.add_death_btn.setObjectName("primary")
        self.add_death_btn.clicked.connect(lambda *_: self._add_record())
        theme.fit_button(self.add_death_btn)
        death_row2.addWidget(self.death_cause_edit, 1)
        death_row2.addWidget(self.add_death_btn)
        dv.addLayout(death_row2)

        qisi_form = QWidget()
        ql = QHBoxLayout(qisi_form)
        ql.setContentsMargins(0, 4, 0, 0)
        ql.setSpacing(8)
        self.qisi_date_edit = self._make_date_edit()
        self.qisi_cause_edit = QLineEdit()
        self.qisi_cause_edit.setPlaceholderText(texts.QI_QISI_CAUSE_PH)
        self.qisi_cause_edit.returnPressed.connect(lambda *_: self._add_record())
        theme.fit_input(self.qisi_cause_edit)
        self.add_qisi_btn = QPushButton(texts.QI_ADD)
        self.add_qisi_btn.setObjectName("primary")
        self.add_qisi_btn.clicked.connect(lambda *_: self._add_record())
        theme.fit_button(self.add_qisi_btn)
        ql.addWidget(self.qisi_date_edit)
        ql.addWidget(self.qisi_cause_edit, 1)
        ql.addWidget(self.add_qisi_btn)

        self.form_stack.addWidget(death_form)
        self.form_stack.addWidget(qisi_form)
        right.addWidget(self.form_stack)

        self.book_status = QLabel("")
        self.book_status.setObjectName("muted")
        right.addWidget(self.book_status)
        columns.addLayout(right, 5)
        return page

    def _set_editor_enabled(self, on):
        for w in (self.title_edit, self.body_edit, self.pin_box, self.del_btn):
            w.setEnabled(on)

    def _make_date_edit(self):
        edit = QDateEdit()
        edit.setCalendarPopup(True)
        edit.setDisplayFormat("yyyy年M月d日")
        edit.setToolTip(texts.QI_DATE_TIP)
        edit.setMinimumWidth(145)
        theme.fit_input(edit)
        return edit

    def _format_date(self, iso):
        qd = QDate.fromString(str(iso or "").strip(), "yyyy-MM-dd")
        if not qd.isValid():
            return texts.QI_DATE_UNKNOWN
        return "%d年%d月%d日" % (qd.year(), qd.month(), qd.day())

    def _last_record_date_iso(self, book_key=None):
        key = self.current_book if book_key is None else book_key
        for rec in reversed(self.books.get(key, [])):
            text = str(rec.get("date") or "").strip()
            if text:
                qd = QDate.fromString(text, "yyyy-MM-dd")
                if qd.isValid():
                    return text
        return ""

    def _next_default_date(self, book_key=None):
        last_iso = self._last_record_date_iso(book_key)
        today = QDate.currentDate()
        last = QDate.fromString(last_iso, "yyyy-MM-dd") if last_iso else QDate()
        if last.isValid() and last >= today:
            return last.addDays(1)
        return today

    def _sync_date_defaults(self):
        if not hasattr(self, "death_date_edit"):
            return
        self.death_date_edit.setDate(self._next_default_date(qi_notebook_data.DEATH))
        self.qisi_date_edit.setDate(self._next_default_date(qi_notebook_data.QISI))

    # ---------------- 齐斯的本子 ----------------
    def _on_book_changed(self, row):
        if row not in (0, 1):
            return
        self.current_book = qi_notebook_data.DEATH if row == 0 else qi_notebook_data.QISI
        if self.current_book == qi_notebook_data.DEATH:
            self.book_title.setText(texts.QI_BOOK_DEATH)
            self.book_hint.setText(texts.QI_DEATH_HINT_SIMPLE)
            self.form_stack.setCurrentIndex(0)
        else:
            self.book_title.setText(texts.QI_BOOK_QISI)
            self.book_hint.setText(texts.QI_QISI_HINT_SIMPLE)
            self.form_stack.setCurrentIndex(1)
        self.book_status.setText("")
        self._refresh_records()
        self._sync_date_defaults()

    def _record_text(self, idx, rec):
        header = texts.QI_RECORD.format(n=idx)
        date_line = texts.QI_DATE_LINE.format(date=self._format_date(rec.get("date")))
        if self.current_book == qi_notebook_data.DEATH:
            body = texts.QI_DEATH_FORMAT.format(
                who=rec.get("deceased", ""), cause=rec.get("cause", ""))
        else:
            body = texts.QI_QISI_FORMAT.format(cause=rec.get("cause", ""))
        return header + "\n" + date_line + "\n" + body

    def _refresh_records(self):
        while self.records_layout.count():
            item = self.records_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        records = self.books.get(self.current_book, [])
        for idx, rec in enumerate(records, 1):
            card = QFrame()
            card.setObjectName("qiRecordCard")
            card_layout = QHBoxLayout(card)
            card_layout.setContentsMargins(12, 8, 10, 8)
            card_layout.setSpacing(8)

            text_label = QLabel(self._record_text(idx, rec))
            text_label.setWordWrap(True)
            text_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            card_layout.addWidget(text_label, 1)

            side = QVBoxLayout()
            side.setSpacing(4)
            del_btn = QPushButton(texts.QI_DELETE)
            theme.fit_button(del_btn)
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.clicked.connect(
                lambda _=False, rid=rec.get("id"): self._delete_record(rid))
            side.addWidget(del_btn)
            side.addStretch(1)
            card_layout.addLayout(side)
            self.records_layout.addWidget(card)
        self.records_layout.addStretch(1)

    def _add_record(self):
        if self.current_book == qi_notebook_data.DEATH:
            who = self.death_who_edit.text().strip()
            cause = self.death_cause_edit.text().strip()
            if not who or not cause:
                self.book_status.setText(texts.QI_ERR_DEATH)
                return
            date_edit = self.death_date_edit
        else:
            cause = self.qisi_cause_edit.text().strip()
            if not cause:
                self.book_status.setText(texts.QI_ERR_QISI)
                return
            date_edit = self.qisi_date_edit

        qdate = date_edit.date()
        if not qdate.isValid():
            self.book_status.setText(texts.QI_DATE_REQUIRED)
            return
        last_iso = self._last_record_date_iso()
        if last_iso:
            last_q = QDate.fromString(last_iso, "yyyy-MM-dd")
            if last_q.isValid() and qdate <= last_q:
                self.book_status.setText(
                    texts.QI_DATE_ORDER.format(date=self._format_date(last_iso)))
                return
        date_iso = qdate.toString("yyyy-MM-dd")

        if self.current_book == qi_notebook_data.DEATH:
            rec = {
                "id": store.new_id(),
                "date": date_iso,
                "deceased": who,
                "cause": cause,
                "original": False,
            }
            self.books.setdefault(qi_notebook_data.DEATH, []).append(rec)
            self.death_who_edit.clear()
            self.death_cause_edit.clear()
        else:
            rec = {
                "id": store.new_id(),
                "date": date_iso,
                "cause": cause,
                "original": False,
            }
            self.books.setdefault(qi_notebook_data.QISI, []).append(rec)
            self.qisi_cause_edit.clear()
        qi_notebook_data.save_data(self.books)
        self.book_status.setText(texts.QI_SAVED)
        self._refresh_records()
        self._sync_date_defaults()
        QTimer.singleShot(0, self._scroll_records_to_bottom)

    def _scroll_records_to_bottom(self):
        bar = self.records_scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _delete_record(self, record_id):
        records = self.books.get(self.current_book, [])
        rec = None
        for r in records:
            if r.get("id") == record_id:
                rec = r
                break
        if rec is None:
            return
        if rec.get("original"):
            dialogs.show_info(self, texts.QI_TAB, texts.QI_LOCKED_MSG)
            return
        if not dialogs.ask_yes_no(self, texts.QI_TAB, texts.QI_DELETE_CONFIRM):
            return
        records.remove(rec)
        qi_notebook_data.save_data(self.books)
        self.book_status.setText(texts.QI_SAVED)
        self._refresh_records()
        self._sync_date_defaults()

    # ---------------- 普通日志：列表 ----------------
    def _sorted(self):
        key = lambda m: (m.get("updated", ""), m.get("id", 0))
        pinned = [m for m in self.memos if m.get("pinned")]
        rest = [m for m in self.memos if not m.get("pinned")]
        return sorted(pinned, key=key, reverse=True) + sorted(rest, key=key, reverse=True)

    def _display_name(self, m):
        title = (m.get("title") or "").strip()
        if title:
            return title
        body = (m.get("body") or "").strip().replace("\\n", " ")
        return body[:18] if body else texts.MEMO_UNNAMED

    def _refresh_list(self):
        keyword = self.search_edit.text().strip().lower()
        self.list_widget.blockSignals(True)
        self.list_widget.clear()
        for m in self._sorted():
            if keyword and keyword not in (m.get("title", "") + m.get("body", "")).lower():
                continue
            text = ("★ " if m.get("pinned") else "") + self._display_name(m)
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, m.get("id"))
            self.list_widget.addItem(item)
        self.list_widget.blockSignals(False)
        self._select_by_id(self.current_id)

    def _select_by_id(self, memo_id):
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.data(Qt.UserRole) == memo_id:
                self.list_widget.setCurrentItem(item)
                return True
        if self.list_widget.count() == 0:
            self.current_id = None
            self._load_into_editor(None)
        elif self.list_widget.count() > 0:
            # 原来选的那条被删了或被筛掉了，退而选第一条
            self.list_widget.setCurrentRow(0)
        return False

    def _on_select(self, current, previous):
        if self._loading:
            return
        self._flush()
        mem = self._find(current.data(Qt.UserRole)) if current else None
        self.current_id = mem.get("id") if mem else None
        self._load_into_editor(mem)

    def _find(self, memo_id):
        for m in self.memos:
            if m.get("id") == memo_id:
                return m
        return None

    def _load_into_editor(self, memo):
        self._loading = True
        try:
            if memo is None:
                self.title_edit.clear()
                self.body_edit.clear()
                self.pin_box.setChecked(False)
                self._set_editor_enabled(False)
                self.body_edit.setPlaceholderText(texts.MEMO_EMPTY)
            else:
                self._set_editor_enabled(True)
                self.body_edit.setPlaceholderText(texts.MEMO_BODY_PLACEHOLDER)
                self.title_edit.setText(memo.get("title", ""))
                self.body_edit.setPlainText(memo.get("body", ""))
                self.pin_box.setChecked(bool(memo.get("pinned")))
        finally:
            self._loading = False

    # ---------------- 普通日志：编辑 ----------------
    def _on_edit(self):
        if self._loading:
            return
        self.save_timer.start(800)

    def _on_pin(self, checked):
        if self._loading:
            return
        mem = self._find(self.current_id)
        if not mem:
            return
        mem["pinned"] = bool(checked)
        mem["updated"] = self._now()
        store.save("memos.json", self.memos)
        self._refresh_list()

    def _flush(self):
        if self.current_id is None:
            return
        mem = self._find(self.current_id)
        if not mem:
            return
        title = self.title_edit.text()
        body = self.body_edit.toPlainText()
        if mem.get("title") == title and mem.get("body") == body:
            return
        mem["title"] = title
        mem["body"] = body
        mem["updated"] = self._now()
        store.save("memos.json", self.memos)
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.data(Qt.UserRole) == mem.get("id"):
                item.setText(("★ " if mem.get("pinned") else "") + self._display_name(mem))
                break
        self.status_label.setText(texts.MEMO_SAVED)
        QTimer.singleShot(1500, lambda: self.status_label.setText(""))

    def _new_memo(self):
        self._flush()
        now = self._now()
        memo = {
            "id": store.new_id(),
            "title": "",
            "body": "",
            "pinned": False,
            "created": now,
            "updated": now,
        }
        self.memos.append(memo)
        store.save("memos.json", self.memos)
        self.current_id = memo["id"]
        self.search_edit.clear()
        # 刷新会触发选中事件，这里先屏蔽掉，避免把旧编辑器内容写进新条目
        self._loading = True
        self._refresh_list()
        self._loading = False
        self._load_into_editor(memo)
        self.body_edit.setFocus()

    def _delete_memo(self):
        mem = self._find(self.current_id)
        if not mem:
            return
        if not dialogs.ask_yes_no(self, texts.MEMO_TITLE, texts.MEMO_DELETE_CONFIRM):
            return
        self.current_id = None
        self.memos.remove(mem)
        store.save("memos.json", self.memos)
        self._refresh_list()

    def _now(self):
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def closeEvent(self, event):
        self._flush()
        self.hide()
        event.ignore()
