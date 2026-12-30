# -*- coding: utf-8 -*-
"""消消乐（三消）纯逻辑引擎，不依赖 Qt，可单独测试。

规则：
- 8×8 棋盘、6 种方块；
- 交换相邻两个方块，若形成横/竖 3 个及以上同色才生效（否则换回去）；
- 消除后上方方块下落、顶部补新方块，可能连锁；连锁第 n 次每块 10×n 分；
- 每关固定步数，达到目标分过关；步数用完未达标失败。
"""
import random

ROWS = 8
COLS = 8
TYPES = 6
TARGET_BASE = 1500
TARGET_STEP = 500


def adjacent(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1


class Match3:
    def __init__(self, level=1, rng=None):
        self.rng = rng or random.Random()
        self.rows = ROWS
        self.cols = COLS
        self.types = TYPES
        self.level = 1
        self.target = 0
        self.moves = 0
        self.score = 0
        self.won = False
        self.over = False
        self.last_gain = 0
        self.last_chain = 0
        self.last_cleared = 0
        self.board = []
        self._setup(level)

    # ---------------- 关卡 ----------------
    def _setup(self, level):
        self.level = max(1, int(level))
        self.target = TARGET_BASE + (self.level - 1) * TARGET_STEP
        self.moves = 0
        self.score = 0
        self.won = False
        self.over = False
        self.last_gain = 0
        self.last_chain = 0
        self.last_cleared = 0
        self.board = self._make_board()

    def restart(self):
        self._setup(self.level)

    def next_level(self):
        self._setup(self.level + 1)

    def start_level(self, level):
        self._setup(level)

    # ---------------- 棋盘 ----------------
    def _make_board(self):
        board = None
        for _ in range(500):
            b = [[-1] * self.cols for _ in range(self.rows)]
            for r in range(self.rows):
                for c in range(self.cols):
                    while True:
                        t = self.rng.randrange(self.types)
                        if c >= 2 and b[r][c - 1] == t and b[r][c - 2] == t:
                            continue
                        if r >= 2 and b[r - 1][c] == t and b[r - 2][c] == t:
                            continue
                        break
                    b[r][c] = t
            board = b
            self.board = b
            if not self.find_matches() and self.has_valid_move():
                return b
        # 极端情况下兜底
        self.board = board
        return board

    def find_matches(self, board=None):
        b = self.board if board is None else board
        rows, cols = self.rows, self.cols
        cells = set()
        for r in range(rows):
            c = 0
            while c < cols:
                t = b[r][c]
                if t is None or t < 0:
                    c += 1
                    continue
                end = c + 1
                while end < cols and b[r][end] == t:
                    end += 1
                if end - c >= 3:
                    for k in range(c, end):
                        cells.add((r, k))
                c = end
        for c in range(cols):
            r = 0
            while r < rows:
                t = b[r][c]
                if t is None or t < 0:
                    r += 1
                    continue
                end = r + 1
                while end < rows and b[end][c] == t:
                    end += 1
                if end - r >= 3:
                    for k in range(r, end):
                        cells.add((k, c))
                r = end
        return cells

    def has_valid_move(self):
        b = self.board
        rows, cols = self.rows, self.cols
        for r in range(rows):
            for c in range(cols):
                if c + 1 < cols:
                    b[r][c], b[r][c + 1] = b[r][c + 1], b[r][c]
                    ok = bool(self.find_matches(b))
                    b[r][c], b[r][c + 1] = b[r][c + 1], b[r][c]
                    if ok:
                        return True
                if r + 1 < rows:
                    b[r][c], b[r + 1][c] = b[r + 1][c], b[r][c]
                    ok = bool(self.find_matches(b))
                    b[r][c], b[r + 1][c] = b[r + 1][c], b[r][c]
                    if ok:
                        return True
        return False

    # ---------------- 交换与结算 ----------------
    def try_swap(self, a, b):
        """尝试交换相邻两格。返回 {'valid': bool, ...}。"""
        if self.over:
            return {"valid": False, "over": True}
        if not (0 <= a[0] < self.rows and 0 <= a[1] < self.cols
                and 0 <= b[0] < self.rows and 0 <= b[1] < self.cols):
            return {"valid": False}
        if not adjacent(a, b):
            return {"valid": False}
        ar, ac = a
        br, bc = b
        self.board[ar][ac], self.board[br][bc] = self.board[br][bc], self.board[ar][ac]
        if not self.find_matches():
            self.board[ar][ac], self.board[br][bc] = self.board[br][bc], self.board[ar][ac]
            return {"valid": False}

        chain = 0
        total_cleared = 0
        total_points = 0
        phases = []
        while True:
            matches = self.find_matches()
            if not matches:
                break
            before_clear = [row[:] for row in self.board]
            chain += 1
            pts = len(matches) * 10 * chain
            total_points += pts
            total_cleared += len(matches)
            for r, c in matches:
                self.board[r][c] = None
            before_fill = [row[:] for row in self.board]
            self._collapse_and_fill()
            after_fill = [row[:] for row in self.board]
            phases.append({
                "before_clear": before_clear,
                "cleared": sorted(matches),
                "before_fill": before_fill,
                "after_fill": after_fill,
                "chain": chain,
                "gain": pts,
            })

        self.score += total_points
        self.last_gain = total_points
        self.last_chain = chain
        self.last_cleared = total_cleared

        reshuffled = False
        if not self.has_valid_move():
            self.board = self._make_board()
            reshuffled = True

        if self.score >= self.target:
            self.won = True
            self.over = True

        return {
            "valid": True,
            "cleared": total_cleared,
            "points": total_points,
            "chain": chain,
            "reshuffled": reshuffled,
            "phases": phases,
        }

    def _collapse_and_fill(self):
        for c in range(self.cols):
            existing = [self.board[r][c] for r in range(self.rows)
                        if self.board[r][c] is not None]
            missing = self.rows - len(existing)
            new_col = [self.rng.randrange(self.types) for _ in range(missing)] + existing
            for r in range(self.rows):
                self.board[r][c] = new_col[r]
