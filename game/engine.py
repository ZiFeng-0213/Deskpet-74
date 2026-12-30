# -*- coding: utf-8 -*-
"""对局引擎（纯逻辑，不依赖 PyQt5，可单独测试）。

规则要点：
- 22 张牌洗混共用，各抽 3，后手补 1；每回合抽 1（手牌上限 6），打 1 张。
- 3 条战线，每条最多 3 张，双方合计；满 3 张立即结算，点数高者占领，平线无效。
- 先占 2 条胜；没人占两条时对局继续，平线清空后重新争夺。
- 效果目标由系统随机自动选，玩家只选「牌 → 战线」。
"""
import copy
import random

from . import cards as card_data

MAX_HAND = 6
LINE_SIZE = 3
MAX_ACTIONS = 400


class Game:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self._depth = 0
        self._settling = False
        self.new_game()

    # ==================== 建立 / 复制 ====================
    def new_game(self):
        self.state = {
            "deck": [],
            "discard": [],
            "hands": [[], []],
            "lines": [{"cards": [], "settled": False, "owner": None, "scores": [0, 0]}
                      for _ in range(3)],
            "turn": 0,
            "first": 0,
            "winner": None,
            "over": False,
            "log": [],
            "pending": {"savior": None, "sinner": None, "reveal": None,
                        "snapshot": None, "last_by": None},
            "uid": 0,
            "actions": 0,
            "passes": 0,
        }
        deck = [self._make(d) for d in card_data.CARDS]
        self.rng.shuffle(deck)
        self.state["deck"] = deck
        for p in (0, 1):
            for _ in range(3):
                self._draw(p, silent=True)
        self._draw(1, silent=True)  # 后手补偿
        self._log("开局：双方各抽 3 张，后手补 1 张。")
        self._start_turn(0)

    def clone(self):
        g = object.__new__(Game)
        g.rng = random.Random()
        g.rng.setstate(self.rng.getstate())
        g.state = copy.deepcopy(self.state)
        g._depth = 0
        g._settling = False
        return g

    # ==================== 查询 ====================
    @property
    def st(self):
        return self.state

    def hand(self, p):
        return self.state["hands"][p]

    def field_cards(self, p):
        return [c for line in self.state["lines"]
                for c in line["cards"] if c["owner"] == p]

    def all_field_cards(self):
        return [c for line in self.state["lines"] for c in line["cards"]]

    def total_points(self, p, exclude_uid=None):
        return sum(c["points"] for c in self.field_cards(p) if c["uid"] != exclude_uid)

    def open_lines(self):
        """还没被任何人占领的战线。"""
        return [i for i, line in enumerate(self.state["lines"]) if line["owner"] is None]

    def legal_lines(self, p=0):
        """能放牌的战线：没满，而且要么无主，要么是你占领的。"""
        return [i for i, line in enumerate(self.state["lines"])
                if len(line["cards"]) < LINE_SIZE
                and (line["owner"] is None or line["owner"] == p)]

    def legal_moves(self, p):
        moves = []
        lines = self.legal_lines(p)
        unsettled = len(self.open_lines())
        for hi, card in enumerate(self.hand(p)):
            if card["effect"] == "savior" and unsettled != 1:
                continue
            for li in lines:
                moves.append((hi, li, "place"))
                if card["effect"] == "explode":
                    moves.append((hi, li, "explode"))
        return moves

    # ==================== 出牌 ====================
    def play(self, p, hand_index, line_index, choice="place"):
        st = self.state
        if st["over"]:
            raise RuntimeError("对局已结束")
        if p != st["turn"]:
            raise RuntimeError("还没轮到你")
        if line_index not in self.legal_lines(p):
            raise ValueError("这条战线不能放牌")
        hand = st["hands"][p]
        if not 0 <= hand_index < len(hand):
            raise ValueError("手牌下标越界")
        card = hand[hand_index]
        if card["effect"] == "savior" and len(self.open_lines()) != 1:
            raise ValueError("只剩一条战线时才能用堕落救世主")

        st["actions"] += 1
        st["passes"] = 0
        if st["actions"] > MAX_ACTIONS:
            self._draw_game()
            return
        del hand[hand_index]
        line = st["lines"][line_index]

        if card["effect"] == "explode" and choice == "explode":
            self._log("%s 自爆了【%s】，不占战线。" % (self._pname(p), card["key"]))
            target = self._random_of(line["cards"])
            if target:
                self._destroy(target)
            self._to_discard(card)
        else:
            card["owner"] = p
            line["cards"].append(card)
            self._log("%s 打出【%s】(%+d) 到第 %d 条战线。" %
                      (self._pname(p), card["key"], card["points"], line_index + 1))
            self._resolve(card, p, line_index)

        self._settle_all()
        self._validate_sinner()
        self._validate_savior()
        self._check_win()
        if not st["over"]:
            self._end_turn(p)

    # ==================== 回合流程 ====================
    def _start_turn(self, p):
        st = self.state
        if st["over"]:
            return
        st["turn"] = p
        self._log("—— 轮到 %s ——" % self._pname(p))
        self._scarlet(p)
        self._draw(p)
        if not self.hand(p):
            self._set_winner(1 - p, "对手手牌为空，且抽不到牌")
            return
        if not self.legal_moves(p):
            st["passes"] += 1
            self._log("%s 没有可以放牌的战线，跳过本回合。" % self._pname(p))
            if st["passes"] >= 2:
                st["passes"] = 0
                self._log("双方都暂时无法出牌；没有两条战线归属，对局不结算。")
                return
            self._start_turn(1 - p)
            return
        st["passes"] = 0

    def _end_turn(self, p):
        st = self.state
        # 死亡判定优先：牌已经离场的话，赌局直接作废，不参与胜负判定
        self._validate_savior()
        sav = self._savior_owner()
        if sav is not None and sav != p and not st["over"]:
            st["pending"]["savior"] = None
            self._set_winner(sav, "堕落救世主的赌局结算：对手没能在一回合内取胜")
        if st["over"]:
            return
        st["pending"]["snapshot"] = self._snapshot()
        st["pending"]["last_by"] = p
        self._start_turn(1 - p)

    def _draw(self, p, silent=False):
        st = self.state
        if len(st["hands"][p]) >= MAX_HAND:
            if not silent:
                self._log("%s 手牌已满，跳过抽牌。" % self._pname(p))
            return None
        if not st["deck"]:
            self._reshuffle()
            if not st["deck"]:
                return None
        card = st["deck"].pop()
        st["hands"][p].append(card)
        return card

    def _reshuffle(self):
        st = self.state
        if not st["discard"]:
            return
        st["deck"] = list(st["discard"])
        st["discard"] = []
        self.rng.shuffle(st["deck"])
        self._log("牌库空了，弃牌堆洗回牌库（%d 张）。" % len(st["deck"]))

    # ==================== 效果结算 ====================
    def _resolve(self, card, p, li):
        self._depth += 1
        try:
            if self._depth > 6:
                self._log("效果连锁过深，停止继续结算。")
                return
            handler = getattr(self, "_eff_" + card["effect"], None)
            if handler:
                handler(card, p, li)
        finally:
            self._depth -= 1

    def _eff_rule(self, card, p, li):
        """规则：变成随机另一张牌，并把它的复制加入手牌。"""
        pool = [d for d in card_data.CARDS if d["effect"] != "rule"]
        defn = self.rng.choice(pool)
        card["key"] = defn["name"]
        card["effect"] = defn["effect"]
        card["points"] = defn["points"]
        self._log("【规则】变成了【%s】(%+d)。" % (defn["name"], defn["points"]))
        clone = self._make(defn)
        if self._gain_to_hand(p, clone):
            self._log("【规则】把一张【%s】复制进了手牌。" % defn["name"])
        self._resolve(card, p, li)

    def _eff_take_field(self, card, p, li):
        opp = 1 - p
        targets = self.field_cards(opp)
        if not targets:
            self._log("对方战线上没有牌，【众神之主】落空。")
            return
        if len(self.hand(p)) >= MAX_HAND:
            self._log("手牌已满，【众神之主】拿不了牌。")
            return
        target = self.rng.choice(targets)
        self._remove_from_lines(target)
        if self._gain_to_hand(p, target):
            self._log("【众神之主】拿走了对方战线上的【%s】(%+d)。" %
                      (target["key"], target["points"]))

    def _eff_swap_hands(self, card, p, li):
        st = self.state
        st["hands"][0], st["hands"][1] = st["hands"][1], st["hands"][0]
        self._log("【时空之主】交换了双方手牌。")

    def _eff_clear_lines(self, card, p, li):
        count = 0
        for line in self.state["lines"]:
            for c in list(line["cards"]):
                self._to_discard(c)
                count += 1
            line["cards"] = []
        self._log("【生息之主】清空了战线上共 %d 张牌。" % count)

    def _eff_undo_last(self, card, p, li):
        st = self.state
        snap = st["pending"].get("snapshot")
        if not snap or st["pending"].get("last_by") == p:
            self._log("没有可以清除的「对方上一次行动」。")
            return
        self._restore(snap)
        self._purge_uid(card["uid"])
        line = st["lines"][li]
        if len(line["cards"]) < LINE_SIZE:
            card["owner"] = p
            line["cards"].append(card)
        else:
            self.hand(p).append(card)
            self._log("战线已满，【灵魂主宰】回到了手牌。")
        st["pending"]["snapshot"] = None
        self._log("【灵魂主宰】抹掉了对方上一次行动，战场回到那一刻。")

    def _eff_effect_replace(self, card, p, li):
        hand = self.hand(p)
        if not hand:
            self._log("【命运主宰】没有手牌可借，效果作废。")
            return
        donor = self.rng.choice(hand)
        self._log("【命运主宰】借用了【%s】的效果。" % donor["key"])
        original = card["effect"]
        card["effect"] = donor["effect"]
        try:
            self._resolve(card, p, li)
        finally:
            card["effect"] = original

    def _eff_take_hand(self, card, p, li):
        opp_hand = self.hand(1 - p)
        if not opp_hand:
            self._log("对方没有手牌，【瞑目独裁者】落空。")
            return
        if len(self.hand(p)) >= MAX_HAND:
            self._log("手牌已满，【瞑目独裁者】拿不了牌。")
            return
        target = self.rng.choice(opp_hand)
        opp_hand.remove(target)
        if self._gain_to_hand(p, target):
            self._log("【瞑目独裁者】抽走了对方手牌【%s】。" % target["key"])

    def _eff_coin(self, card, p, li):
        heads = self.rng.random() < 0.5
        delta = 5 if heads else -5
        self._add_points(card, delta)
        self._log("【空想演说家】抛到%s，点数 %+d → %+d。" %
                  ("正面" if heads else "反面", delta, card["points"]))

    def _eff_savior(self, card, p, li):
        if len(self.open_lines()) != 1:
            self._log("战线不止一条，【堕落救世主】的效果不生效。")
            return
        self.state["pending"]["savior"] = {"by": p, "uid": card["uid"]}
        self._log("【堕落救世主】押上了赌局：若对手一回合内无法胜利，则%s获胜。" % self._pname(p))

    def _eff_sinner(self, card, p, li):
        opp = 1 - p
        pool = self.field_cards(opp) + list(self.hand(opp))
        if not pool:
            self._log("对方没有牌可以标记。")
            return
        target = self.rng.choice(pool)
        self.state["pending"]["sinner"] = {"uid": target["uid"], "by": p, "judge": card["uid"]}
        self._log("【黑暗审判者】把对方的【%s】标为「罪人」。" % target["key"])

    def _eff_doomsday(self, card, p, li):
        for c in self.all_field_cards():
            if c["uid"] == card["uid"]:
                continue
            self._add_points(c, -2)
        self._log("【末日预言家】让战场所有牌 -2。")

    def _eff_scarlet(self, card, p, li):
        count = len(self.field_cards(p))
        self._add_points(card, count)
        self._log("【猩红主祭】登场，按战场牌数 +%d。" % count)

    def _eff_calamity(self, card, p, li):
        targets = self.field_cards(1 - p)
        if not targets:
            self._log("对方战场上没有牌，【灾厄主祭】落空。")
            return
        target = self.rng.choice(targets)
        points = target["points"]
        self._remove_from_lines(target)
        self._to_discard(target)
        self._add_points(card, points)
        self._log("【灾厄主祭】摧毁了【%s】(%+d)，并收下这份点数。" % (target["key"], points))

    def _eff_immortal(self, card, p, li):
        card["immune"] = True
        self._log("【永生巫祭】的点数从此不会再变动。")

    def _eff_steal_points(self, card, p, li):
        line = self.state["lines"][li]
        others = [c for c in line["cards"] if c["uid"] != card["uid"]]
        if not others:
            self._log("同战线没有别的牌，【人形邪祟】落空。")
            return
        target = self.rng.choice(others)
        if target.get("immune"):
            self._log("【%s】点数不会变动，偷不到。" % target["key"])
            return
        taken = target["points"]-1
        target["points"] = 1
        if taken != 0:
            self._ruin_if_dead(target)
        self._add_points(card, taken)
        self._log("【人形邪祟】偷走【%s】的 %+d 点。" % (target["key"], taken))

    def _eff_scholar(self, card, p, li):
        total = sum(c["points"] for c in self.state["discard"])
        gain = total // 2
        self._add_points(card, gain)
        self._log("【禁忌学者】从弃牌堆总分 %+d 里拿走一半：%+d。" % (total, gain))

    def _eff_necromancer(self, card, p, li):
        st = self.state
        if not st["discard"]:
            self._log("弃牌堆是空的，【亡灵牧者】落空。")
            return
        if len(self.hand(p)) >= MAX_HAND:
            self._log("手牌已满，【亡灵牧者】拿不了牌。")
            return
        target = self.rng.choice(st["discard"])
        st["discard"].remove(target)
        if self._gain_to_hand(p, target):
            self._log("【亡灵牧者】从弃牌堆拿回了【%s】。" % target["key"])

    def _eff_beak(self, card, p, li):
        opp_total = self.total_points(1 - p)
        mine = len(self.hand(p))
        card["points"] = opp_total - mine
        self._log("【鸟嘴医生】把点数设为 对手 %+d － 手牌 %d = %+d。" %
                  (opp_total, mine, card["points"]))
        self._ruin_if_dead(card)

    def _eff_playwright(self, card, p, li):
        opp_hand = self.hand(1 - p)
        names = "、".join(c["key"] for c in opp_hand) or "（空）"
        self.state["pending"]["reveal"] = {"by": p, "names": names}
        self._log("【绝望编剧】掀开了对方的手牌：%s。" % names)

    def _eff_sin(self, card, p, li):
        pool = [c for c in self.hand(1 - p) if c["key"] != "规则"]
        if not pool:
            self._log("对方没有可复制的牌，【罪恶】落空。")
            return
        target = self.rng.choice(pool)
        copy_card = self._make(card_data.BY_NAME[target["key"]])
        if self._gain_to_hand(p, copy_card):
            self._log("【罪恶】复制了对方手牌里的【%s】。" % target["key"])

    # ==================== 结算 ====================
    def _settle_all(self):
        changed = True
        while changed and not self.state["over"]:
            changed = False
            for i, line in enumerate(self.state["lines"]):
                if len(line["cards"]) >= LINE_SIZE:
                    self._settle(i)
                    changed = True
                    if self.state["over"]:
                        return

    def _settle(self, index):
        st = self.state
        line = st["lines"][index]
        if len(line["cards"]) < LINE_SIZE:
            return
        # 愚人欺诈师：结算时才决定点数
        for c in list(line["cards"]):
            if c["effect"] == "trickster":
                hand = self.hand(c["owner"])
                c["points"] = self.rng.choice(hand)["points"] if hand else 0
                self._log("【愚人欺诈师】结算时借到 %+d 点。" % c["points"])
                self._ruin_if_dead(c)
        if len(line["cards"]) < LINE_SIZE:
            return
        s0 = sum(c["points"] for c in line["cards"] if c["owner"] == 0)
        s1 = sum(c["points"] for c in line["cards"] if c["owner"] == 1)
        previous = line["owner"]
        if previous is not None:
            owner = previous
        elif s0 > s1:
            owner = 0
        elif s1 > s0:
            owner = 1
        else:
            owner = None
        line["owner"] = owner
        line["settled"] = True
        line["scores"] = [s0, s1]
        if owner is None:
            self._log("第 %d 条战线结算：%+d 比 %+d，平线，清空后重新争夺。" % (index + 1, s0, s1))
        elif previous is not None:
            self._log("第 %d 条战线追加结算：%+d 比 %+d，%s 继续占领。" %
                      (index + 1, s0, s1, self._pname(owner)))
        else:
            self._log("第 %d 条战线结算：%+d 比 %+d，%s 占领。" %
                      (index + 1, s0, s1, self._pname(owner)))
        self._settling = True
        try:
            for c in list(line["cards"]):
                sav = st["pending"].get("savior")
                if isinstance(sav, dict) and sav.get("uid") == c["uid"]:
                    # 结算清空不算出局：标记一下，赌局继续有效
                    sav["settled"] = True
                self._to_discard(c)
        finally:
            self._settling = False
        line["cards"] = []

    def _check_win(self):
        st = self.state
        if st["over"]:
            return
        for p in (0, 1):
            owned = sum(1 for line in st["lines"] if line["owner"] == p)
            if owned >= 2:
                self._set_winner(p, "先占领两条战线")
                return
        # 没占到两条时对局继续：平线清空后会重新争夺，不再比总点数或翻牌。

    # ==================== 工具 ====================
    def _make(self, defn):
        self.state["uid"] += 1
        return {"uid": self.state["uid"], "key": defn["name"], "effect": defn["effect"],
                "points": defn["points"], "immune": False, "owner": None}

    def _remove_from_lines(self, card):
        for line in self.state["lines"]:
            for c in list(line["cards"]):
                if c["uid"] == card["uid"]:
                    line["cards"].remove(c)

    def _purge_uid(self, uid):
        """把某张牌从所有区域里摘掉（回滚时防止同一张牌出现在两处）。"""
        st = self.state
        st["deck"] = [c for c in st["deck"] if c["uid"] != uid]
        st["discard"] = [c for c in st["discard"] if c["uid"] != uid]
        for hand in st["hands"]:
            hand[:] = [c for c in hand if c["uid"] != uid]
        for line in st["lines"]:
            line["cards"] = [c for c in line["cards"] if c["uid"] != uid]

    def _gain_to_hand(self, p, card):
        """进手牌；手牌满了这张牌就留在原处，不移动。"""
        if len(self.hand(p)) >= MAX_HAND:
            self._log("手牌已满，【%s】留在原处。" % card["key"])
            return False
        card["owner"] = None
        self.hand(p).append(card)
        return True

    def _destroy(self, card):
        self._remove_from_lines(card)
        self._to_discard(card)

    def _to_discard(self, card):
        self.state["discard"].append(card)
        sav = self.state["pending"].get("savior")
        if (isinstance(sav, dict) and sav.get("uid") == card["uid"]
                and not getattr(self, "_settling", False)):
            self.state["pending"]["savior"] = None
            self._log("【堕落救世主】离开战场，赌局作废。")
        sinner = self.state["pending"].get("sinner")
        if sinner and sinner.get("judge") == card["uid"]:
            self.state["pending"]["sinner"] = None
            self._log("【黑暗审判者】进了弃牌堆，「罪人」标记失效。")
            sinner = None
        if sinner and sinner["uid"] == card["uid"] and not self.state["over"]:
            self._set_winner(sinner["by"], "「罪人」落入弃牌堆")

    def _add_points(self, card, delta):
        if card.get("immune"):
            self._log("【%s】点数不会变动。" % card["key"])
            return
        card["points"] += delta
        if delta != 0 and card["points"] <= 0:
            self._ruin_if_dead(card)

    def _on_field(self, card):
        return any(c["uid"] == card["uid"]
                   for line in self.state["lines"] for c in line["cards"])

    def _ruin_if_dead(self, card):
        """点数掉到 0 或以下的战场牌自动进弃牌堆。"""
        if card["points"] > 0 or not self._on_field(card):
            return False
        self._log("【%s】点数降到 %+d，自动进入弃牌堆。" % (card["key"], card["points"]))
        self._destroy(card)
        return True

    def _scarlet(self, p):
        cards = self.field_cards(p)
        for c in list(cards):
            if c["effect"] == "scarlet":
                self._add_points(c, len(cards))
                self._log("【猩红主祭】按战场 %d 张牌 +%d → %+d。" %
                          (len(cards), len(cards), c["points"]))

    def _snapshot(self):
        st = self.state
        return {
            "deck": copy.deepcopy(st["deck"]),
            "discard": copy.deepcopy(st["discard"]),
            "hands": copy.deepcopy(st["hands"]),
            "lines": copy.deepcopy(st["lines"]),
            "pending": {
                "savior": st["pending"].get("savior"),
                "sinner": copy.deepcopy(st["pending"].get("sinner")),
                "reveal": st["pending"].get("reveal"),
            },
        }

    def _restore(self, snap):
        st = self.state
        st["deck"] = copy.deepcopy(snap["deck"])
        st["discard"] = copy.deepcopy(snap["discard"])
        st["hands"] = copy.deepcopy(snap["hands"])
        st["lines"] = copy.deepcopy(snap["lines"])
        st["pending"]["savior"] = snap["pending"].get("savior")
        st["pending"]["sinner"] = copy.deepcopy(snap["pending"].get("sinner"))
        st["pending"]["reveal"] = snap["pending"].get("reveal")

    def _controller_of(self, uid):
        for p in (0, 1):
            for c in self.state["hands"][p]:
                if c["uid"] == uid:
                    return p
        for line in self.state["lines"]:
            for c in line["cards"]:
                if c["uid"] == uid:
                    return c["owner"]
        return None

    def _savior_owner(self):
        sav = self.state["pending"].get("savior")
        if isinstance(sav, dict):
            return sav.get("by")
        return sav  # 兼容旧存档里的整数格式

    def _validate_savior(self):
        """堕落救世主被摧毁 / 被拿走 / 进弃牌堆，赌局立刻作废。"""
        st = self.state
        sav = st["pending"].get("savior")
        if not isinstance(sav, dict) or sav.get("settled"):
            return
        if self._controller_of(sav.get("uid")) != sav.get("by"):
            st["pending"]["savior"] = None
            self._log("【堕落救世主】已离场，赌局作废。")

    def _validate_sinner(self):
        """黑暗审判者被换走 / 销毁后，「罪人」标记失效。"""
        st = self.state
        sinner = st["pending"].get("sinner")
        if not sinner:
            return
        judge = sinner.get("judge")
        if judge is None:
            return
        if self._controller_of(judge) != sinner["by"]:
            st["pending"]["sinner"] = None
            self._log("【黑暗审判者】易主或离场，「罪人」标记失效。")

    def resign(self, p):
        """放弃当前对局，判对方赢。"""
        if self.state["over"]:
            return
        self.state["over"] = True
        self.state["winner"] = 1 - p
        self._log("%s 放弃了这一局。" % self._pname(p))

    def _random_of(self, seq):
        return self.rng.choice(seq) if seq else None

    def _set_winner(self, p, reason):
        st = self.state
        if st["over"]:
            return
        st["winner"] = p
        st["over"] = True
        self._log("%s 获胜（%s）。" % (self._pname(p), reason))

    def _draw_game(self):
        self.state["over"] = True
        self.state["winner"] = None
        self._log("和局。")

    def _pname(self, p):
        return "你" if p == 0 else "对手"

    def _log(self, text):
        self.state["log"].append(text)
        if len(self.state["log"]) > 400:
            del self.state["log"][:100]
