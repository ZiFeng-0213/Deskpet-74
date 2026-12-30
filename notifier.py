# -*- coding: utf-8 -*-
"""统一的提醒通道：优先弹 Windows 系统通知（托盘气泡，Win10/11 会进通知中心），
系统通知不可用时退回桌宠冒泡。番茄钟、定时提醒都走这里，不重复写。"""
from PyQt5.QtWidgets import QSystemTrayIcon

import theme


class Notifier:
    def __init__(self, tray, pet_say):
        self.tray = tray            # QSystemTrayIcon，可能拿不到
        self._pet_say = pet_say     # 桌宠冒泡的回调

    def pet_say(self, text, ms=3500):
        try:
            self._pet_say(text, ms)
        except Exception:
            pass

    def notify(self, title, body, pet_line=None):
        """弹系统通知；pet_line 是同时让桌宠说的一句话。返回是否弹成功。"""
        title = theme.plain(title)
        body = theme.plain(body)
        ok = False
        if self.tray is not None and QSystemTrayIcon.supportsMessages():
            try:
                self.tray.showMessage(title, body, QSystemTrayIcon.Information, 8000)
                ok = True
            except Exception:
                ok = False
        if pet_line:
            self.pet_say(pet_line)
        elif not ok:
            self.pet_say(body)
        return ok
