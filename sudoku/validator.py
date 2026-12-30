"""Sudoku board and entry validation utilities."""

from __future__ import annotations

from typing import List, Optional, Set, Tuple

Board = List[List[int]]


def is_valid_placement(board: Board, row: int, col: int, num: int) -> bool:
    """
    Return True if placing `num` (1-9) at (row, col) does not conflict
    with any existing non-zero cell in the same row, column, or 3x3 box.
    """
    if not (0 <= row < 9 and 0 <= col < 9 and 1 <= num <= 9):
        return False

    for c in range(9):
        if c != col and board[row][c] == num:
            return False

    for r in range(9):
        if r != row and board[r][col] == num:
            return False

    box_r = (row // 3) * 3
    box_c = (col // 3) * 3
    for r in range(box_r, box_r + 3):
        for c in range(box_c, box_c + 3):
            if (r != row or c != col) and board[r][c] == num:
                return False

    return True


def find_conflicts(board: Board) -> Set[Tuple[int, int]]:
    """
    Return a set of (row, col) coordinates that violate Sudoku uniqueness rules
    in their row, column, or 3x3 box.
    """
    conflicts: Set[Tuple[int, int]] = set()

    # Check rows
    for r in range(9):
        seen: dict[int, List[Tuple[int, int]]] = {}
        for c in range(9):
            val = board[r][c]
            if val != 0:
                seen.setdefault(val, []).append((r, c))
        for coords in seen.values():
            if len(coords) > 1:
                conflicts.update(coords)

    # Check columns
    for c in range(9):
        seen = {}
        for r in range(9):
            val = board[r][c]
            if val != 0:
                seen.setdefault(val, []).append((r, c))
        for coords in seen.values():
            if len(coords) > 1:
                conflicts.update(coords)

    # Check 3x3 boxes
    for box_r in range(0, 9, 3):
        for box_c in range(0, 9, 3):
            seen = {}
            for r in range(box_r, box_r + 3):
                for c in range(box_c, box_c + 3):
                    val = board[r][c]
                    if val != 0:
                        seen.setdefault(val, []).append((r, c))
            for coords in seen.values():
                if len(coords) > 1:
                    conflicts.update(coords)

    return conflicts


def is_valid_board(board: Board) -> bool:
    """Return True if board is 9x9, contains integers 0-9, and has no conflicts."""
    if not isinstance(board, list) or len(board) != 9:
        return False
    for row in board:
        if not isinstance(row, list) or len(row) != 9:
            return False
        for val in row:
            if not isinstance(val, int) or isinstance(val, bool) or not (0 <= val <= 9):
                return False
    return len(find_conflicts(board)) == 0


def is_board_complete_and_valid(
    board: Board,
    solution: Optional[Board] = None,
) -> bool:
    """
    Return True if every cell is filled (1-9), there are no Sudoku rule conflicts,
    and (if `solution` is provided) the board matches `solution`.
    """
    if not is_valid_board(board):
        return False
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                return False
            if solution is not None and board[r][c] != solution[r][c]:
                return False
    return True
