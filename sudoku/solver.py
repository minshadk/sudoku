"""Backtracking Sudoku solver and uniqueness checker."""

from __future__ import annotations

import random
from typing import List, Optional, Tuple

Board = List[List[int]]


def get_candidates(board: Board, row: int, col: int) -> List[int]:
    """Return all valid digits (1-9) that can be placed at (row, col)."""
    if board[row][col] != 0:
        return []

    used = set(board[row])
    for r in range(9):
        used.add(board[r][col])

    box_r = (row // 3) * 3
    box_c = (col // 3) * 3
    for r in range(box_r, box_r + 3):
        for c in range(box_c, box_c + 3):
            used.add(board[r][c])

    return [n for n in range(1, 10) if n not in used]


def find_empty_mrv(board: Board) -> Optional[Tuple[int, int, List[int]]]:
    """Find the empty cell with the fewest valid candidates (MRV heuristic)."""
    best: Optional[Tuple[int, int, List[int]]] = None
    best_len = 10

    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                candidates = get_candidates(board, r, c)
                if len(candidates) == 0:
                    return (r, c, [])
                if len(candidates) < best_len:
                    best = (r, c, candidates)
                    best_len = len(candidates)
                    if best_len == 1:
                        return best
    return best


def solve_board(
    board: Board,
    randomize: bool = False,
    rng: Optional[random.Random] = None,
) -> Optional[Board]:
    """
    Return a solved copy of the 9x9 Sudoku board, or None if unsolvable.
    Uses backtracking with Minimum Remaining Values (MRV).
    """
    working = [row[:] for row in board]
    rand = rng or random

    def _backtrack() -> bool:
        cell = find_empty_mrv(working)
        if cell is None:
            return True
        r, c, candidates = cell
        if not candidates:
            return False
        if randomize:
            candidates = candidates[:]
            rand.shuffle(candidates)
        for num in candidates:
            working[r][c] = num
            if _backtrack():
                return True
            working[r][c] = 0
        return False

    if _backtrack():
        return working
    return None


def count_solutions(board: Board, limit: int = 2) -> int:
    """
    Count the number of valid solutions for the given board, stopping at `limit`.
    """
    working = [row[:] for row in board]
    count = 0

    def _backtrack() -> None:
        nonlocal count
        if count >= limit:
            return
        cell = find_empty_mrv(working)
        if cell is None:
            count += 1
            return
        r, c, candidates = cell
        if not candidates:
            return
        for num in candidates:
            working[r][c] = num
            _backtrack()
            working[r][c] = 0
            if count >= limit:
                return

    _backtrack()
    return count


def has_unique_solution(board: Board) -> bool:
    """Return True if the board has exactly one valid Sudoku solution."""
    return count_solutions(board, limit=2) == 1
