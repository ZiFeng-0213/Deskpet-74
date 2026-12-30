# -*- coding: utf-8 -*-
"""定时提醒的纯逻辑（不依赖 Qt，可以单独跑测试）。"""
import datetime

FMT = "%Y-%m-%d %H:%M"


def parse_when(value):
    """把存下来的 '2026-11-27 14:30' 解析成 datetime，坏了就返回 None。"""
    try:
        return datetime.datetime.strptime(value, FMT)
    except (TypeError, ValueError):
        return None


def next_when(when, repeat, now=None):
    """触发一次之后，下一次该是什么时候；'once' 返回 None。"""
    if repeat == "once":
        return None
    now = now or datetime.datetime.now()
    nxt = when
    guard = 0
    while nxt <= now and guard < 5000:
        if repeat == "daily":
            nxt += datetime.timedelta(days=1)
        elif repeat == "weekly":
            nxt += datetime.timedelta(days=7)
        else:  # 工作日：加一天，然后跳过周六周日
            nxt += datetime.timedelta(days=1)
            while nxt.weekday() >= 5:
                nxt += datetime.timedelta(days=1)
        guard += 1
    return nxt


def is_due(when, now, grace=300):
    """返回 (该不该弹, 是不是已经错过太久)。"""
    if when is None or when > now:
        return False, False
    late = (now - when).total_seconds()
    return late <= grace, late > grace
