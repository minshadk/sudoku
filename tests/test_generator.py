"""Unit tests for Sudoku puzzle and solution generation."""

import unittest

from sudoku.generator import DIFFICULTY_CLUES, generate_puzzle, generate_solution
from sudoku.solver import has_unique_solution
from sudoku.validator import is_board_complete_and_valid, is_valid_board


class TestGenerator(unittest.TestCase):
    def test_generate_solution_is_valid_and_complete(self):
        sol1 = generate_solution()
        sol2 = generate_solution()
        self.assertTrue(is_board_complete_and_valid(sol1))
        self.assertTrue(is_board_complete_and_valid(sol2))
        self.assertNotEqual(sol1, sol2)

    def test_generate_puzzle_difficulties_and_uniqueness(self):
        for difficulty, (min_clues, max_clues) in DIFFICULTY_CLUES.items():
            with self.subTest(difficulty=difficulty):
                puzzle, solution = generate_puzzle(difficulty)
                self.assertTrue(is_valid_board(puzzle))
                self.assertTrue(is_board_complete_and_valid(solution))
                self.assertTrue(has_unique_solution(puzzle))

                clues = sum(1 for r in range(9) for c in range(9) if puzzle[r][c] != 0)
                self.assertGreaterEqual(clues, min_clues - 2)
                self.assertLessEqual(clues, max_clues)

                for r in range(9):
                    for c in range(9):
                        if puzzle[r][c] != 0:
                            self.assertEqual(puzzle[r][c], solution[r][c])

    def test_seeded_daily_puzzle_is_deterministic(self):
        p1, s1 = generate_puzzle("medium", seed="daily-2026-12-28")
        p2, s2 = generate_puzzle("medium", seed="daily-2026-12-28")
        self.assertEqual(p1, p2)
        self.assertEqual(s1, s2)

    def test_invalid_difficulty_raises_value_error(self):
        with self.assertRaises(ValueError):
            generate_puzzle("impossible")


if __name__ == "__main__":
    unittest.main()
