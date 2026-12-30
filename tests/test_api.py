"""Integration tests for Flask routes and server-side game state."""

import os
import tempfile
import unittest

from app import create_app


class TestSudokuAPI(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test_sudoku.db")
        self.app = create_app(db_path=self.db_path, secret_key="test-secret")
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_game_state_initializes_and_hides_solution(self):
        res = self.client.get("/game-state")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("state", data)
        state = data["state"]
        self.assertNotIn("solution", state)
        self.assertEqual(len(state["board"]), 9)
        self.assertEqual(state["mistakes"], 0)
        self.assertEqual(state["max_mistakes"], 3)

    def test_cannot_modify_fixed_cell(self):
        res = self.client.post("/new-game", json={"difficulty": "easy"})
        self.assertEqual(res.status_code, 200)
        puzzle = res.get_json()["state"]["puzzle"]

        fixed_r, fixed_c = next(
            (r, c) for r in range(9) for c in range(9) if puzzle[r][c] != 0
        )
        res = self.client.post(
            "/validate", json={"row": fixed_r, "col": fixed_c, "value": 1}
        )
        self.assertEqual(res.status_code, 403)

    def test_invalid_validate_inputs(self):
        self.client.get("/game-state")
        self.assertEqual(
            self.client.post("/validate", json={"row": -1, "col": 0, "value": 1}).status_code,
            400,
        )
        self.assertEqual(
            self.client.post("/validate", json={"row": 0, "col": 0, "value": 10}).status_code,
            400,
        )
        self.assertEqual(
            self.client.post("/validate", json={"row": "0", "col": 0, "value": 1}).status_code,
            400,
        )

    def test_hint_undo_redo_notes_pause_restart(self):
        res = self.client.post("/new-game", json={"difficulty": "easy"})
        state = res.get_json()["state"]
        puzzle = state["puzzle"]
        empty_r, empty_c = next(
            (r, c) for r in range(9) for c in range(9) if puzzle[r][c] == 0
        )

        # Toggle note
        note_res = self.client.post(
            "/notes", json={"row": empty_r, "col": empty_c, "value": 4}
        )
        self.assertEqual(note_res.status_code, 200)
        self.assertEqual(
            note_res.get_json()["state"]["notes"][empty_r][empty_c], [4]
        )

        # Hint on that cell
        hint_res = self.client.post(
            "/hint", json={"row": empty_r, "col": empty_c, "elapsed_seconds": 12}
        )
        self.assertEqual(hint_res.status_code, 200)
        hint_data = hint_res.get_json()
        self.assertEqual(hint_data["hint_cell"], [empty_r, empty_c])
        self.assertEqual(hint_data["state"]["hints_used"], 1)
        self.assertEqual(
            hint_data["state"]["board"][empty_r][empty_c], hint_data["hint_value"]
        )

        # Undo and redo
        undo_res = self.client.post("/undo", json={"elapsed_seconds": 15})
        self.assertEqual(undo_res.status_code, 200)
        self.assertEqual(undo_res.get_json()["state"]["board"][empty_r][empty_c], 0)

        redo_res = self.client.post("/redo", json={"elapsed_seconds": 16})
        self.assertEqual(redo_res.status_code, 200)
        self.assertEqual(
            redo_res.get_json()["state"]["board"][empty_r][empty_c],
            hint_data["hint_value"],
        )

        # Pause blocks moves
        pause_res = self.client.post("/pause", json={"elapsed_seconds": 20})
        self.assertTrue(pause_res.get_json()["state"]["paused"])
        blocked = self.client.post("/hint", json={})
        self.assertEqual(blocked.status_code, 400)

        # Unpause and restart
        self.client.post("/pause", json={"paused": False})
        restart_res = self.client.post("/restart")
        self.assertEqual(restart_res.status_code, 200)
        restarted = restart_res.get_json()["state"]
        self.assertEqual(restarted["hints_used"], 0)
        self.assertEqual(restarted["mistakes"], 0)
        self.assertEqual(restarted["board"], puzzle)

    def test_complete_game_via_hints_updates_statistics(self):
        res = self.client.post("/new-game", json={"difficulty": "easy"})
        state = res.get_json()["state"]
        empties = sum(
            1 for r in range(9) for c in range(9) if state["board"][r][c] == 0
        )

        for i in range(empties):
            hint_res = self.client.post("/hint", json={"elapsed_seconds": 30 + i})
            self.assertEqual(hint_res.status_code, 200)
            state = hint_res.get_json()["state"]

        self.assertTrue(state["completed"])
        stats_res = self.client.get("/statistics")
        self.assertEqual(stats_res.status_code, 200)
        stats = stats_res.get_json()["statistics"]
        self.assertGreaterEqual(stats["games_completed"], 1)
        self.assertIsNotNone(stats["best_time"])

    def test_mistake_limit_triggers_game_over(self):
        res = self.client.post(
            "/new-game", json={"difficulty": "easy", "max_mistakes": 2}
        )
        state = res.get_json()["state"]
        puzzle = state["puzzle"]
        # Find an empty cell and get its true value via hint on a separate cell?
        # Even simpler: try placing a number that already exists in that row!
        r, c = next(
            (rr, cc) for rr in range(9) for cc in range(9) if puzzle[rr][cc] == 0
        )
        wrong_num = next(val for val in puzzle[r] if val != 0)

        res1 = self.client.post("/validate", json={"row": r, "col": c, "value": wrong_num})
        self.assertEqual(res1.status_code, 200)
        self.assertFalse(res1.get_json()["correct"])
        self.assertEqual(res1.get_json()["state"]["mistakes"], 1)

        # Clear and enter wrong again
        self.client.post("/validate", json={"row": r, "col": c, "value": 0})
        res2 = self.client.post("/validate", json={"row": r, "col": c, "value": wrong_num})
        self.assertEqual(res2.status_code, 200)
        self.assertTrue(res2.get_json()["state"]["game_over"])


if __name__ == "__main__":
    unittest.main()
