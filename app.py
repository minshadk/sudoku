"""Flask application for the Sudoku game."""

from __future__ import annotations

import os
import secrets
from typing import Any, Dict, Optional

from flask import Flask, jsonify, render_template, request, session

from sudoku.game import (
    GameStore,
    apply_hint,
    apply_move,
    apply_note_toggle,
    apply_redo,
    apply_undo,
    create_new_game_state,
    restart_game,
    serialize_public_state,
)


def _load_or_create_secret_key(instance_dir: str) -> str:
    env_key = os.environ.get("SUDOKU_SECRET_KEY")
    if env_key:
        return env_key
    os.makedirs(instance_dir, exist_ok=True)
    key_path = os.path.join(instance_dir, ".secret_key")
    if os.path.exists(key_path):
        with open(key_path, "r", encoding="utf-8") as f:
            existing = f.read().strip()
            if existing:
                return existing
    new_key = secrets.token_hex(32)
    with open(key_path, "w", encoding="utf-8") as f:
        f.write(new_key)
    return new_key


def create_app(
    db_path: Optional[str] = None,
    secret_key: Optional[str] = None,
) -> Flask:
    app = Flask(__name__)
    instance_dir = os.path.join(app.root_path, "instance")
    app.secret_key = secret_key or _load_or_create_secret_key(instance_dir)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    resolved_db = db_path or os.path.join(instance_dir, "sudoku.db")
    store = GameStore(resolved_db)

    def _get_player_id() -> str:
        pid = session.get("player_id")
        if not isinstance(pid, str) or not pid:
            pid = secrets.token_urlsafe(16)
            session["player_id"] = pid
        return pid

    def _get_json_body() -> Dict[str, Any]:
        data = request.get_json(silent=True)
        return data if isinstance(data, dict) else {}

    def _ensure_game(pid: str) -> Dict[str, Any]:
        state = store.load_game(pid)
        if state is None:
            state = create_new_game_state(difficulty="medium", max_mistakes=3)
            store.save_game(pid, state)
            stats = store.load_stats(pid)
            stats["games_played"] = stats.get("games_played", 0) + 1
            store.save_stats(pid, stats)
        return state

    @app.get("/")
    def index():
        _get_player_id()
        return render_template("index.html")

    @app.get("/game-state")
    def game_state():
        pid = _get_player_id()
        state = _ensure_game(pid)
        return jsonify({"state": serialize_public_state(state)}), 200

    @app.post("/new-game")
    def new_game():
        pid = _get_player_id()
        data = _get_json_body()
        difficulty = data.get("difficulty", "medium")
        daily = bool(data.get("daily", False))
        max_mistakes = data.get("max_mistakes", 3)

        if not isinstance(difficulty, str):
            return jsonify({"error": "Invalid difficulty."}), 400
        if (
            not isinstance(max_mistakes, int)
            or isinstance(max_mistakes, bool)
            or not (1 <= max_mistakes <= 10)
        ):
            return jsonify({"error": "max_mistakes must be between 1 and 10."}), 400

        try:
            state = create_new_game_state(
                difficulty=difficulty,
                max_mistakes=max_mistakes,
                daily=daily,
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        store.save_game(pid, state)
        stats = store.load_stats(pid)
        stats["games_played"] = stats.get("games_played", 0) + 1
        store.save_stats(pid, stats)

        return jsonify({"state": serialize_public_state(state)}), 200

    @app.post("/validate")
    def validate():
        pid = _get_player_id()
        state = store.load_game(pid)
        if state is None:
            return jsonify({"error": "No active game found."}), 400

        data = _get_json_body()
        payload, status = apply_move(
            store=store,
            player_id=pid,
            state=state,
            row=data.get("row"),
            col=data.get("col"),
            num=data.get("value"),
            elapsed_seconds=data.get("elapsed_seconds"),
        )
        return jsonify(payload), status

    @app.post("/notes")
    def notes():
        pid = _get_player_id()
        state = store.load_game(pid)
        if state is None:
            return jsonify({"error": "No active game found."}), 400

        data = _get_json_body()
        payload, status = apply_note_toggle(
            store=store,
            player_id=pid,
            state=state,
            row=data.get("row"),
            col=data.get("col"),
            num=data.get("value"),
            elapsed_seconds=data.get("elapsed_seconds"),
        )
        return jsonify(payload), status

    @app.post("/undo")
    def undo():
        pid = _get_player_id()
        state = store.load_game(pid)
        if state is None:
            return jsonify({"error": "No active game found."}), 400

        data = _get_json_body()
        payload, status = apply_undo(
            store=store,
            player_id=pid,
            state=state,
            elapsed_seconds=data.get("elapsed_seconds"),
        )
        return jsonify(payload), status

    @app.post("/redo")
    def redo():
        pid = _get_player_id()
        state = store.load_game(pid)
        if state is None:
            return jsonify({"error": "No active game found."}), 400

        data = _get_json_body()
        payload, status = apply_redo(
            store=store,
            player_id=pid,
            state=state,
            elapsed_seconds=data.get("elapsed_seconds"),
        )
        return jsonify(payload), status

    @app.post("/hint")
    def hint():
        pid = _get_player_id()
        state = store.load_game(pid)
        if state is None:
            return jsonify({"error": "No active game found."}), 400

        data = _get_json_body()
        payload, status = apply_hint(
            store=store,
            player_id=pid,
            state=state,
            row=data.get("row"),
            col=data.get("col"),
            elapsed_seconds=data.get("elapsed_seconds"),
        )
        return jsonify(payload), status

    @app.post("/restart")
    def restart():
        pid = _get_player_id()
        state = store.load_game(pid)
        if state is None:
            return jsonify({"error": "No active game found."}), 400

        public_state = restart_game(store, pid, state)
        return jsonify({"state": public_state}), 200

    @app.post("/pause")
    def pause():
        pid = _get_player_id()
        state = store.load_game(pid)
        if state is None:
            return jsonify({"error": "No active game found."}), 400

        if state["completed"] or state["game_over"]:
            return jsonify({"error": "Cannot pause a finished game."}), 400

        data = _get_json_body()
        elapsed = data.get("elapsed_seconds")
        if isinstance(elapsed, int) and not isinstance(elapsed, bool) and elapsed >= 0:
            state["elapsed_seconds"] = elapsed

        if "paused" in data and isinstance(data["paused"], bool):
            state["paused"] = data["paused"]
        else:
            state["paused"] = not state["paused"]

        store.save_game(pid, state)
        return jsonify({"state": serialize_public_state(state)}), 200

    @app.post("/save-game")
    def save_game():
        pid = _get_player_id()
        state = store.load_game(pid)
        if state is None:
            return jsonify({"error": "No active game found."}), 400

        data = _get_json_body()
        elapsed = data.get("elapsed_seconds")
        if isinstance(elapsed, int) and not isinstance(elapsed, bool) and elapsed >= 0:
            if not state["completed"] and not state["game_over"]:
                state["elapsed_seconds"] = elapsed

        store.save_game(pid, state)
        return jsonify({"saved": True, "state": serialize_public_state(state)}), 200

    @app.get("/statistics")
    def statistics():
        pid = _get_player_id()
        stats = store.load_stats(pid)
        return jsonify({"statistics": stats}), 200

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
