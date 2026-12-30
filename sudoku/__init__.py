"""Core Sudoku package: generation, solving, validation, and game state."""

from .generator import DIFFICULTY_CLUES, generate_puzzle, generate_solution
from .solver import count_solutions, has_unique_solution, solve_board
from .validator import (
    find_conflicts,
    is_board_complete_and_valid,
    is_valid_board,
    is_valid_placement,
)

__all__ = [
    "DIFFICULTY_CLUES",
    "generate_puzzle",
    "generate_solution",
    "count_solutions",
    "has_unique_solution",
    "solve_board",
    "find_conflicts",
    "is_board_complete_and_valid",
    "is_valid_board",
    "is_valid_placement",
]
