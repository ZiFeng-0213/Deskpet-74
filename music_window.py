# -*- coding: utf-8 -*-
"""本地音乐播放器：自动扫描 music/ 文件夹，支持列表循环 / 单曲循环 / 随机。"""
import os

from PyQt5.QtCore import QUrl, Qt
from PyQt5.QtMultimedia import QMediaContent, QMediaPlayer, QMediaPlaylist
from PyQt5.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton, QSlider, QVBoxLayout
)

import store
import texts
import theme
from ui import ThemedWindow

EXTS = (".mp3", ".wav", ".flac", ".m4a", ".ogg")
MODE_LOOP = "loop"
MODE_SINGLE = "single"
MODE_SHUFFLE = "shuffle"
MODE_ORDER = [MODE_LOOP, MODE_SINGLE, MODE_SHUFFLE]


def _fmt(ms):
    if ms is None or ms <= 0:
        return "00:00"
    sec = int(ms // 1000)
    return "%02d:%02d" % (sec // 60, sec % 60)


class MusicWindow(ThemedWindow):
    def __init__(self, notifier):
        super().__init__(texts.MUSIC_TITLE)
        self.notifier = notifier
        self.player = QMediaPlayer(self)
        self.playlist = QMediaPlaylist(self)
        self.player.setPlaylist(self.playlist)

        self.files = []
        self.urls = []
        self.tracks = []
        self.mode = MODE_LOOP
        self._seeking = False

        self._build()
        # 宽度按内容算：以后你把按钮文字改长也不会被挤掉
        need = self.body.sizeHint().width() + 100
        width = max(660, need)
        self.setMinimumSize(520, 420)
        self.resize(width, 560)

        self.player.mediaStatusChanged.connect(self._on_status)
        self.player.durationChanged.connect(self._on_duration)
        self.player.positionChanged.connect(self._on_position)
        self.player.stateChanged.connect(lambda *_: self._update_play_button())
        self.playlist.currentMediaChanged.connect(self._on_media_changed)
        self.playlist.currentIndexChanged.connect(self._on_index_changed)

        self._load_library()

    # ---------------- 界面 ----------------
    def _build(self):
        self.title_label = QLabel("")
        self.title_label.setWordWrap(True)
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setObjectName("songTitle")
        self.body.addWidget(self.title_label)

        time_row = QHBoxLayout()
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.sliderMoved.connect(self._on_seek)
        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setObjectName("muted")
        time_row.addWidget(self.slider, 1)
        time_row.addWidget(self.time_label)
        self.body.addLayout(time_row)

        ctrl = QHBoxLayout()
        ctrl.setSpacing(10)
        self.prev_btn = QPushButton(texts.MUSIC_PREV)
        self.play_btn = QPushButton(texts.MUSIC_PLAY)
        self.next_btn = QPushButton(texts.MUSIC_NEXT)
        for b in (self.prev_btn, self.play_btn, self.next_btn):
            b.setCursor(Qt.PointingHandCursor)
            theme.fit_button(b)
        self.prev_btn.clicked.connect(lambda *_: self._prev())
        self.play_btn.clicked.connect(lambda *_: self._toggle_play())
        self.next_btn.clicked.connect(lambda *_: self._next())

        self.mode_btn = QPushButton(texts.MUSIC_MODE_LOOP)
        self.mode_btn.setCursor(Qt.PointingHandCursor)
        theme.fit_button(self.mode_btn)
        self.mode_btn.clicked.connect(lambda *_: self._cycle_mode())

        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setFixedWidth(90)
        self.volume.setValue(70)
        self.volume.valueChanged.connect(self._on_volume)

        ctrl.addWidget(self.prev_btn)
        ctrl.addWidget(self.play_btn)
        ctrl.addWidget(self.next_btn)
        ctrl.addSpacing(8)
        ctrl.addWidget(self.mode_btn)
        ctrl.addStretch(1)
        vol_label = QLabel(texts.MUSIC_VOLUME)
        vol_label.setObjectName("muted")
        ctrl.addWidget(vol_label)
        ctrl.addWidget(self.volume)
        self.body.addLayout(ctrl)

        self.hint_label = QLabel("")
        self.hint_label.setObjectName("muted")
        self.hint_label.setWordWrap(True)
        self.body.addWidget(self.hint_label)

        link_row = QHBoxLayout()
        self.link_edit = QLineEdit()
        self.link_edit.setPlaceholderText(texts.MUSIC_LINK_PLACEHOLDER)
        theme.fit_input(self.link_edit)
        self.add_link_btn = QPushButton(texts.MUSIC_ADD_LINK)
        theme.fit_button(self.add_link_btn)
        self.add_link_btn.clicked.connect(lambda *_: self._add_url())
        self.link_edit.returnPressed.connect(lambda: self._add_url())
        link_row.addWidget(self.link_edit, 1)
        link_row.addWidget(self.add_link_btn)
        self.body.addLayout(link_row)

        head = QHBoxLayout()
        list_title = QLabel(texts.MUSIC_LIST_TITLE)
        list_title.setObjectName("muted")
        self.folder_btn = QPushButton(texts.MUSIC_OPEN_FOLDER)
        theme.fit_button(self.folder_btn)
        self.folder_btn.clicked.connect(lambda *_: self._open_folder())
        self.remove_btn = QPushButton(texts.MUSIC_REMOVE)
        theme.fit_button(self.remove_btn)
        self.remove_btn.clicked.connect(lambda *_: self._remove_selected())
        self.refresh_btn = QPushButton(texts.MUSIC_REFRESH)
        theme.fit_button(self.refresh_btn)
        self.refresh_btn.clicked.connect(lambda *_: self._reload(self._current_value()))
        head.addWidget(list_title)
        head.addStretch(1)
        head.addWidget(self.remove_btn)
        head.addWidget(self.refresh_btn)
        head.addWidget(self.folder_btn)
        self.body.addLayout(head)

        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self._on_item_activated)
        self.body.addWidget(self.list_widget, 1)

    # ---------------- 扫描与加载 ----------------
    def music_dir(self):
        return store.music_dir()

    def _scan(self):
        folder = self.music_dir()
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError:
            return []

        files = []
        for root, _dirs, names in os.walk(folder):
            for name in names:
                if name.lower().endswith(EXTS):
                    files.append(os.path.join(root, name))
        files.sort(key=lambda p: os.path.relpath(p, folder).lower())

        # 可选：playlist.txt 指定顺序，一行一个（相对 music/ 的路径）
        order_file = os.path.join(folder, "playlist.txt")
        if os.path.isfile(order_file):
            ordered = []
            try:
                with open(order_file, "r", encoding="utf-8") as fh:
                    for line in fh:
                        line = line.strip()
                        if not line or line.startswith("#"):
                            continue
                        path = line if os.path.isabs(line) else os.path.join(folder, line)
                        if path in files and path not in ordered:
                            ordered.append(path)
            except OSError:
                pass
            files = ordered + [p for p in files if p not in ordered]
        return files

    def _load_library(self):
        data = store.load("music.json", {})
        if not isinstance(data, dict):
            data = {}
        self.mode = data.get("mode", MODE_LOOP)
        if self.mode not in MODE_ORDER:
            self.mode = MODE_LOOP
        volume = int(data.get("volume", 70))
        self.volume.setValue(max(0, min(100, volume)))
        self._saved_index = int(data.get("index", 0))
        urls = data.get("urls", [])
        self.urls = [u for u in urls if isinstance(u, str) and u.startswith(("http://", "https://"))]
        self._reload()

    def _current_value(self):
        index = self.playlist.currentIndex()
        if 0 <= index < len(self.tracks):
            return self.tracks[index]["value"]
        return None

    def _reload(self, keep_value=None):
        if keep_value is None:
            keep_value = self._current_value()
        self.player.stop()
        self.files = self._scan()
        self.tracks = []

        self.playlist.clear()
        self.list_widget.clear()

        for path in self.files:
            name = os.path.splitext(os.path.basename(path))[0]
            self.tracks.append({"kind": "file", "value": path, "name": name})
            self.playlist.addMedia(QMediaContent(QUrl.fromLocalFile(path)))
            self.list_widget.addItem(name)

        for url in self.urls:
            name = self._url_name(url)
            self.tracks.append({"kind": "url", "value": url, "name": name})
            self.playlist.addMedia(QMediaContent(QUrl(url)))
            self.list_widget.addItem(texts.MUSIC_URL_TAG + name)

        self.playlist.setPlaybackMode(self._qt_mode(self.mode))
        self._update_mode_button()

        if not self.tracks:
            self.title_label.setText(texts.MUSIC_EMPTY)
            self.hint_label.setText("")
            for w in (self.prev_btn, self.play_btn, self.next_btn, self.mode_btn, self.slider):
                w.setEnabled(False)
            return

        for w in (self.prev_btn, self.play_btn, self.next_btn, self.mode_btn, self.slider):
            w.setEnabled(True)

        values = [t["value"] for t in self.tracks]
        if keep_value in values:
            index = values.index(keep_value)
        else:
            index = self._saved_index % len(self.tracks)
        self.playlist.setCurrentIndex(index)
        self.list_widget.setCurrentRow(index)
        self._show_current()

    def _qt_mode(self, mode):
        if mode == MODE_SINGLE:
            return QMediaPlaylist.CurrentItemInLoop
        if mode == MODE_SHUFFLE:
            return QMediaPlaylist.Random
        return QMediaPlaylist.Loop

    # ---------------- 播放控制 ----------------
    def _toggle_play(self):
        if self.playlist.mediaCount() == 0:
            return
        if self.player.state() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            if self.playlist.currentIndex() < 0:
                self.playlist.setCurrentIndex(0)
            self.player.play()

    def _prev(self):
        if self.mode == MODE_SHUFFLE:
            self.playlist.previous()
        elif self.playlist.currentIndex() <= 0:
            self.playlist.setCurrentIndex(max(0, self.playlist.mediaCount() - 1))
            self.player.play()
        else:
            self.playlist.previous()
            self.player.play()

    def _next(self):
        self.playlist.next()
        self.player.play()

    def _cycle_mode(self):
        idx = MODE_ORDER.index(self.mode)
        self.mode = MODE_ORDER[(idx + 1) % len(MODE_ORDER)]
        self.playlist.setPlaybackMode(self._qt_mode(self.mode))
        self._update_mode_button()
        self._save()

    def _update_mode_button(self):
        label = {
            MODE_LOOP: texts.MUSIC_MODE_LOOP,
            MODE_SINGLE: texts.MUSIC_MODE_SINGLE,
            MODE_SHUFFLE: texts.MUSIC_MODE_SHUFFLE,
        }[self.mode]
        self.mode_btn.setText(label)
        theme.fit_button(self.mode_btn)

    def _on_volume(self, value):
        self.player.setVolume(value)

    def _on_seek(self, value):
        self.player.setPosition(value)

    def _on_item_activated(self, item):
        index = self.list_widget.row(item)
        if index < 0:
            return
        self.playlist.setCurrentIndex(index)
        self.player.play()

    def _remove_selected(self):
        index = self.list_widget.currentRow()
        if not (0 <= index < len(self.tracks)):
            return
        track = self.tracks[index]
        if track["kind"] != "url":
            self.hint_label.setText(texts.MUSIC_ONLY_URL)
            return
        if track["value"] in self.urls:
            self.urls.remove(track["value"])
        self._save()
        self._reload()
        self.hint_label.setText(texts.MUSIC_REMOVED)

    def _add_url(self):
        url = self.link_edit.text().strip()
        if not url.startswith(("http://", "https://")):
            self.hint_label.setText(texts.MUSIC_LINK_BAD)
            return
        if url not in self.urls:
            self.urls.append(url)
        self.link_edit.clear()
        self._save()
        self._reload()
        values = [t["value"] for t in self.tracks]
        if url in values:
            index = values.index(url)
            self.playlist.setCurrentIndex(index)
            self.list_widget.setCurrentRow(index)
            self.player.play()

    def _open_folder(self):
        from PyQt5.QtCore import QUrl as _QUrl
        from PyQt5.QtGui import QDesktopServices
        folder = self.music_dir()
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(_QUrl.fromLocalFile(folder))

    # ---------------- 状态同步 ----------------
    def _url_name(self, url):
        from urllib.parse import urlparse
        try:
            tail = os.path.basename(urlparse(url).path)
        except Exception:
            tail = ""
        tail = os.path.splitext(tail)[0] if tail else ""
        name = tail or texts.MUSIC_LINK_NAME
        return name[:40]

    def _show_current(self):
        index = self.playlist.currentIndex()
        if not (0 <= index < len(self.tracks)):
            return
        name = self.tracks[index]["name"]
        self.title_label.setText(name)
        self.title_label.setToolTip(self.tracks[index]["value"])
        self.setWindowTitle("%s · %s" % (theme.plain(texts.MUSIC_TITLE), name))

    def _on_media_changed(self, media):
        self._show_current()
        if self.player.state() == QMediaPlayer.PlayingState:
            name = self.title_label.text()
            self.notifier.pet_say(texts.MUSIC_NOW.format(name=name), 2200)

    def _on_index_changed(self, index):
        if 0 <= index < self.list_widget.count():
            self.list_widget.blockSignals(True)
            self.list_widget.setCurrentRow(index)
            self.list_widget.blockSignals(False)
        self._save()

    def _on_status(self, status):
        if status == QMediaPlayer.InvalidMedia:
            index = self.playlist.currentIndex()
            is_url = 0 <= index < len(self.tracks) and self.tracks[index]["kind"] == "url"
            self.hint_label.setText(texts.MUSIC_LINK_ERROR if is_url else texts.MUSIC_BAD_FILE)
            if self.playlist.mediaCount() > 1:
                self.playlist.next()
                self.player.play()

    def _on_duration(self, duration):
        self.slider.setRange(0, max(0, duration))
        self._update_time()

    def _on_position(self, position):
        if not self.slider.isSliderDown():
            self.slider.setValue(position)
        self._update_time()

    def _update_time(self):
        self.time_label.setText("%s / %s" % (_fmt(self.player.position()), _fmt(self.player.duration())))

    def _update_play_button(self):
        playing = self.player.state() == QMediaPlayer.PlayingState
        self.play_btn.setText(texts.MUSIC_PAUSE if playing else texts.MUSIC_PLAY)
        theme.fit_button(self.play_btn)

    # ---------------- 存档 ----------------
    def _save(self):
        try:
            store.save("music.json", {
                "mode": self.mode,
                "volume": self.volume.value(),
                "index": max(0, self.playlist.currentIndex()),
                "urls": self.urls,
            })
        except OSError:
            pass

    def showEvent(self, event):
        super().showEvent(event)
        if not self.tracks:
            self._reload()

    def closeEvent(self, event):
        self._save()
        self.hide()
        event.ignore()
