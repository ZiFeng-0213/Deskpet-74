# -*- coding: utf-8 -*-
"""齐斯的账户：每日基础资金、按小时工作收入、消费流水、三餐提醒判定。

存档在 data/account.json。电脑关机时没有计时，不从离线时间补钱；
工作计时只统计程序运行且没有打开桌宠游戏（对局 / 消消乐）的时间。
"""
import datetime
import time

import store

DAILY_BASE = 30.0
HOURLY_WAGE = 30.0
WORK_SECONDS_PER_HOUR = 3600.0
MAX_TRANSACTIONS = 100

ITEM_ORDER = ["egg_pancake", "instant_noodle", "chocolate", "cake", "rose"]
PRICES = {
    "egg_pancake": 10.0,
    "instant_noodle": 6.0,
    "chocolate": 8.0,
    "cake": 18.0,
    "rose": 12.0,
}
FOOD_ITEMS = {"egg_pancake", "instant_noodle", "chocolate", "cake"}

EGG_START = datetime.time(6, 0)
EGG_END = datetime.time(10, 30)
MEAL_SLOTS = [("breakfast", 7, 30), ("lunch", 12, 30), ("dinner", 19, 0)]
ACTIVE_IDLE_LIMIT = 90.0


def money(value):
    return "¥%.2f" % float(value)


def _today(now=None):
    ts = time.time() if now is None else now
    return datetime.datetime.fromtimestamp(ts).date()


def _iso_date(now=None):
    return _today(now).isoformat()


def _default_state(now=None):
    yesterday = _today(now) - datetime.timedelta(days=1)
    return {
        "balance": 0.0,
        "last_base_date": "",
        "work_seconds": 0.0,
        "last_eat_ts": 0.0,
        "last_eat_date": yesterday.isoformat(),
        "meal_date": "",
        "meal_mask": 0,
        "transactions": [],
    }


def _normalize(state, now=None):
    base = _default_state(now)
    if not isinstance(state, dict):
        return base
    out = dict(base)
    try:
        out["balance"] = round(float(state.get("balance", 0.0) or 0.0), 2)
    except (TypeError, ValueError):
        out["balance"] = 0.0
    out["last_base_date"] = str(state.get("last_base_date") or "")
    try:
        out["work_seconds"] = max(0.0, float(state.get("work_seconds", 0.0) or 0.0))
    except (TypeError, ValueError):
        out["work_seconds"] = 0.0
    try:
        out["last_eat_ts"] = float(state.get("last_eat_ts", 0.0) or 0.0)
    except (TypeError, ValueError):
        out["last_eat_ts"] = 0.0
    out["last_eat_date"] = str(state.get("last_eat_date") or base["last_eat_date"])
    out["meal_date"] = str(state.get("meal_date") or "")
    try:
        out["meal_mask"] = int(state.get("meal_mask", 0) or 0) & 0x7
    except (TypeError, ValueError):
        out["meal_mask"] = 0
    txs = []
    raw_txs = state.get("transactions")
    if isinstance(raw_txs, list):
        for tx in raw_txs:
            if not isinstance(tx, dict):
                continue
            try:
                ts = float(tx.get("ts", 0) or 0)
                amt = round(float(tx.get("amount", 0) or 0), 2)
            except (TypeError, ValueError):
                continue
            txs.append({"ts": ts, "amount": amt, "note": str(tx.get("note") or "")})
    out["transactions"] = txs[-MAX_TRANSACTIONS:]
    return out


def save_state(state):
    try:
        store.save("account.json", state)
    except OSError:
        pass


def _add_transaction(state, amount, note, now=None):
    ts = time.time() if now is None else now
    txs = state.setdefault("transactions", [])
    txs.append({"ts": ts, "amount": round(float(amount), 2), "note": note})
    if len(txs) > MAX_TRANSACTIONS:
        del txs[:-MAX_TRANSACTIONS]


def ensure_daily(state, now=None):
    """每天第一次打开（或跨天）发一次基础资金。返回是否发生了变化。"""
    today = _iso_date(now)
    if state.get("last_base_date") == today:
        return False
    state["last_base_date"] = today
    state["balance"] = round(float(state.get("balance", 0.0)) + DAILY_BASE, 2)
    _add_transaction(state, DAILY_BASE, "每天基础资金", now)
    return True


def load_account(now=None):
    """读取账户，顺便保证今天的 30 元已发放。"""
    state = _normalize(store.load("account.json", {}), now)
    if ensure_daily(state, now):
        save_state(state)
    return state


