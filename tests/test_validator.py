"""Unit tests for Sudoku validation rules."""

import unittest

from sudoku.validator import (
    find_conflicts,
    is_board_complete_and_valid,
    is_valid_board,
    is_valid_placement,
)


class TestValidator(unittest.TestCase):
    def setUp(self):
        self.valid_solution = [
            [5, 3, 4, 6, 7, 8, 9, 1, 2],
            [6, 7, 2, 1, 9, 5, 3, 4, 8],
            [1, 9, 8, 3, 4, 2, 5, 6, 7],
            [8, 5, 9, 7, 6, 1, 4, 2, 3],
            [4, 2, 6, 8, 5, 3, 7, 9, 1],
            [7, 1, 3, 9, 2, 4, 8, 5, 6],
            [9, 6, 1, 5, 3, 7, 2, 8, 4],
            [2, 8, 7, 4, 1, 9, 6, 3, 5],
            [3, 4, 5, 2, 8, 6, 1, 7, 9],
        ]

    def test_row_conflict_detected(self):
        board = [row[:] for row in self.valid_solution]
        board[0][1] = 5  # Duplicate 5 in row 0
        conflicts = find_conflicts(board)
        self.assertIn((0, 0), conflicts)
        self.assertIn((0, 1), conflicts)
        self.assertFalse(is_valid_board(board))

    def test_column_conflict_detected(self):
        board = [row[:] for row in self.valid_solution]
        board[1][0] = 5  # Duplicate 5 in col 0
        conflicts = find_conflicts(board)
        self.assertIn((0, 0), conflicts)
        self.assertIn((1, 0), conflicts)
        self.assertFalse(is_valid_board(board))

    def test_box_conflict_detected(self):
        board = [row[:] for row in self.valid_solution]
        board[1][1] = 5  # Duplicate 5 in top-left 3x3 box
        conflicts = find_conflicts(board)
        self.assertIn((0, 0), conflicts)
        self.assertIn((1, 1), conflicts)
        self.assertFalse(is_valid_board(board))

    def test_is_valid_placement(self):
        board = [row[:] for row in self.valid_solution]
        board[0][2] = 0
        self.assertTrue(is_valid_placement(board, 0, 2, 4))
        self.assertFalse(is_valid_placement(board, 0, 2, 5))  # row conflict
        self.assertFalse(is_valid_placement(board, 0, 2, 8))  # box/col conflict
        self.assertFalse(is_valid_placement(board, 0, 2, 10))  # out of range

    def test_complete_and_valid_checks_solution(self):
        self.assertTrue(is_board_complete_and_valid(self.valid_solution, self.valid_solution))

        incomplete = [row[:] for row in self.valid_solution]
        incomplete[0][0] = 0
        self.assertFalse(is_board_complete_and_valid(incomplete, self.valid_solution))

        # Swapped valid-looking board that doesn't match given solution
        other = [row[:] for row in self.valid_solution]
        other[0][0] = 9
        self.assertFalse(is_board_complete_and_valid(other, self.valid_solution))

    def test_invalid_board_dimensions_or_types(self):
        self.assertFalse(is_valid_board([[0] * 8 for _ in range(9)]))
        bad_val = [[0] * 9 for _ in range(9)]
        bad_val[0][0] = True
        self.assertFalse(is_valid_board(bad_val))


if __name__ == "__main__":
    unittest.main()
