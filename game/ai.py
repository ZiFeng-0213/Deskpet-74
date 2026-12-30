# -*- coding: utf-8 -*-
"""简单 AI：把每个合法走法在克隆局面上走一遍，按局面打分挑最好的。
不做多回合推演，够用但不难打。
"""
import random

from .engine import Game


def evaluate(game, p):
    st = game.state
    if st["over"]:
        if st["winner"] == p:
            return 10 ** 6
        if st["winner"] == 1 - p:
            return -10 ** 6
        return 0

    score = 0
    for line in st["lines"]:
        if line["settled"]:
            if line["owner"] == p:
                score += 260
            elif line["owner"] == 1 - p:
                score -= 260
            continue
        s = [0, 0]
        for c in line["cards"]:
            s[c["owner"]] += c["points"]
        score += (s[p] - s[1 - p]) * 7
        if len(line["cards"]) == 2:
            score += 30 if s[p] >= s[1 - p] else -30

    score += (len(st["hands"][p]) - len(st["hands"][1 - p])) * 2
    if st["pending"].get("sinner") and st["pending"]["sinner"].get("by") == p:
        score += 15
    return score


def choose(game, p, rng=None):
    """返回 (hand_index, line_index, choice)，没有合法走法时返回 None。"""
    rng = rng or game.rng
    moves = game.legal_moves(p)
    if not moves:
        return None

    best_score = None
    best = []
    for move in moves:
        sim = game.clone()
        try:
            sim.play(p, move[0], move[1], move[2])
        except (RuntimeError, ValueError):
            continue
        score = evaluate(sim, p) + rng.random() * 4
        if best_score is None or score > best_score + 1e-9:
            best_score = score
            best = [move]
        elif abs(score - best_score) <= 1e-9:
            best.append(move)
    if not best:
        return None
    return rng.choice(best)
