# -*- coding: utf-8 -*-
"""齐斯的工作室：假装客户下标本制作订单、计时、完工结算。

- 同一时间只能有一单进行中
- 进行中齐斯不拿普通按时工作的钱，完工后一次性结算订单工钱
- 工钱可以自定义，但不能超过按所需时间算出的上限
- 订单和结算记录按账号保存在 studio.json
"""
import time

import account
import store

STUDIO_FILE = "studio.json"
WAGE_CAP_PER_HOUR = 60.0
MIN_MINUTES = 1
MAX_MINUTES = 720
UNKNOWN_CLIENT = "匿名客户"


def wage_cap(minutes):
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        return 0.0
    minutes = max(0, minutes)
    return round(minutes / 60.0 * WAGE_CAP_PER_HOUR, 2)


def _clean_order(rec, require_active=False):
    if not isinstance(rec, dict):
        return None
    title = str(rec.get("title") or "").strip()
    if not title:
        return None
    try:
        minutes = int(rec.get("minutes", 0) or 0)
    except (TypeError, ValueError):
        minutes = 0
    if minutes < MIN_MINUTES:
        minutes = MIN_MINUTES
    if minutes > MAX_MINUTES:
        minutes = MAX_MINUTES
    try:
        wage = round(float(rec.get("wage", 0.0) or 0.0), 2)
    except (TypeError, ValueError):
        wage = 0.0
    try:
        started_at = float(rec.get("started_at", 0.0) or 0.0)
    except (TypeError, ValueError):
        started_at = 0.0
    try:
        ends_at = float(rec.get("ends_at", 0.0) or 0.0)
    except (TypeError, ValueError):
        ends_at = 0.0
    if ends_at <= 0 and started_at > 0:
        ends_at = started_at + minutes * 60.0
    try:
        completed_at = float(rec.get("completed_at", 0.0) or 0.0)
    except (TypeError, ValueError):
        completed_at = 0.0
    return {
        "id": str(rec.get("id") or store.new_id()),
        "client": str(rec.get("client") or "").strip() or UNKNOWN_CLIENT,
        "title": title,
        "description": str(rec.get("description") or "").strip(),
        "minutes": minutes,
        "wage": wage,
        "started_at": started_at,
        "ends_at": ends_at,
        "completed_at": completed_at,
        "status": "completed" if rec.get("status") == "completed" else "active",
    }


def load_data():
    raw = store.load(STUDIO_FILE, {})
    if not isinstance(raw, dict):
        raw = {}
    active = _clean_order(raw.get("active"))
    completed = []
    records = raw.get("completed", [])
    if isinstance(records, list):
        for rec in records:
            order = _clean_order(rec, require_active=True)
            if order is not None:
                order["status"] = "completed"
                completed.append(order)
    return {"active": active, "completed": completed}


def save_data(data):
    try:
        store.save(STUDIO_FILE, data)
    except OSError:
        pass


def active_order():
    return load_data().get("active")


def completed_orders():
    return load_data().get("completed", [])


def is_working(now=None):
    return load_data().get("active") is not None


def create_order(client, title, description, minutes, wage, now=None):
    """下单。成功返回 (order, None)，失败返回 (None, error_code)。"""
    now = time.time() if now is None else float(now)
    data = load_data()
    if data.get("active") is not None:
        return None, "busy"
    title = str(title or "").strip()
    if not title:
        return None, "title"
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        return None, "time"
    if minutes < MIN_MINUTES or minutes > MAX_MINUTES:
        return None, "time"
    cap = wage_cap(minutes)
    try:
        wage = round(float(wage), 2)
    except (TypeError, ValueError):
        return None, "wage"
    if wage <= 0.0 or wage > cap + 1e-6:
        return None, "wage"
    order = {
        "id": str(store.new_id()),
        "client": str(client or "").strip() or UNKNOWN_CLIENT,
        "title": title,
        "description": str(description or "").strip(),
        "minutes": minutes,
        "wage": wage,
        "started_at": now,
        "ends_at": now + minutes * 60.0,
        "completed_at": 0.0,
        "status": "active",
    }
    data["active"] = order
    save_data(data)
    return order, None


def settle_due(now=None):
    """如果当前订单到点就结算并发放工钱；返回结算的订单或 None。"""
    now = time.time() if now is None else float(now)
    data = load_data()
    active = data.get("active")
    if active is None:
        return None
    if now < float(active.get("ends_at", 0.0)):
        return None
    active["completed_at"] = now
    active["status"] = "completed"
    data["active"] = None
    completed = data.setdefault("completed", [])
    completed.insert(0, active)
    save_data(data)
    try:
        state = account.load_account(now)
        note = "工作室订单：%s（%s）" % (active.get("title", ""), active.get("client", ""))
        account.receive_income(state, active.get("wage", 0.0), note, now)
        account.save_state(state)
    except Exception:
        pass
    return active
