# -*- coding: utf-8 -*-
"""碎纸机：把文件移到回收站，或永久删除。只处理普通文件，不递归文件夹。"""
import ctypes
import datetime
import os
import shutil
import sys
import urllib.parse


def _win_recycle_bin(path):
    """Windows 下用 SHFileOperationW 把文件移到回收站，返回错误文本或 None。"""
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("wFunc", wintypes.UINT),
            ("pFrom", wintypes.LPCWSTR),
            ("pTo", wintypes.LPCWSTR),
            ("fFlags", wintypes.WORD),
            ("fAnyOperationsAborted", wintypes.BOOL),
            ("hNameMappings", wintypes.LPVOID),
            ("lpszProgressTitle", wintypes.LPCWSTR),
        ]

    FOF_ALLOWUNDO = 0x0040
    FOF_NOCONFIRMATION = 0x0010
    FOF_SILENT = 0x0004
    FOF_NOERRORUI = 0x0400

    buf = ctypes.create_unicode_buffer(path + "\0\0")
    op = SHFILEOPSTRUCTW()
    op.hwnd = None
    op.wFunc = 3  # FO_DELETE
    op.pFrom = ctypes.cast(buf, wintypes.LPCWSTR)
    op.pTo = None
    op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    try:
        res = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    except Exception as e:
        return str(e)
    if res != 0:
        return "移到回收站失败（代码 %s）" % res
    if op.fAnyOperationsAborted:
        return "操作已取消"
    if os.path.exists(path):
        return "文件还在，可能被占用"
    return None



def _mac_trash(path):
    """macOS：把文件移动到 ~/.Trash，重名时自动加序号。"""
    trash = os.path.expanduser("~/.Trash")
    try:
        os.makedirs(trash, exist_ok=True)
    except OSError as e:
        return str(e)
    base = os.path.basename(path)
    stem, ext = os.path.splitext(base)
    target = os.path.join(trash, base)
    i = 1
    while os.path.exists(target):
        target = os.path.join(trash, "%s %d%s" % (stem, i, ext))
        i += 1
    try:
        shutil.move(path, target)
    except Exception as e:
        return str(e)
    if os.path.exists(path):
        return "文件还在，可能被占用"
    return None


def _linux_trash(path):
    """Linux：按 XDG 规范移动到 ~/.local/share/Trash，并写入 .trashinfo。"""
    data_home = os.environ.get("XDG_DATA_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "share")
    trash_dir = os.path.join(data_home, "Trash")
    files_dir = os.path.join(trash_dir, "files")
    info_dir = os.path.join(trash_dir, "info")
    try:
        os.makedirs(files_dir, exist_ok=True)
        os.makedirs(info_dir, exist_ok=True)
    except OSError as e:
        return str(e)

    base = os.path.basename(path)
    stem, ext = os.path.splitext(base)
    target = os.path.join(files_dir, base)
    i = 1
    while os.path.exists(target) or os.path.exists(
            os.path.join(info_dir, os.path.basename(target) + ".trashinfo")):
        target = os.path.join(files_dir, "%s %d%s" % (stem, i, ext))
        i += 1
    try:
        shutil.move(path, target)
    except Exception as e:
        return str(e)

    info_path = os.path.join(info_dir, os.path.basename(target) + ".trashinfo")
    try:
        with open(info_path, "w", encoding="utf-8") as f:
            f.write("[Trash Info]\n")
            f.write("Path=%s\n" % urllib.parse.quote(os.path.abspath(path), safe="/"))
            f.write("DeletionDate=%s\n" % datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))
    except OSError:
        try:
            shutil.move(target, path)
        except Exception:
            pass
        return "写入回收站信息失败"

    if os.path.exists(path):
        return "文件还在，可能被占用"
    return None


def move_to_recycle_bin(path):
    """把文件移到系统回收站。成功返回 None，失败返回错误文本。"""
    path = os.path.abspath(path)
    if not os.path.exists(path):
        return "文件不存在"
    if os.path.isdir(path):
        return "文件夹不支持"
    if os.name == "nt":
        return _win_recycle_bin(path)
    if sys.platform == "darwin":
        return _mac_trash(path)
    if sys.platform.startswith("linux"):
        return _linux_trash(path)
    try:
        from PyQt5.QtCore import QFile
        res = QFile.moveToTrash(path)
    except Exception as e:
        return str(e)
    if isinstance(res, tuple):
        ok = bool(res[0])
        err = res[1] if len(res) > 1 else None
    else:
        ok = bool(res)
        err = None
    if not ok:
        return str(err) if err else "移到回收站失败"
    if os.path.exists(path):
        return "文件还在，可能被占用"
    return None


def delete_permanent(path):
    """永久删除文件。成功返回 None，失败返回错误文本。"""
    path = os.path.abspath(path)
    if not os.path.exists(path):
        return "文件不存在"
    if os.path.isdir(path):
        return "文件夹不支持"
    try:
        os.remove(path)
    except Exception as e:
        return str(e)
    if os.path.exists(path):
        return "文件还在，可能被占用"
    return None


def shred_files(paths, method="recycle"):
    """按 method（recycle / delete）处理文件列表。返回 (removed, failed)。"""
    removed = []
    failed = []
    for path in paths:
        if method == "delete":
            err = delete_permanent(path)
        else:
            err = move_to_recycle_bin(path)
        if err:
            failed.append((path, err))
        else:
            removed.append(path)
    return removed, failed
