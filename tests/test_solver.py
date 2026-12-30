"""Unit tests for the Sudoku solver and uniqueness checker."""

import unittest

from sudoku.solver import count_solutions, has_unique_solution, solve_board
from sudoku.validator import is_board_complete_and_valid


class TestSolver(unittest.TestCase):
    def test_solve_valid_puzzle(self):
        puzzle = [
            [5, 3, 0, 0, 7, 0, 0, 0, 0],
            [6, 0, 0, 1, 9, 5, 0, 0, 0],
            [0, 9, 8, 0, 0, 0, 0, 6, 0],
            [8, 0, 0, 0, 6, 0, 0, 0, 3],
            [4, 0, 0, 8, 0, 3, 0, 0, 1],
            [7, 0, 0, 0, 2, 0, 0, 0, 6],
            [0, 6, 0, 0, 0, 0, 2, 8, 0],
            [0, 0, 0, 4, 1, 9, 0, 0, 5],
            [0, 0, 0, 0, 8, 0, 0, 7, 9],
        ]
        solved = solve_board(puzzle)
        self.assertIsNotNone(solved)
        self.assertTrue(is_board_complete_and_valid(solved))
        # Ensure original clues are preserved
        for r in range(9):
            for c in range(9):
                if puzzle[r][c] != 0:
                    self.assertEqual(solved[r][c], puzzle[r][c])

    def test_unsolvable_puzzle_returns_none(self):
        # Row 0 has two 5s if we put 5 at (0, 2), or unsolvable constraint
        unsolvable = [
            [1, 2, 3, 4, 5, 6, 7, 8, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 9],
            [0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0],
        ]
        # (0, 8) must be 9, but col 8 already has 9 at (1, 8)
        self.assertIsNone(solve_board(unsolvable))
        self.assertEqual(count_solutions(unsolvable, limit=2), 0)
        self.assertFalse(has_unique_solution(unsolvable))

    def test_multiple_solutions_detected(self):
        almost_empty = [[0] * 9 for _ in range(9)]
        self.assertEqual(count_solutions(almost_empty, limit=2), 2)
        self.assertFalse(has_unique_solution(almost_empty))

    def test_unique_solution_detected(self):
        puzzle = [
            [5, 3, 0, 0, 7, 0, 0, 0, 0],
            [6, 0, 0, 1, 9, 5, 0, 0, 0],
            [0, 9, 8, 0, 0, 0, 0, 6, 0],
            [8, 0, 0, 0, 6, 0, 0, 0, 3],
            [4, 0, 0, 8, 0, 3, 0, 0, 1],
            [7, 0, 0, 0, 2, 0, 0, 0, 6],
            [0, 6, 0, 0, 0, 0, 2, 8, 0],
            [0, 0, 0, 4, 1, 9, 0, 0, 5],
            [0, 0, 0, 0, 8, 0, 0, 7, 9],
        ]
        self.assertTrue(has_unique_solution(puzzle))


if __name__ == "__main__":
    unittest.main()
