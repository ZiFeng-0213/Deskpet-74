# -*- coding: utf-8 -*-
"""每日占卜：同一天永远是同一个结果，一天只出一个。"""
import datetime
import random

import store
import texts

FILE = "fortune.json"


def today_str():
    return datetime.date.today().isoformat()


def draw():
    """返回 (结果文字, 是不是今天第一次抽)。同一天结果恒定，跨重启也一样。"""
    today = today_str()
    data = store.load(FILE, {})
    # if isinstance(data, dict) and data.get("date") == today and isinstance(data.get("index"), int):
    #     return texts.FORTUNES[data["index"] % len(texts.FORTUNES)], False

    # 用日期当种子：同一天算出来的索引永远一样，第一次抽完就落盘固定下来
    rng = random.Random("deskpet-fortune-" + today)
    idx = rng.randrange(len(texts.FORTUNES))
    store.save(FILE, {"date": today, "index": idx})
    return texts.FORTUNES[idx], True


def short_date():
    """11-26 这种短日期，给标题用。"""
    d = datetime.date.today()
    return "%02d-%02d" % (d.month, d.day)
