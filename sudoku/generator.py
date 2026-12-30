"""Sudoku puzzle generator with difficulty levels and uniqueness guarantee."""

from __future__ import annotations

import random
from typing import Dict, Optional, Tuple

from .solver import Board, has_unique_solution, solve_board

DIFFICULTY_CLUES: Dict[str, Tuple[int, int]] = {
    "easy": (42, 46),
    "medium": (32, 36),
    "hard": (24, 28),
}


def generate_solution(rng: Optional[random.Random] = None) -> Board:
    """Generate a complete, valid 9x9 Sudoku solution using randomized backtracking."""
    empty: Board = [[0] * 9 for _ in range(9)]
    solved = solve_board(empty, randomize=True, rng=rng)
    if solved is None:  # pragma: no cover - empty board is always solvable
        raise RuntimeError("Failed to generate a valid Sudoku solution.")
    return solved


def generate_puzzle(
    difficulty: str = "medium",
    seed: Optional[int | str] = None,
) -> Tuple[Board, Board]:
    """
    Generate a Sudoku puzzle and its unique solution for the requested difficulty.

    Returns (puzzle, solution) where empty cells in `puzzle` are 0.
    """
    diff = difficulty.lower().strip()
    if diff not in DIFFICULTY_CLUES:
        raise ValueError(
            f"Invalid difficulty '{difficulty}'. Expected one of: {', '.join(DIFFICULTY_CLUES)}."
        )

    rng = random.Random(seed) if seed is not None else random.Random()
    min_clues, max_clues = DIFFICULTY_CLUES[diff]
    target_clues = rng.randint(min_clues, max_clues)

    # Try up to a few attempts to hit the target clue range cleanly
    best_puzzle: Optional[Board] = None
    best_solution: Optional[Board] = None
    best_clues = 81

    for _ in range(5):
        solution = generate_solution(rng=rng)
        puzzle = [row[:] for row in solution]
        positions = [(r, c) for r in range(9) for c in range(9)]
        rng.shuffle(positions)

        clues = 81
        for r, c in positions:
            if clues <= target_clues:
                break
            backup = puzzle[r][c]
            puzzle[r][c] = 0
            if has_unique_solution(puzzle):
                clues -= 1
            else:
                puzzle[r][c] = backup

        if clues <= max_clues:
            return puzzle, solution

        if clues < best_clues:
            best_clues = clues
            best_puzzle = puzzle
            best_solution = solution

    assert best_puzzle is not None and best_solution is not None
    return best_puzzle, best_solution
