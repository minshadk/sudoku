"""Game state management, statistics, and SQLite-backed session persistence."""

from __future__ import annotations

from contextlib import closing
import json
import os
import random
import sqlite3
import threading
import time
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from .generator import DIFFICULTY_CLUES, generate_puzzle
from .validator import find_conflicts, is_board_complete_and_valid

Board = List[List[int]]


def _empty_notes() -> List[List[List[int]]]:
    return [[[] for _ in range(9)] for _ in range(9)]


def _parse_int(value: Any) -> Optional[int]:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


class GameStore:
    """Thread-safe SQLite store for player games and statistics."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock, closing(self._connect()) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS games (
                    player_id TEXT PRIMARY KEY,
                    state_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS stats (
                    player_id TEXT PRIMARY KEY,
                    stats_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.commit()

    def load_game(self, player_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT state_json FROM games WHERE player_id = ?", (player_id,)
            ).fetchone()
            if row is None:
                return None
            return json.loads(row["state_json"])

    def save_game(self, player_id: str, state: Dict[str, Any]) -> None:
        payload = json.dumps(state)
        now = time.time()
        with self._lock, closing(self._connect()) as conn:
            conn.execute(
                """
                INSERT INTO games (player_id, state_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(player_id) DO UPDATE SET
                    state_json = excluded.state_json,
                    updated_at = excluded.updated_at
                """,
                (player_id, payload, now),
            )
            conn.commit()

    def load_stats(self, player_id: str) -> Dict[str, Any]:
        with self._lock, closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT stats_json FROM stats WHERE player_id = ?", (player_id,)
            ).fetchone()
            if row is None:
                return {
                    "games_played": 0,
                    "games_completed": 0,
                    "best_time": None,
                    "best_times": {"easy": None, "medium": None, "hard": None},
                    "daily_completed": [],
                }
            return json.loads(row["stats_json"])

    def save_stats(self, player_id: str, stats: Dict[str, Any]) -> None:
        payload = json.dumps(stats)
        now = time.time()
        with self._lock, closing(self._connect()) as conn:
            conn.execute(
                """
                INSERT INTO stats (player_id, stats_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(player_id) DO UPDATE SET
                    stats_json = excluded.stats_json,
                    updated_at = excluded.updated_at
                """,
                (player_id, payload, now),
            )
            conn.commit()


def create_new_game_state(
    difficulty: str = "medium",
    max_mistakes: int = 3,
    daily: bool = False,
) -> Dict[str, Any]:
    """Create a fresh game state dict (solution kept server-side)."""
    diff = difficulty.lower().strip()
    if diff not in DIFFICULTY_CLUES:
        raise ValueError(f"Unsupported difficulty: {difficulty}")

    seed = None
    daily_date = None
    if daily:
        daily_date = date.today().isoformat()
        diff = "medium"
        seed = f"daily-{daily_date}"

    puzzle, solution = generate_puzzle(diff, seed=seed)
    return {
        "difficulty": diff,
        "daily": daily,
        "daily_date": daily_date,
        "puzzle": puzzle,
        "board": [row[:] for row in puzzle],
        "solution": solution,
        "notes": _empty_notes(),
        "mistakes": 0,
        "max_mistakes": max_mistakes,
        "hints_used": 0,
        "elapsed_seconds": 0,
        "paused": False,
        "completed": False,
        "game_over": False,
        "undo_stack": [],
        "redo_stack": [],
    }


def _compute_incorrect_cells(state: Dict[str, Any]) -> List[List[int]]:
    board = state["board"]
    solution = state["solution"]
    incorrect: List[List[int]] = []
    for r in range(9):
        for c in range(9):
            val = board[r][c]
            if val != 0 and val != solution[r][c]:
                incorrect.append([r, c])
    return incorrect


def serialize_public_state(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Return client-safe game state. Never includes `solution`.
    """
    conflicts = sorted(list(find_conflicts(state["board"])))
    incorrect = _compute_incorrect_cells(state)
    return {
        "difficulty": state["difficulty"],
        "daily": state.get("daily", False),
        "daily_date": state.get("daily_date"),
        "puzzle": state["puzzle"],
        "board": state["board"],
        "notes": state["notes"],
        "mistakes": state["mistakes"],
        "max_mistakes": state["max_mistakes"],
        "hints_used": state["hints_used"],
        "elapsed_seconds": state["elapsed_seconds"],
        "paused": state["paused"],
        "completed": state["completed"],
        "game_over": state["game_over"],
        "can_undo": len(state["undo_stack"]) > 0,
        "can_redo": len(state["redo_stack"]) > 0,
        "conflicts": [[r, c] for r, c in conflicts],
        "incorrect_cells": incorrect,
    }


def _record_completion(
    store: GameStore, player_id: str, state: Dict[str, Any]
) -> None:
    stats = store.load_stats(player_id)
    stats["games_completed"] = stats.get("games_completed", 0) + 1
    elapsed = int(state.get("elapsed_seconds", 0))
    diff = state["difficulty"]

    best_time = stats.get("best_time")
    if best_time is None or elapsed < best_time:
        stats["best_time"] = elapsed

    best_times = stats.setdefault(
        "best_times", {"easy": None, "medium": None, "hard": None}
    )
    diff_best = best_times.get(diff)
    if diff_best is None or elapsed < diff_best:
        best_times[diff] = elapsed

    if state.get("daily") and state.get("daily_date"):
        daily_list = stats.setdefault("daily_completed", [])
        if state["daily_date"] not in daily_list:
            daily_list.append(state["daily_date"])

    store.save_stats(player_id, stats)


def apply_move(
    store: GameStore,
    player_id: str,
    state: Dict[str, Any],
    row: Any,
    col: Any,
    num: Any,
    elapsed_seconds: Any = None,
) -> Tuple[Dict[str, Any], int]:
    """Validate and apply a number entry (1-9) or erase (0) at (row, col)."""
    r = _parse_int(row)
    c = _parse_int(col)
    n = _parse_int(num)

    if r is None or c is None or n is None:
        return {"error": "row, col, and value must be integers."}, 400
    if not (0 <= r < 9 and 0 <= c < 9 and 0 <= n <= 9):
        return {"error": "row/col must be 0-8 and value must be 0-9."}, 400

    if state["paused"]:
        return {"error": "Game is paused."}, 400
    if state["completed"] or state["game_over"]:
        return {"error": "Game has already ended."}, 400
    if state["puzzle"][r][c] != 0:
        return {"error": "Cannot modify a fixed clue cell."}, 403

    elapsed = _parse_int(elapsed_seconds)
    if elapsed is not None and elapsed >= 0:
        state["elapsed_seconds"] = elapsed

    prev_val = state["board"][r][c]
    prev_notes = state["notes"][r][c][:]

    if prev_val == n:
        return {"state": serialize_public_state(state), "correct": True}, 200

    state["undo_stack"].append(
        {"type": "cell", "row": r, "col": c, "val": prev_val, "notes": prev_notes}
    )
    state["redo_stack"].clear()

    state["board"][r][c] = n
    if n != 0:
        state["notes"][r][c] = []

    is_correct = True
    if n != 0 and n != state["solution"][r][c]:
        is_correct = False
        state["mistakes"] += 1
        if state["mistakes"] >= state["max_mistakes"]:
            state["game_over"] = True

    if is_board_complete_and_valid(state["board"], state["solution"]):
        state["completed"] = True
        state["paused"] = False
        _record_completion(store, player_id, state)

    store.save_game(player_id, state)
    return {
        "state": serialize_public_state(state),
        "correct": is_correct,
    }, 200


def apply_note_toggle(
    store: GameStore,
    player_id: str,
    state: Dict[str, Any],
    row: Any,
    col: Any,
    num: Any,
    elapsed_seconds: Any = None,
) -> Tuple[Dict[str, Any], int]:
    """Toggle a pencil-mark candidate (1-9) in an empty editable cell."""
    r = _parse_int(row)
    c = _parse_int(col)
    n = _parse_int(num)

    if r is None or c is None or n is None:
        return {"error": "row, col, and value must be integers."}, 400
    if not (0 <= r < 9 and 0 <= c < 9 and 1 <= n <= 9):
        return {"error": "row/col must be 0-8 and note must be 1-9."}, 400
    if state["paused"]:
        return {"error": "Game is paused."}, 400
    if state["completed"] or state["game_over"]:
        return {"error": "Game has already ended."}, 400
    if state["puzzle"][r][c] != 0:
        return {"error": "Cannot add notes to a fixed clue cell."}, 403
    if state["board"][r][c] != 0:
        return {"error": "Cannot add notes to a filled cell."}, 400

    elapsed = _parse_int(elapsed_seconds)
    if elapsed is not None and elapsed >= 0:
        state["elapsed_seconds"] = elapsed

    prev_notes = state["notes"][r][c][:]
    state["undo_stack"].append(
        {
            "type": "cell",
            "row": r,
            "col": c,
            "val": state["board"][r][c],
            "notes": prev_notes,
        }
    )
    state["redo_stack"].clear()

    cell_notes = state["notes"][r][c]
    if n in cell_notes:
        cell_notes.remove(n)
    else:
        cell_notes.append(n)
        cell_notes.sort()

    store.save_game(player_id, state)
    return {"state": serialize_public_state(state)}, 200


def apply_undo(
    store: GameStore,
    player_id: str,
    state: Dict[str, Any],
    elapsed_seconds: Any = None,
) -> Tuple[Dict[str, Any], int]:
    if state["paused"] or state["completed"] or state["game_over"]:
        return {"error": "Cannot undo while paused or after game end."}, 400
    if not state["undo_stack"]:
        return {"state": serialize_public_state(state)}, 200

    elapsed = _parse_int(elapsed_seconds)
    if elapsed is not None and elapsed >= 0:
        state["elapsed_seconds"] = elapsed

    entry = state["undo_stack"].pop()
    r, c = entry["row"], entry["col"]
    state["redo_stack"].append(
        {
            "type": "cell",
            "row": r,
            "col": c,
            "val": state["board"][r][c],
            "notes": state["notes"][r][c][:],
        }
    )
    state["board"][r][c] = entry["val"]
    state["notes"][r][c] = entry["notes"]

    store.save_game(player_id, state)
    return {"state": serialize_public_state(state)}, 200


def apply_redo(
    store: GameStore,
    player_id: str,
    state: Dict[str, Any],
    elapsed_seconds: Any = None,
) -> Tuple[Dict[str, Any], int]:
    if state["paused"] or state["completed"] or state["game_over"]:
        return {"error": "Cannot redo while paused or after game end."}, 400
    if not state["redo_stack"]:
        return {"state": serialize_public_state(state)}, 200

    elapsed = _parse_int(elapsed_seconds)
    if elapsed is not None and elapsed >= 0:
        state["elapsed_seconds"] = elapsed

    entry = state["redo_stack"].pop()
    r, c = entry["row"], entry["col"]
    state["undo_stack"].append(
        {
            "type": "cell",
            "row": r,
            "col": c,
            "val": state["board"][r][c],
            "notes": state["notes"][r][c][:],
        }
    )
    state["board"][r][c] = entry["val"]
    state["notes"][r][c] = entry["notes"]

    if is_board_complete_and_valid(state["board"], state["solution"]):
        state["completed"] = True
        state["paused"] = False
        _record_completion(store, player_id, state)

    store.save_game(player_id, state)
    return {"state": serialize_public_state(state)}, 200


def apply_hint(
    store: GameStore,
    player_id: str,
    state: Dict[str, Any],
    row: Any = None,
    col: Any = None,
    elapsed_seconds: Any = None,
) -> Tuple[Dict[str, Any], int]:
    """Reveal the correct number for an empty (or selected editable) cell."""
    if state["paused"]:
        return {"error": "Game is paused."}, 400
    if state["completed"] or state["game_over"]:
        return {"error": "Game has already ended."}, 400

    elapsed = _parse_int(elapsed_seconds)
    if elapsed is not None and elapsed >= 0:
        state["elapsed_seconds"] = elapsed

    board = state["board"]
    solution = state["solution"]

    target: Optional[Tuple[int, int]] = None
    r = _parse_int(row)
    c = _parse_int(col)
    if (
        r is not None
        and c is not None
        and 0 <= r < 9
        and 0 <= c < 9
        and state["puzzle"][r][c] == 0
        and board[r][c] != solution[r][c]
    ):
        target = (r, c)

    if target is None:
        empty_cells = [
            (rr, cc) for rr in range(9) for cc in range(9) if board[rr][cc] == 0
        ]
        if not empty_cells:
            empty_cells = [
                (rr, cc)
                for rr in range(9)
                for cc in range(9)
                if state["puzzle"][rr][cc] == 0 and board[rr][cc] != solution[rr][cc]
            ]
        if not empty_cells:
            return {"error": "No cells available for a hint."}, 400
        target = random.choice(empty_cells)

    tr, tc = target
    state["undo_stack"].append(
        {
            "type": "cell",
            "row": tr,
            "col": tc,
            "val": board[tr][tc],
            "notes": state["notes"][tr][tc][:],
        }
    )
    state["redo_stack"].clear()

    board[tr][tc] = solution[tr][tc]
    state["notes"][tr][tc] = []
    state["hints_used"] += 1

    if is_board_complete_and_valid(board, solution):
        state["completed"] = True
        state["paused"] = False
        _record_completion(store, player_id, state)

    store.save_game(player_id, state)
    return {
        "state": serialize_public_state(state),
        "hint_cell": [tr, tc],
        "hint_value": solution[tr][tc],
    }, 200


def restart_game(
    store: GameStore,
    player_id: str,
    state: Dict[str, Any],
) -> Dict[str, Any]:
    """Reset the current puzzle back to its initial state."""
    state["board"] = [row[:] for row in state["puzzle"]]
    state["notes"] = _empty_notes()
    state["mistakes"] = 0
    state["hints_used"] = 0
    state["elapsed_seconds"] = 0
    state["paused"] = False
    state["completed"] = False
    state["game_over"] = False
    state["undo_stack"] = []
    state["redo_stack"] = []
    store.save_game(player_id, state)
    return serialize_public_state(state)
