# -*- coding: utf-8 -*-
"""本地账号：注册、登录、记住登录、首个账号接管旧数据。

账号文件保存在 data/accounts.json（不随账号切换）；
每个账号的数据在 data/users/<id>/，第一次注册时把 data/ 根目录下现有数据搬进去。
密码用 PBKDF2-HMAC-SHA256 + 随机盐保存，不存明文。
"""
import hashlib
import hmac
import os
import secrets
import shutil

import store

ACCOUNTS_FILE = "accounts.json"
SESSION_FILE = "session.json"
PBKDF2_ITERS = 160000


def _read():
    data = store.load_base(ACCOUNTS_FILE, {"users": []})
    if not isinstance(data, dict) or not isinstance(data.get("users"), list):
        data = {"users": []}
    users = []
    for u in data["users"]:
        if isinstance(u, dict) and u.get("id") and u.get("username") and u.get("salt") and u.get("hash"):
            users.append(u)
    return {"users": users}


def _write(data):
    store.save_base(ACCOUNTS_FILE, data)


def _hash_password(password, salt_hex):
    salt = bytes.fromhex(salt_hex)
    return hashlib.pbkdf2_hmac(
        "sha256", str(password).encode("utf-8"), salt, PBKDF2_ITERS).hex()


def has_accounts():
    return bool(_read()["users"])


def list_usernames():
    return [u["username"] for u in _read()["users"]]


def list_users():
    return list(_read()["users"])


def get_user(user_id):
    for u in _read()["users"]:
        if u["id"] == user_id:
            return u
    return None


def _valid_username(username):
    if not username or len(username) > 24:
        return False
    for ch in username:
        if ch in "/\\" or ord(ch) < 32:
            return False
    return True


def register(username, password):
    """注册新账号。返回 (user_dict, error_code)。"""
    username = str(username or "").strip()
    password = str(password or "")
    if not username:
        return None, "empty_username"
    if not _valid_username(username):
        return None, "bad_username"
    if not password:
        return None, "empty_password"

    data = _read()
    if any(u["username"] == username for u in data["users"]):
        return None, "user_exists"

    first = not data["users"]
    uid = "u_" + secrets.token_hex(6)
    salt = secrets.token_hex(16)
    user = {
        "id": uid,
        "username": username,
        "salt": salt,
        "hash": _hash_password(password, salt),
    }
    data["users"].append(user)
    _write(data)

    user_dir = os.path.join(store.BASE_DATA_DIR, "users", uid)
    os.makedirs(user_dir, exist_ok=True)
    if first:
        _migrate_old_data(user_dir)
    return user, None


def _migrate_old_data(user_dir):
    """把基础 data/ 里现有的数据文件搬进首个账号目录。"""
    base = store.BASE_DATA_DIR
    skip = {
        ACCOUNTS_FILE, SESSION_FILE, "users", "pet_owner.json",
        ACCOUNTS_FILE + ".tmp", SESSION_FILE + ".tmp",
    }
    try:
        names = os.listdir(base)
    except OSError:
        return
    for name in names:
        if name in skip or name.endswith(".tmp") or name.endswith(".bak"):
            continue
        src = os.path.join(base, name)
        dst = os.path.join(user_dir, name)
        try:
            if os.path.isdir(src):
                shutil.move(src, dst)
            else:
                shutil.move(src, dst)
        except Exception:
            pass


def login(username, password):
    username = str(username or "").strip()
    password = str(password or "")
    for u in _read()["users"]:
        if u["username"] == username:
            try:
                calc = _hash_password(password, u["salt"])
            except (ValueError, TypeError):
                return None, "bad_login"
            if hmac.compare_digest(calc, u["hash"]):
                return u, None
            return None, "bad_login"
    return None, "bad_login"


def remember(user_id):
    try:
        store.save_base(SESSION_FILE, {"user_id": str(user_id or "")})
    except OSError:
        pass


def clear_remember():
    try:
        store.save_base(SESSION_FILE, {"user_id": ""})
    except OSError:
        pass


def remembered_user():
    data = store.load_base(SESSION_FILE, {})
    if not isinstance(data, dict):
        return None
    uid = str(data.get("user_id") or "")
    if not uid:
        return None
    return get_user(uid)
