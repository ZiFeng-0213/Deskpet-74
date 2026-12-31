# -*- coding: utf-8 -*-
"""数据读写：基础 data/ 目录 + 按账号隔离的 data/users/<id>/ 目录，纯 JSON。"""
import json
import os
import sys
import time


def app_dir():
    """程序所在目录（打包后是 exe 所在目录，否则是模块所在目录）。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(rel):
    """资源文件（图片、字体）的绝对路径。打包后从 _MEIPASS 取。"""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, rel)
    return os.path.join(app_dir(), rel)


APP_NAME = "齐斯桌面宠物"


def _mac_app_support_dir():
    """macOS 的 Application Support 目录（.app 包内不可写）。"""
    return os.path.join(
        os.path.expanduser("~"), "Library", "Application Support", APP_NAME)


def _linux_data_dir():
    """Linux 的 XDG 数据目录。"""
    base = os.environ.get("XDG_DATA_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, APP_NAME)


def data_root():
    """账号 / 设置等数据的根目录。"""
    if sys.platform == "darwin":
        return _mac_app_support_dir()
    if sys.platform.startswith("linux"):
        return _linux_data_dir()
    return app_dir()


def music_dir():
    """音乐播放器使用的 music 文件夹。"""
    if sys.platform == "darwin":
        folder = os.path.join(_mac_app_support_dir(), "music")
    elif sys.platform.startswith("linux"):
        folder = os.path.join(_linux_data_dir(), "music")
    else:
        folder = os.path.join(app_dir(), "music")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        pass
    return folder


BASE_DATA_DIR = os.path.join(data_root(), "data")
DATA_DIR = BASE_DATA_DIR
USER_ID = ""


def set_user(user_id):
    """切换当前账号的数据目录；user_id 为空则回到基础目录。"""
    global DATA_DIR, USER_ID
    USER_ID = str(user_id or "")
    if USER_ID:
        DATA_DIR = os.path.join(BASE_DATA_DIR, "users", USER_ID)
    else:
        DATA_DIR = BASE_DATA_DIR
    os.makedirs(DATA_DIR, exist_ok=True)
    return DATA_DIR


def _path(name, base=False):
    d = BASE_DATA_DIR if base else DATA_DIR
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)


def load(name, default, base=False):
    try:
        with open(_path(name, base), "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(name, obj, base=False):
    """先写临时文件再替换，避免写到一半断电把原数据写坏。"""
    path = _path(name, base)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def load_base(name, default):
    return load(name, default, base=True)


def save_base(name, obj):
    save(name, obj, base=True)


def new_id():
    return int(time.time() * 1000)
