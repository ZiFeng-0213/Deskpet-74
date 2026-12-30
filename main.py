# -*- coding: utf-8 -*-
"""齐斯桌面宠物 总控：本地账号登录/注册、开关桌宠、外观设置。

桌宠在独立进程（pet_app.py）里运行：关闭总控不会关掉桌宠；
桌宠托盘菜单里有「打开总控」，再次运行本程序也会唤起已打开的总控。
"""
import os
import shutil
import subprocess
import sys
import time

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFontDatabase, QIcon
from PyQt5.QtNetwork import QTcpServer, QHostAddress
from PyQt5.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QFileDialog, QFrame,
    QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QPushButton, QSpinBox, QStackedWidget, QVBoxLayout, QWidget
)

import accounts
import dialogs
import store
import texts
import theme
from store import resource_path

PET_PORT = int(os.environ.get("DESKPET_PUBLIC_PET_PORT", "47821") or 47821)
CTRL_PORT = int(os.environ.get("DESKPET_PUBLIC_CTRL_PORT", "47822") or 47822)

AUTH_ERROR_KEYS = {
    "empty_username": "AUTH_ERR_EMPTY_USER",
    "bad_username": "AUTH_ERR_BAD_USER",
    "user_exists": "AUTH_ERR_USER_EXISTS",
    "empty_password": "AUTH_ERR_EMPTY_PASS",
    "bad_login": "AUTH_ERR_BAD_LOGIN",
}


def _port_send(port, message, timeout=0.4):
    import socket
    try:
        sock = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    except OSError:
        return False
    try:
        if message:
            sock.sendall(str(message).encode("utf-8"))
    except OSError:
        return False
    finally:
        try:
            sock.close()
        except OSError:
            pass
    return True


def pet_running(timeout=0.25):
    return _port_send(PET_PORT, "", timeout=timeout)


def pet_command(message, timeout=0.5):
    return _port_send(PET_PORT, message, timeout=timeout)


def control_command(message="show", timeout=0.4):
    return _port_send(CTRL_PORT, message, timeout=timeout)


class ControlWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("controlRoot")
        self.setWindowTitle(texts.CONTROL_TITLE)
        icon_path = resource_path("normal.jpg")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.user = None
        self._auth_mode = "login"
        self._pet_proc = None
        self._loading_appearance = False

        self.setMinimumSize(820, 620)
        self.resize(980, 680)

        self._build_root()

        self._pet_timer = QTimer(self)
        self._pet_timer.setInterval(2000)
        self._pet_timer.timeout.connect(self._refresh_pet_status)
        self._pet_timer.start()

        self._auto_login()

    # ======================== 顶层结构 ========================
    def _build_root(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.root_stack = QStackedWidget()
        self.auth_page = self._build_auth_page()
        self.main_page = self._build_main_page()
        self.root_stack.addWidget(self.auth_page)
        self.root_stack.addWidget(self.main_page)
        root.addWidget(self.root_stack)
        self.root_stack.setCurrentIndex(0)

    # ======================== 登录 / 注册 ========================
    def _build_auth_page(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.addStretch(1)

        card = QFrame()
        card.setObjectName("card")
        card.setMinimumWidth(560)
        card.setMaximumWidth(660)
        outer.addWidget(card, 0, Qt.AlignHCenter)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(40, 32, 40, 30)
        lay.setSpacing(12)

        title = QLabel(texts.CONTROL_TITLE)
        title.setObjectName("songTitle")
        title.setAlignment(Qt.AlignCenter)
        lay.addWidget(title)

        tabs = QHBoxLayout()
        tabs.setSpacing(4)
        self.auth_group = QButtonGroup(self)
        self.auth_group.setExclusive(True)
        self.auth_tab_login = QPushButton(texts.LOGIN_TAB_LOGIN)
        self.auth_tab_register = QPushButton(texts.LOGIN_TAB_REGISTER)
        for i, btn in enumerate((self.auth_tab_login, self.auth_tab_register)):
            btn.setObjectName("tabBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            self.auth_group.addButton(btn, i)
            tabs.addWidget(btn)
        self.auth_tab_login.setChecked(True)
        tabs.addStretch(1)
        lay.addLayout(tabs)

        lay.addWidget(self._muted_label(texts.LOGIN_USERNAME))
        self.auth_user_edit = QLineEdit()
        self.auth_user_edit.setPlaceholderText(texts.LOGIN_USERNAME)
        theme.fit_input(self.auth_user_edit, min_height=42)
        lay.addWidget(self.auth_user_edit)

        lay.addWidget(self._muted_label(texts.LOGIN_PASSWORD))
        self.auth_pass_edit = QLineEdit()
        self.auth_pass_edit.setPlaceholderText(texts.LOGIN_PASSWORD)
        self.auth_pass_edit.setEchoMode(QLineEdit.Password)
        theme.fit_input(self.auth_pass_edit, min_height=42)
        lay.addWidget(self.auth_pass_edit)

        self.auth_confirm_label = self._muted_label(texts.LOGIN_PASSWORD2)
        lay.addWidget(self.auth_confirm_label)
        self.auth_confirm_edit = QLineEdit()
        self.auth_confirm_edit.setPlaceholderText(texts.LOGIN_PASSWORD2)
        self.auth_confirm_edit.setEchoMode(QLineEdit.Password)
        theme.fit_input(self.auth_confirm_edit, min_height=42)
        lay.addWidget(self.auth_confirm_edit)

        self.auth_remember = QCheckBox(texts.LOGIN_REMEMBER)
        lay.addWidget(self.auth_remember)

        self.auth_submit_btn = QPushButton(texts.LOGIN_SUBMIT)
        self.auth_submit_btn.setObjectName("primary")
        theme.fit_button(self.auth_submit_btn)
        self.auth_submit_btn.setCursor(Qt.PointingHandCursor)
        lay.addWidget(self.auth_submit_btn)

        self.auth_status = QLabel("")
        self.auth_status.setObjectName("muted")
        self.auth_status.setWordWrap(True)
        lay.addWidget(self.auth_status)

        self.auth_first_hint = QLabel(texts.LOGIN_FIRST_HINT)
        self.auth_first_hint.setObjectName("muted")
        self.auth_first_hint.setWordWrap(True)
        lay.addWidget(self.auth_first_hint)

        outer.addStretch(1)

        self.auth_tab_login.clicked.connect(lambda *_: self._set_auth_mode("login"))
        self.auth_tab_register.clicked.connect(lambda *_: self._set_auth_mode("register"))
        self.auth_submit_btn.clicked.connect(lambda *_: self._submit_auth())
        self.auth_user_edit.returnPressed.connect(lambda *_: self._submit_auth())
        self.auth_pass_edit.returnPressed.connect(lambda *_: self._submit_auth())
        self.auth_confirm_edit.returnPressed.connect(lambda *_: self._submit_auth())
        return page

    @staticmethod
    def _muted_label(text):
        label = QLabel(text)
        label.setObjectName("muted")
        return label

    def _set_auth_mode(self, mode):
        self._auth_mode = "register" if mode == "register" else "login"
        is_reg = self._auth_mode == "register"
        self.auth_tab_login.setChecked(not is_reg)
        self.auth_tab_register.setChecked(is_reg)
        self.auth_confirm_label.setVisible(is_reg)
        self.auth_confirm_edit.setVisible(is_reg)
        self.auth_submit_btn.setText(texts.REGISTER_SUBMIT if is_reg else texts.LOGIN_SUBMIT)
        self.auth_confirm_edit.clear()
        self.auth_status.setText("")

    def _submit_auth(self):
        username = self.auth_user_edit.text().strip()
        password = self.auth_pass_edit.text()
        if not username:
            self.auth_status.setText(texts.AUTH_ERR_EMPTY_USER)
            return
        if self._auth_mode == "login":
            user, err = accounts.login(username, password)
        else:
            if password != self.auth_confirm_edit.text():
                self.auth_status.setText(texts.AUTH_ERR_PASS_MISMATCH)
                return
            user, err = accounts.register(username, password)
        if err:
            key = AUTH_ERROR_KEYS.get(err)
            self.auth_status.setText(getattr(texts, key) if key else texts.AUTH_ERR_UNKNOWN)
            return
        if self.auth_remember.isChecked():
            accounts.remember(user["id"])
        else:
            accounts.clear_remember()
        self.auth_pass_edit.clear()
        self.auth_confirm_edit.clear()
        self.auth_status.setText("")
        self._enter_user(user)

    def _auto_login(self):
        user = accounts.remembered_user()
        if user:
            self._enter_user(user)
            return
        if not accounts.has_accounts():
            self._set_auth_mode("register")
            self.auth_first_hint.setVisible(True)
        else:
            self._set_auth_mode("login")
            self.auth_first_hint.setVisible(False)
        self.root_stack.setCurrentIndex(0)

    # ======================== 主页面 ========================
    def _build_main_page(self):
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(18, 16, 18, 18)
        lay.setSpacing(16)

        left = QVBoxLayout()
        left.setSpacing(10)
        side_title = QLabel(texts.CONTROL_TITLE)
        side_title.setObjectName("songTitle")
        side_title.setWordWrap(True)
        left.addWidget(side_title)

        self.nav = QListWidget()
        self.nav.setMinimumWidth(170)
        self.nav.setMaximumWidth(200)
        self.nav.setSpacing(2)
        for title in (texts.PET_PAGE_TITLE, texts.ACCOUNT_PAGE_TITLE,
                      texts.APPEARANCE_TITLE):
            self.nav.addItem(title)
        self.nav.currentRowChanged.connect(self._on_nav)
        left.addWidget(self.nav, 1)
        lay.addLayout(left)

        self.page_stack = QStackedWidget()
        self.pet_page = self._build_pet_page()
        self.account_page = self._build_account_page()
        self.appearance_page = self._build_appearance_page()
        for w in (self.pet_page, self.account_page, self.appearance_page):
            self.page_stack.addWidget(w)
        lay.addWidget(self.page_stack, 1)
        return page

    def _on_nav(self, row):
        if not (0 <= row < self.page_stack.count()):
            return
        self.page_stack.setCurrentIndex(row)
        if row == 0:
            self._refresh_pet_status()
        elif row == 1:
            self._refresh_account_page()
        elif row == 2:
            self._load_appearance_page()

    def _page_title(self, text):
        label = QLabel(text)
        label.setObjectName("songTitle")
        return label

    # ---------------- 桌宠页 ----------------
    def _build_pet_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(8, 4, 8, 8)
        lay.setSpacing(12)

        lay.addWidget(self._page_title(texts.PET_PAGE_TITLE))
        self.pet_status_label = QLabel(texts.PET_STATUS_OFF)
        self.pet_status_label.setObjectName("bodyText")
        lay.addWidget(self.pet_status_label)

        btns = QHBoxLayout()
        btns.setSpacing(10)
        self.pet_start_btn = QPushButton(texts.PET_START)
        self.pet_start_btn.setObjectName("primary")
        self.pet_stop_btn = QPushButton(texts.PET_STOP)
        for b in (self.pet_start_btn, self.pet_stop_btn):
            theme.fit_button(b)
            b.setCursor(Qt.PointingHandCursor)
        self.pet_start_btn.clicked.connect(lambda *_: self._start_pet())
        self.pet_stop_btn.clicked.connect(lambda *_: self._stop_pet())
        btns.addWidget(self.pet_start_btn)
        btns.addWidget(self.pet_stop_btn)
        btns.addStretch(1)
        lay.addLayout(btns)

        hint = self._muted_label(texts.PET_PAGE_HINT)
        hint.setWordWrap(True)
        lay.addWidget(hint)
        lay.addStretch(1)
        return page

    def _refresh_pet_status(self):
        if not hasattr(self, "pet_status_label"):
            return
        try:
            running = pet_running()
        except Exception:
            running = False
        self.pet_status_label.setText(
            texts.PET_STATUS_ON if running else texts.PET_STATUS_OFF)
        self.pet_start_btn.setEnabled(not running and self.user is not None)
        self.pet_stop_btn.setEnabled(running)

    def _start_pet(self):
        if self.user is None:
            return
        if pet_running():
            self._refresh_pet_status()
            return
        if getattr(sys, "frozen", False):
            args = [sys.executable, "--pet", "--user", self.user["id"]]
        else:
            pet_py = os.path.join(store.app_dir(), "pet_app.py")
            if not os.path.exists(pet_py):
                self.pet_status_label.setText(texts.PET_START_MISSING)
                return
            args = [sys.executable, pet_py, "--user", self.user["id"]]
        kwargs = {"cwd": store.app_dir()}
        if os.name == "nt":
            kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
        try:
            self._pet_proc = subprocess.Popen(args, **kwargs)
        except Exception as e:
            self.pet_status_label.setText(texts.PET_START_FAIL.format(err=e))
            return
        QTimer.singleShot(600, self._refresh_pet_status)

    def _stop_pet(self):
        try:
            if pet_running():
                pet_command("quit")
                for _ in range(24):
                    if not pet_running():
                        break
                    QApplication.processEvents()
                    time.sleep(0.05)
        except Exception:
            pass
        self._pet_proc = None
        self._refresh_pet_status()

    # ---------------- 账号页 ----------------
    def _build_account_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(8, 4, 8, 8)
        lay.setSpacing(12)

        lay.addWidget(self._page_title(texts.ACCOUNT_PAGE_TITLE))
        self.account_user_label = QLabel("")
        self.account_user_label.setObjectName("bodyText")
        lay.addWidget(self.account_user_label)

        self.account_dir_label = QLabel("")
        self.account_dir_label.setObjectName("muted")
        self.account_dir_label.setWordWrap(True)
        lay.addWidget(self.account_dir_label)

        hint = self._muted_label(texts.ACCOUNT_PAGE_HINT)
        hint.setWordWrap(True)
        lay.addWidget(hint)

        self.logout_btn = QPushButton(texts.ACCOUNT_LOGOUT)
        theme.fit_button(self.logout_btn)
        self.logout_btn.setCursor(Qt.PointingHandCursor)
        self.logout_btn.clicked.connect(lambda *_: self._logout())
        row = QHBoxLayout()
        row.addWidget(self.logout_btn)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addStretch(1)
        return page

    def _refresh_account_page(self):
        if self.user is None:
            return
        self.account_user_label.setText(
            texts.ACCOUNT_LOGGED_IN.format(username=self.user.get("username", "")))
        self.account_dir_label.setText(
            texts.ACCOUNT_DATA_DIR.format(path=store.DATA_DIR))

    # ---------------- 外观页 ----------------
    def _build_appearance_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(8, 4, 8, 8)
        lay.setSpacing(10)

        lay.addWidget(self._page_title(texts.APPEARANCE_TITLE))

        lay.addWidget(self._muted_label(texts.APPEARANCE_FONT_SIZE))
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(theme.MIN_FONT_SIZE, theme.MAX_FONT_SIZE)
        self.font_size_spin.setSuffix(" px")
        theme.fit_input(self.font_size_spin, min_width=110)
        self.font_size_spin.valueChanged.connect(lambda *_: self._on_appearance_changed())
        lay.addWidget(self.font_size_spin)

        lay.addWidget(self._muted_label(texts.APPEARANCE_FONT))
        font_row = QHBoxLayout()
        font_row.setSpacing(8)
        self.font_combo = QComboBox()
        theme.fit_input(self.font_combo)
        self.font_combo.currentIndexChanged.connect(lambda *_: self._on_appearance_changed())
        self.import_font_btn = QPushButton(texts.APPEARANCE_FONT_IMPORT)
        theme.fit_button(self.import_font_btn)
        self.import_font_btn.setCursor(Qt.PointingHandCursor)
        self.import_font_btn.clicked.connect(lambda *_: self._import_font())
        font_row.addWidget(self.font_combo, 1)
        font_row.addWidget(self.import_font_btn)
        lay.addLayout(font_row)

        lay.addWidget(self._muted_label(texts.APPEARANCE_THEME))
        self.theme_combo = QComboBox()
        self.theme_combo.addItem(texts.APPEARANCE_THEME_CREAM, "cream")
        self.theme_combo.addItem(texts.APPEARANCE_THEME_DARK, "dark")
        theme.fit_input(self.theme_combo)
        self.theme_combo.currentIndexChanged.connect(lambda *_: self._on_appearance_changed())
        lay.addWidget(self.theme_combo)

        hint = self._muted_label(texts.APPEARANCE_HINT)
        hint.setWordWrap(True)
        lay.addWidget(hint)

        self.preview_label = QLabel(texts.APPEARANCE_PREVIEW)
        self.preview_label.setObjectName("bodyText")
        self.preview_label.setWordWrap(True)
        lay.addWidget(self.preview_label)

        self.appearance_status = QLabel("")
        self.appearance_status.setObjectName("muted")
        self.appearance_status.setWordWrap(True)
        lay.addWidget(self.appearance_status)
        lay.addStretch(1)
        return page

    def _load_appearance_page(self):
        if self.user is None:
            return
        settings = store.load("settings.json", {})
        if not isinstance(settings, dict):
            settings = {}
        self._loading_appearance = True
        try:
            try:
                size = int(settings.get("font_size", theme.DEFAULT_FONT_SIZE))
            except (TypeError, ValueError):
                size = theme.DEFAULT_FONT_SIZE
            self.font_size_spin.setValue(max(theme.MIN_FONT_SIZE, min(theme.MAX_FONT_SIZE, size)))

            current_family = str(settings.get("font_family", "") or "")
            self.font_combo.blockSignals(True)
            self.font_combo.clear()
            self.font_combo.addItem(texts.APPEARANCE_FONT_DEFAULT, "")
            families = QFontDatabase().families()
            for fam in families:
                self.font_combo.addItem(fam, fam)
            idx = self.font_combo.findData(current_family)
            if idx < 0 and current_family:
                self.font_combo.addItem(current_family, current_family)
                idx = self.font_combo.findData(current_family)
            self.font_combo.setCurrentIndex(idx if idx >= 0 else 0)
            self.font_combo.blockSignals(False)

            theme_name = str(settings.get("theme", "cream") or "cream")
            self.theme_combo.blockSignals(True)
            t_idx = self.theme_combo.findData(theme_name)
            self.theme_combo.setCurrentIndex(t_idx if t_idx >= 0 else 0)
            self.theme_combo.blockSignals(False)
            self.appearance_status.setText("")
        finally:
            self._loading_appearance = False

    def _save_settings(self, **values):
        settings = store.load("settings.json", {})
        if not isinstance(settings, dict):
            settings = {}
        settings.update(values)
        try:
            store.save("settings.json", settings)
        except OSError:
            pass

    def _on_appearance_changed(self):
        if self._loading_appearance or self.user is None:
            return
        family = self.font_combo.currentData()
        self._save_settings(
            font_size=int(self.font_size_spin.value()),
            font_family=str(family or ""),
            theme=str(self.theme_combo.currentData() or "cream"),
        )
        app = QApplication.instance()
        if app is not None:
            theme.apply(app)
        try:
            if pet_running():
                pet_command("reload")
        except Exception:
            pass
        self.appearance_status.setText(texts.APPEARANCE_SAVED)

    def _import_font(self):
        if self.user is None:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, texts.APPEARANCE_FONT_IMPORT, "", "字体文件 (*.ttf *.otf *.ttc)")
        if not path:
            return
        fid = QFontDatabase.addApplicationFont(path)
        families = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
        if not families:
            self.appearance_status.setText(texts.APPEARANCE_FONT_FAIL)
            return
        family = families[0]
        try:
            fonts_dir = os.path.join(store.DATA_DIR, "fonts")
            os.makedirs(fonts_dir, exist_ok=True)
            dest = os.path.join(fonts_dir, os.path.basename(path))
            if os.path.abspath(path) != os.path.abspath(dest):
                shutil.copy2(path, dest)
        except OSError:
            dest = path
        self._save_settings(font_family=family, font_file=dest)
        app = QApplication.instance()
        if app is not None:
            theme.apply(app)
        try:
            if pet_running():
                pet_command("reload")
        except Exception:
            pass
        self._load_appearance_page()
        idx = self.font_combo.findData(family)
        if idx >= 0:
            self._loading_appearance = True
            self.font_combo.setCurrentIndex(idx)
            self._loading_appearance = False
        self.appearance_status.setText(texts.APPEARANCE_FONT_IMPORTED.format(family=family))

    # ======================== 账号切换 ========================
    def _enter_user(self, user):
        owner = store.load_base("pet_owner.json", {})
        owner_id = owner.get("user_id") if isinstance(owner, dict) else ""
        try:
            if pet_running() and owner_id and owner_id != user.get("id"):
                pet_command("quit")
        except Exception:
            pass

        store.set_user(user["id"])
        self.user = user
        app = QApplication.instance()
        if app is not None:
            theme.apply(app)
        self._load_appearance_page()
        self._refresh_account_page()
        self._refresh_pet_status()
        self.auth_first_hint.setVisible(False)
        self.root_stack.setCurrentIndex(1)
        self.nav.setCurrentRow(0)

    def _logout(self):
        if not dialogs.ask_yes_no(self, texts.ACCOUNT_PAGE_TITLE, texts.LOGOUT_CONFIRM):
            return
        self._stop_pet()
        accounts.clear_remember()
        store.set_user("")
        self.user = None
        app = QApplication.instance()
        if app is not None:
            theme.apply(app)
        self.auth_user_edit.clear()
        self.auth_pass_edit.clear()
        self.auth_confirm_edit.clear()
        self.auth_status.setText("")
        self.auth_remember.setChecked(False)
        self.auth_first_hint.setVisible(not accounts.has_accounts())
        self.root_stack.setCurrentIndex(0)
        self._set_auth_mode("login" if accounts.has_accounts() else "register")

    def closeEvent(self, event):
        # 关闭总控不关闭桌宠，桌宠进程继续独立运行
        self._pet_timer.stop()
        event.accept()


# ======================== 主程序 ========================
def main():
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(True)

    # 只允许一个总控窗口；第二次启动时唤起已打开的窗口
    if control_command("show"):
        return

    theme.apply(app)
    win = ControlWindow()

    server = QTcpServer()
    def on_connection():
        while server.hasPendingConnections():
            sock = server.nextPendingConnection()
            try:
                sock.readAll()
                sock.disconnectFromHost()
            except Exception:
                pass
            win.showNormal()
            win.raise_()
            win.activateWindow()
    server.newConnection.connect(on_connection)
    if not server.listen(QHostAddress.LocalHost, CTRL_PORT):
        pass
    win._control_server = server

    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