def accrue_work(state, seconds, now=None):
    """累计工作秒数，满 1 小时发一次工资。返回本次发到的金额。"""
    try:
        seconds = max(0.0, float(seconds))
    except (TypeError, ValueError):
        return 0.0
    state["work_seconds"] = float(state.get("work_seconds", 0.0)) + seconds
    hours = int(state["work_seconds"] // WORK_SECONDS_PER_HOUR)
    if hours <= 0:
        return 0.0
    state["work_seconds"] -= hours * WORK_SECONDS_PER_HOUR
    earned = round(hours * HOURLY_WAGE, 2)
    state["balance"] = round(float(state.get("balance", 0.0)) + earned, 2)
    _add_transaction(state, earned, "工作收入（%d 小时）" % hours, now)
    return earned


def receive_income(state, amount, note, now=None):
    """直接入账一笔收入并记流水（工作室订单结算用）。"""
    try:
        amount = round(float(amount), 2)
    except (TypeError, ValueError):
        return 0.0
    if amount <= 0:
        return 0.0
    state["balance"] = round(float(state.get("balance", 0.0)) + amount, 2)
    _add_transaction(state, amount, note, now)
    return amount


def spend(state, amount, note, now=None):
    """扣款并记流水。返回 (ok, code)，code 为 ok / invalid / no_money。"""
    try:
        amount = round(float(amount), 2)
    except (TypeError, ValueError):
        return False, "invalid"
    if amount <= 0:
        return False, "invalid"
    if float(state.get("balance", 0.0)) + 1e-9 < amount:
        return False, "no_money"
    state["balance"] = round(float(state.get("balance", 0.0)) - amount, 2)
    _add_transaction(state, -amount, note, now)
    return True, "ok"


def egg_available(now=None):
    ts = time.time() if now is None else now
    t = datetime.datetime.fromtimestamp(ts).time()
    return EGG_START <= t <= EGG_END


def buy_item(state, item_key, item_name, now=None):
    """买超市物品。食物会当场吃掉并记录进食时间。返回 (ok, code)。"""
    if item_key not in PRICES:
        return False, "no_item"
    if item_key == "egg_pancake" and not egg_available(now):
        return False, "egg_closed"
    ok, code = spend(state, PRICES[item_key], "超市购买：%s" % item_name, now)
    if not ok:
        return False, code
    if item_key in FOOD_ITEMS:
        state["last_eat_ts"] = time.time() if now is None else now
        state["last_eat_date"] = _iso_date(now)
    return True, "ok"


def pay_recharge(state, amount, now=None):
    """消消乐假充值：只扣账户、记流水，不向游戏里加任何东西。"""
    return spend(state, amount, "消消乐充值", now)


def today_summary(state, now=None):
    today = _today(now)
    income = 0.0
    spent = 0.0
    for tx in state.get("transactions", []):
        try:
            td = datetime.datetime.fromtimestamp(float(tx.get("ts", 0))).date()
            amt = float(tx.get("amount", 0) or 0)
        except (TypeError, ValueError, OSError):
            continue
        if td != today:
            continue
        if amt >= 0:
            income += amt
        else:
            spent += -amt
    return round(income, 2), round(spent, 2)


def process_meals(state, now_dt=None):
    """处理到点的三餐提醒。返回 (code, changed)。

    code: breakfast / lunch / dinner / day / 3days / None。
    只根据时间与是否进食决定；调用方负责判断“电脑是否正在被使用”。
    """
    if now_dt is None:
        now_dt = datetime.datetime.now()
    today = now_dt.date()
    today_iso = today.isoformat()
    changed = False
    if state.get("meal_date") != today_iso:
        state["meal_date"] = today_iso
        state["meal_mask"] = 0
        changed = True

    due_mask = 0
    for idx, (_name, hh, mm) in enumerate(MEAL_SLOTS):
        if (now_dt.hour, now_dt.minute) >= (hh, mm):
            due_mask |= 1 << idx
    handled = int(state.get("meal_mask", 0) or 0)
    new_bits = due_mask & ~handled
    if not new_bits:
        return None, changed

    slot = max(i for i in range(len(MEAL_SLOTS)) if new_bits & (1 << i))
    state["meal_mask"] = handled | due_mask
    changed = True

    ate_today = (state.get("last_eat_date") == today_iso)
    try:
        last_eat_ts = float(state.get("last_eat_ts", 0.0) or 0.0)
    except (TypeError, ValueError):
        last_eat_ts = 0.0

    if slot == 2 and not ate_today:
        try:
            last_d = datetime.date.fromisoformat(str(state.get("last_eat_date")))
        except (TypeError, ValueError):
            last_d = today - datetime.timedelta(days=1)
        days = max(1, (today - last_d).days)
        return ("3days" if days >= 3 else "day"), changed

    if slot == 0:
        cutoff = datetime.datetime.combine(
            today - datetime.timedelta(days=1), datetime.time(19, 0))
    else:
        _prev_name, prev_h, prev_m = MEAL_SLOTS[slot - 1]
        cutoff = datetime.datetime.combine(today, datetime.time(prev_h, prev_m))
    if last_eat_ts <= cutoff.timestamp():
        return MEAL_SLOTS[slot][0], changed
    return None, changed
