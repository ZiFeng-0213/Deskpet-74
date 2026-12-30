# -*- coding: utf-8 -*-
"""天气窗口：输入城市查看当前天气和未来三天预报。"""
import datetime

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
)

import store
import texts
import theme
from ui import ThemedWindow
from weather_api import WeatherError, describe, fetch_forecast, geocode


class WeatherWorker(QThread):
    ok = pyqtSignal(dict)
    err = pyqtSignal(object)

    def __init__(self, city=None, coords=None, parent=None):
        super().__init__(parent)
        self.city = city
        self.coords = coords

    def run(self):
        try:
            place = None
            if self.coords is not None:
                lat, lon = self.coords
            else:
                place = geocode(self.city)
                lat, lon = place["latitude"], place["longitude"]
            data = fetch_forecast(lat, lon)
            self.ok.emit({
                "place": place,
                "latitude": lat,
                "longitude": lon,
                "data": data,
            })
        except WeatherError as e:
            self.err.emit(e.args[0] if e.args else ("net", "未知错误"))
        except Exception as e:
            self.err.emit(("net", str(e)))


class WeatherWindow(ThemedWindow):
    def __init__(self):
        super().__init__(texts.WEATHER_TITLE)
        self._worker = None
        self._place = None
        self._build()
        self.setMinimumSize(460, 340)
        self.resize(560, 430)
        self._load_saved()

    # ---------------- 界面 ----------------
    def _build(self):
        row = QHBoxLayout()
        row.setSpacing(8)

        self.city_edit = QLineEdit()
        self.city_edit.setPlaceholderText(texts.WEATHER_CITY_PH)
        theme.fit_input(self.city_edit)
        self.city_edit.returnPressed.connect(lambda: self._query())

        self.query_btn = QPushButton(texts.WEATHER_QUERY)
        self.query_btn.setObjectName("primary")
        theme.fit_button(self.query_btn)
        self.query_btn.clicked.connect(lambda *_: self._query())

        self.refresh_btn = QPushButton(texts.WEATHER_REFRESH)
        theme.fit_button(self.refresh_btn)
        self.refresh_btn.clicked.connect(lambda *_: self._refresh())

        row.addWidget(self.city_edit, 1)
        row.addWidget(self.query_btn)
        row.addWidget(self.refresh_btn)
        self.body.addLayout(row)

        self.city_label = QLabel("")
        self.city_label.setObjectName("songTitle")
        self.city_label.setAlignment(Qt.AlignCenter)
        self.body.addWidget(self.city_label)

        self.current_label = QLabel("")
        self.current_label.setObjectName("bigTimer")
        self.current_label.setAlignment(Qt.AlignCenter)
        self.body.addWidget(self.current_label)

        self.detail_label = QLabel("")
        self.detail_label.setObjectName("muted")
        self.detail_label.setAlignment(Qt.AlignCenter)
        self.detail_label.setWordWrap(True)
        self.body.addWidget(self.detail_label)

        self.day_labels = []
        for _ in range(3):
            label = QLabel("")
            label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            label.setWordWrap(True)
            label.setObjectName("weatherDay")
            self.day_labels.append(label)
            self.body.addWidget(label)

        self.status_label = QLabel(texts.WEATHER_HINT)
        self.status_label.setObjectName("muted")
        self.status_label.setWordWrap(True)
        self.body.addWidget(self.status_label)
        self.body.addStretch(1)

    # ---------------- 数据 ----------------
    def _load_saved(self):
        data = store.load("weather.json", {})
        if not isinstance(data, dict):
            data = {}
        city = str(data.get("city") or "").strip()
        lat = data.get("latitude")
        lon = data.get("longitude")
        if city:
            self.city_edit.setText(city)
        if lat is not None and lon is not None and city:
            self._place = {"name": city, "latitude": lat, "longitude": lon}
            self._fetch(coords=(lat, lon))
        else:
            self.status_label.setText(texts.WEATHER_HINT)

    def _save_place(self, result):
        data = store.load("weather.json", {})
        if not isinstance(data, dict):
            data = {}
        place = result.get("place")
        if place:
            data["city"] = place.get("name") or self.city_edit.text().strip()
            data["latitude"] = place.get("latitude")
            data["longitude"] = place.get("longitude")
        else:
            data["city"] = data.get("city") or self.city_edit.text().strip()
            data["latitude"] = result.get("latitude")
            data["longitude"] = result.get("longitude")
        try:
            store.save("weather.json", data)
        except OSError:
            pass
        self._place = data

    def _query(self):
        city = self.city_edit.text().strip()
        if not city:
            self.status_label.setText(texts.WEATHER_EMPTY)
            return
        self._fetch(city=city)

    def _refresh(self):
        if self._place and self._place.get("latitude") is not None:
            self._fetch(coords=(self._place["latitude"], self._place["longitude"]))
        else:
            self._query()

    def _fetch(self, city=None, coords=None):
        if self._worker is not None and self._worker.isRunning():
            return
        self._busy(True)
        self.status_label.setText(texts.WEATHER_LOADING)
        worker = WeatherWorker(city=city, coords=coords, parent=self)
        worker.ok.connect(self._on_ok)
        worker.err.connect(self._on_err)
        self._worker = worker
        worker.start()

    def _busy(self, busy):
        self.query_btn.setEnabled(not busy)
        self.refresh_btn.setEnabled(not busy)

    # ---------------- 结果 ----------------
    def _on_ok(self, result):
        self._busy(False)
        self._save_place(result)
        place = result.get("place") or self._place or {}
        name = place.get("name") or self.city_edit.text().strip()
        self.city_label.setText(name)

        data = result.get("data") or {}
        cur = data.get("current") or {}
        daily = data.get("daily") or {}
        t = cur.get("temperature_2m")
        desc = describe(cur.get("weather_code"))
        self.current_label.setText(
            texts.WEATHER_CURRENT.format(
                temp=self._fmt_num(t),
                desc=desc,
            ))
        self.detail_label.setText(texts.WEATHER_DETAIL.format(
            feels=self._fmt_num(cur.get("apparent_temperature")),
            humidity=self._fmt_num(cur.get("relative_humidity_2m")),
            wind=self._fmt_num(cur.get("wind_speed_10m")),
        ))

        dates = daily.get("time") or []
        codes = daily.get("weather_code") or []
        tmax = daily.get("temperature_2m_max") or []
        tmin = daily.get("temperature_2m_min") or []
        pops = daily.get("precipitation_probability_max") or []
        for i, label in enumerate(self.day_labels):
            if i >= len(dates):
                label.setText("")
                continue
            date = dates[i]
            try:
                date = date[5:]  # MM-DD
            except Exception:
                pass
            pop = pops[i] if i < len(pops) and pops[i] is not None else None
            label.setText(texts.WEATHER_DAY_LINE.format(
                date=date,
                desc=describe(codes[i] if i < len(codes) else None),
                tmin=self._fmt_num(tmin[i] if i < len(tmin) else None),
                tmax=self._fmt_num(tmax[i] if i < len(tmax) else None),
                pop=("%d" % pop) if pop is not None else "--",
            ))
        self.status_label.setText(
            texts.WEATHER_UPDATED.format(time=datetime.datetime.now().strftime("%H:%M")))

    def _on_err(self, payload):
        self._busy(False)
        try:
            kind, msg = payload
        except Exception:
            kind, msg = "net", str(payload)
        if kind == "city":
            self.status_label.setText(texts.WEATHER_ERR_CITY)
        else:
            self.status_label.setText(texts.WEATHER_ERR_NET.format(err=msg))

    @staticmethod
    def _fmt_num(value):
        if value is None:
            return "--"
        try:
            value = float(value)
        except (TypeError, ValueError):
            return str(value)
        if value == int(value):
            return str(int(value))
        return "%.1f" % value

    def closeEvent(self, event):
        self.hide()
        event.ignore()
