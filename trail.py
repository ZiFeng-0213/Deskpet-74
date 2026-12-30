# -*- coding: utf-8 -*-
"""桌宠拖尾：故障 / 雪花屏残影。

一个透明的全屏覆盖层，在桌宠被拖动或飞出去时记录轨迹点，
画出破碎的桌宠残影、横向撕裂线、雪花噪点和少量乱码字符，随后自动消失。
覆盖层不吃鼠标事件，也不抢焦点；静止后自动隐藏。
"""
import math
import random
import time

from PyQt5.QtCore import QPoint, QPointF, QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QPainter, QPixmap
from PyQt5.QtWidgets import QApplication, QWidget

from ui import enable_mac_tool_window


class GlitchTrailOverlay(QWidget):
    COLORS = (
        QColor("#f4f1ea"),   # 白
        QColor("#d0262f"),   # 红
        QColor("#111011"),   # 黑
        QColor("#35c8ff"),   # 亮蓝（少量）
    )
    COLOR_WEIGHTS = (0.36, 0.34, 0.20, 0.10)
    GLYPHS = ("0x1A", "ERR", "0101", "##", "null", "//", "??", "0xFF", "11", "::")

    def __init__(self, keep_above=None):
        super().__init__(None)
        flags = Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint
        transparent_input = getattr(Qt, "WindowTransparentForInput", None)
        if transparent_input is not None:
            flags |= transparent_input
        self.setWindowFlags(flags)
        enable_mac_tool_window(self)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(Qt.NoFocus)

        self._keep_above = keep_above
        self._ghosts = []
        self._impacts = []
        self._origin = QPoint(0, 0)
        self._last_sample_t = 0.0
        self._last_center = None

        self._tint_cache = {}
        self._font = QFont("Consolas")
        self._font.setPixelSize(10)
        self._font.setBold(True)

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    def _pick_color(self, rng):
        return rng.choices(range(len(self.COLORS)), weights=self.COLOR_WEIGHTS, k=1)[0]

    def _tinted(self, pixmap, color):
        key = (pixmap.cacheKey(), color.rgba())
        cached = self._tint_cache.get(key)
        if cached is not None:
            return cached
        tinted = QPixmap(pixmap.size())
        tinted.fill(Qt.transparent)
        p = QPainter(tinted)
        p.drawPixmap(0, 0, pixmap)
        p.setCompositionMode(QPainter.CompositionMode_SourceIn)
        p.fillRect(tinted.rect(), color)
        p.end()
        if len(self._tint_cache) > 24:
            self._tint_cache.clear()
        self._tint_cache[key] = tinted
        return tinted

    def _ensure_overlay(self, global_point):
        screen = QApplication.screenAt(global_point)
        if screen is None:
            screen = QApplication.primaryScreen()
        if screen is None:
            return None
        geo = screen.availableGeometry()
        moved = self._origin != geo.topLeft()
        if not self.isVisible() or self.geometry() != geo:
            self.setGeometry(geo)
            if moved:
                self._ghosts = []
                self._impacts = []
            self._origin = geo.topLeft()
            if not self.isVisible():
                self.show()
                if self._keep_above is not None:
                    try:
                        self._keep_above.raise_()
                    except RuntimeError:
                        pass
        return self._origin

    # ---------------- 对外 ----------------
    def add_point(self, global_center, pixmap, now=None):
        if pixmap is None or pixmap.isNull():
            return
        now = time.monotonic() if now is None else now
        center = QPointF(global_center)

        if self._last_center is not None:
            dt = now - self._last_sample_t
            dist = math.hypot(center.x() - self._last_center.x(),
                              center.y() - self._last_center.y())
            if dt < 0.034 or dist < 5.0:
                return

        origin = self._ensure_overlay(center.toPoint())
        if origin is None:
            return

        self._last_center = center
        self._last_sample_t = now

        x = center.x() - self._origin.x()
        y = center.y() - self._origin.y()
        w = pixmap.width()
        h = pixmap.height()
        rng = random.Random()
        seed = rng.randrange(1 << 30)
        rng = random.Random(seed)

        # 残影：把桌宠染成红/黑/白/亮蓝，再随机裁几条横带稍微错位
        tint_idx = self._pick_color(rng)
        tinted_pixmap = self._tinted(pixmap, self.COLORS[tint_idx])
        bands = []
        for _ in range(rng.randint(4, 6)):
            bh = rng.randint(18, 56)
            top = rng.randint(0, max(0, h - bh))
            xoff = rng.randint(-30, 30)
            alpha = rng.uniform(0.16, 0.30)
            bands.append((top, bh, xoff, alpha))

        # 雪花噪点
        specks = []
        for _ in range(rng.randint(22, 34)):
            dx = rng.uniform(-w * 0.55, w * 0.55)
            dy = rng.uniform(-h * 0.55, h * 0.55)
            sw = rng.choice((3, 3, 4, 4, 5, 6, 8, 10))
            sh = rng.choice((2, 3, 4, 5))
            ci = self._pick_color(rng)
            alpha = rng.uniform(0.45, 0.90)
            twinkle = rng.uniform(0, 6.28)
            specks.append((dx, dy, sw, sh, ci, alpha, twinkle))

        # 每个残影固定留一点亮蓝，避免随机后完全看不到蓝
        for _ in range(rng.randint(1, 2)):
            dx = rng.uniform(-w * 0.5, w * 0.5)
            dy = rng.uniform(-h * 0.5, h * 0.5)
            specks.append((dx, dy, rng.choice((3, 4, 5, 7)), rng.choice((2, 3, 4)),
                           3, rng.uniform(0.55, 0.9), rng.uniform(0, 6.28)))

        # 横向撕裂线
        bars = []
        for _ in range(rng.randint(2, 4)):
            bw = rng.uniform(w * 0.28, w * 0.78)
            bh = rng.choice((2, 2, 3, 4, 5))
            dx = rng.uniform(-w * 0.38, w * 0.38) - bw / 2.0
            dy = rng.uniform(-h * 0.42, h * 0.42)
            ci = self._pick_color(rng)
            alpha = rng.uniform(0.55, 0.85)
            bars.append((dx, dy, bw, bh, ci, alpha))

        # 乱码小字
        glyphs = []
        for _ in range(rng.randint(2, 3)):
            text = rng.choice(self.GLYPHS)
            gx = rng.uniform(-w * 0.40, w * 0.40)
            gy = rng.uniform(-h * 0.35, h * 0.35)
            ci = self._pick_color(rng)
            alpha = rng.uniform(0.55, 0.90)
            glyphs.append((gx, gy, text, ci, alpha))

        self._ghosts.append({
            "born": now,
            "x": x,
            "y": y,
            "w": w,
            "h": h,
            "ttl": rng.uniform(0.52, 0.78),
            "pixmap": tinted_pixmap,
            "bands": bands,
            "specks": specks,
            "bars": bars,
            "glyphs": glyphs,
        })
        if len(self._ghosts) > 16:
            self._ghosts = self._ghosts[-16:]
        if not self._timer.isActive():
            self._timer.start()
        self.update()

    def add_impact(self, global_point, kind="ground", strength=1.0, now=None):
        """落地 / 撞墙冲击：在碰撞点炸开雪花碎片和横向撕裂线。"""
        now = time.monotonic() if now is None else now
        origin = self._ensure_overlay(global_point)
        if origin is None:
            return
        x = global_point.x() - origin.x()
        y = global_point.y() - origin.y()
        strength = max(0.15, min(1.0, float(strength)))
        rng = random.Random()

        shards = []
        n = rng.randint(7, 10) + int(6 * strength)
        for _ in range(n):
            ci = self._pick_color(rng)
            life = rng.uniform(0.28, 0.50)
            if kind in ("left", "right"):
                inward = 1.0 if kind == "left" else -1.0
                vx = inward * rng.uniform(40, 220) * (0.6 + 0.5 * strength)
                vy = rng.uniform(-170, 170)
                gravity = 260.0
            else:
                vx = rng.uniform(-230, 230) * (0.5 + 0.5 * strength)
                vy = rng.uniform(-260, -30)
                gravity = 520.0
            shards.append((vx, vy, rng.choice((2, 2, 3, 4, 5, 7)), rng.choice((2, 2, 3, 4)),
                           ci, life, gravity, rng.uniform(0, 6.28)))
        # 保证有少量亮蓝
        for _ in range(rng.randint(1, 2)):
            inward = (1.0 if kind == "left" else -1.0) if kind in ("left", "right") else 1.0
            vx = inward * rng.uniform(60, 190)
            vy = rng.uniform(-230, -40) if kind not in ("left", "right") else rng.uniform(-150, 150)
            gravity = 260.0 if kind in ("left", "right") else 520.0
            shards.append((vx, vy, rng.choice((3, 4, 5, 6)), rng.choice((2, 3, 4)),
                           3, rng.uniform(0.32, 0.48), gravity, rng.uniform(0, 6.28)))

        lines = []
        for i in range(3 if strength >= 0.7 else 2):
            ci = 0 if i == 0 else self._pick_color(rng)
            lines.append((ci, rng.uniform(0.35, 0.85), rng.uniform(0.45, 0.75)))

        self._impacts.append({
            "born": now,
            "x": x,
            "y": y,
            "kind": kind,
            "strength": strength,
            "ttl": 0.40 + 0.14 * strength,
            "shards": shards,
            "lines": lines,
        })
        if len(self._impacts) > 8:
            self._impacts = self._impacts[-8:]
        if not self._timer.isActive():
            self._timer.start()
        self.update()

    def add_idle(self, global_center, pixmap, now=None):
        """待机信号不稳：短促地抖出一小片错位横带和噪点。"""
        if pixmap is None or pixmap.isNull():
            return
        now = time.monotonic() if now is None else now
        origin = self._ensure_overlay(global_center)
        if origin is None:
            return
        x = global_center.x() - origin.x()
        y = global_center.y() - origin.y()
        w = pixmap.width()
        h = pixmap.height()
        rng = random.Random()
        tint_idx = self._pick_color(rng)
        tinted = self._tinted(pixmap, self.COLORS[tint_idx])
        bands = []
        for _ in range(rng.randint(2, 3)):
            bh = rng.randint(16, 44)
            top = rng.randint(0, max(0, h - bh))
            bands.append((top, bh, rng.randint(-16, 16), rng.uniform(0.16, 0.28)))
        specks = []
        for _ in range(rng.randint(8, 14)):
            specks.append((
                rng.uniform(-w * 0.5, w * 0.5), rng.uniform(-h * 0.5, h * 0.5),
                rng.choice((3, 3, 4, 5, 6)), rng.choice((2, 3, 4)),
                self._pick_color(rng), rng.uniform(0.45, 0.85), rng.uniform(0, 6.28),
            ))
        specks.append((
            rng.uniform(-w * 0.45, w * 0.45), rng.uniform(-h * 0.45, h * 0.45),
            rng.choice((3, 4, 5)), rng.choice((2, 3)), 3, rng.uniform(0.55, 0.85),
            rng.uniform(0, 6.28),
        ))
        bars = []
        for _ in range(rng.randint(1, 2)):
            bw = rng.uniform(w * 0.25, w * 0.6)
            bars.append((
                rng.uniform(-w * 0.35, w * 0.35) - bw / 2.0, rng.uniform(-h * 0.38, h * 0.38),
                bw, rng.choice((2, 3, 4)), self._pick_color(rng), rng.uniform(0.5, 0.8),
            ))
        glyphs = [(
            rng.uniform(-w * 0.35, w * 0.35), rng.uniform(-h * 0.3, h * 0.3),
            rng.choice(self.GLYPHS), self._pick_color(rng), rng.uniform(0.5, 0.8),
        )]
        self._ghosts.append({
            "born": now, "x": x, "y": y, "w": w, "h": h,
            "ttl": rng.uniform(0.22, 0.32), "pixmap": tinted,
            "bands": bands, "specks": specks, "bars": bars, "glyphs": glyphs,
        })
        if len(self._ghosts) > 16:
            self._ghosts = self._ghosts[-16:]
        if not self._timer.isActive():
            self._timer.start()
        self.update()

    def clear(self):
        self._ghosts = []
        self._impacts = []
        self._timer.stop()
        self._last_center = None
        self.hide()

    # ---------------- 动画 ----------------
    def _tick(self):
        now = time.monotonic()
        self._ghosts = [g for g in self._ghosts if now - g["born"] < g["ttl"]]
        self._impacts = [e for e in self._impacts if now - e["born"] < e["ttl"]]
        if not self._ghosts and not self._impacts:
            self._timer.stop()
            self.hide()
            self._last_center = None
            return
        self.update()

    def paintEvent(self, event):
        if not self._ghosts and not self._impacts:
            return
        now = time.monotonic()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)

        for g in self._ghosts:
            age = now - g["born"]
            t = max(0.0, min(1.0, age / g["ttl"]))
            fade = (1.0 - t) ** 1.35
            if fade <= 0.0:
                continue
            cx = g["x"]
            cy = g["y"]
            w = g["w"]
            h = g["h"]

            # 桌宠图片的破碎横带
            for top, bh, xoff, alpha in g["bands"]:
                painter.setOpacity(max(0.0, min(1.0, alpha * fade)))
                target = QRectF(cx - w / 2.0 + xoff, cy - h / 2.0 + top, w, bh)
                source = QRectF(0, top, w, bh)
                painter.drawPixmap(target, g["pixmap"], source)

            # 撕裂线
            for dx, dy, bw, bh, ci, alpha in g["bars"]:
                painter.setOpacity(max(0.0, min(1.0, alpha * fade)))
                painter.fillRect(QRectF(cx + dx, cy + dy, bw, bh), self.COLORS[ci])

            # 雪花噪点
            for dx, dy, sw, sh, ci, alpha, twinkle in g["specks"]:
                tw = 0.65 + 0.35 * math.sin(now * 18.0 + twinkle)
                painter.setOpacity(max(0.0, min(1.0, alpha * fade * tw)))
                px = cx + dx + math.sin(now * 25.0 + twinkle) * (2.0 + t * 4.0)
                py = cy + dy + math.cos(now * 17.0 + twinkle) * (1.5 + t * 2.0)
                painter.fillRect(QRectF(px, py, sw, sh), self.COLORS[ci])

            # 乱码
            painter.setFont(self._font)
            for gx, gy, text, ci, alpha in g["glyphs"]:
                painter.setOpacity(max(0.0, min(1.0, alpha * fade)))
                painter.setPen(self.COLORS[ci])
                painter.drawText(QPointF(cx + gx, cy + gy), text)

        # 落地 / 撞墙冲击
        for e in self._impacts:
            age = now - e["born"]
            t = max(0.0, min(1.0, age / e["ttl"]))
            fade = (1.0 - t) ** 1.4
            if fade <= 0.0:
                continue
            cx = e["x"]
            cy = e["y"]
            strength = e["strength"]
            kind = e["kind"]

            for ci, width_factor, alpha in e["lines"]:
                painter.setOpacity(max(0.0, min(1.0, alpha * fade)))
                extent = 30.0 + (90.0 + 120.0 * strength) * t
                bw = 2.0 + 2.0 * width_factor
                if kind in ("left", "right"):
                    painter.fillRect(QRectF(cx - bw / 2.0, cy - extent, bw, extent * 2.0),
                                     self.COLORS[ci])
                else:
                    painter.fillRect(QRectF(cx - extent, cy - bw / 2.0, extent * 2.0, bw),
                                     self.COLORS[ci])

            for vx, vy, sw, sh, ci, life, gravity, twinkle in e["shards"]:
                if t * e["ttl"] > life:
                    continue
                local_t = t * e["ttl"]
                life_t = max(0.001, life)
                life_fade = max(0.0, 1.0 - local_t / life_t)
                tw = 0.7 + 0.3 * math.sin(now * 22.0 + twinkle)
                painter.setOpacity(max(0.0, min(1.0, life_fade * tw)))
                px = cx + vx * local_t
                py = cy + vy * local_t + 0.5 * gravity * local_t * local_t
                painter.fillRect(QRectF(px - sw / 2.0, py - sh / 2.0, sw, sh),
                                 self.COLORS[ci])

        painter.setOpacity(1.0)
        painter.end()
