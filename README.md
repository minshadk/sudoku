# Sudoku Game (Python Flask)

A full-stack, browser-based Sudoku game built with Python, Flask, HTML5, CSS3, and Vanilla JavaScript.

## Features

- **Dynamic Puzzle Generation**: Randomized backtracking generator with Minimum Remaining Values (MRV) solver and uniqueness verification—every puzzle has exactly one valid solution.
- **Difficulty Levels**: Easy, Medium, and Hard with distinct clue counts, plus a deterministic **Daily Challenge**.
- **Server-Side Security & Persistence**: Solutions stay strictly on the server; game state, undo/redo history, notes, and statistics are persisted per session in SQLite (`instance/sudoku.db`).
- **Interactive Board**:
  - Highlights selected cell, related row/column/3×3 box, and matching numbers.
  - Protects pre-filled clue cells from modification.
  - Real-time conflict & mistake detection with configurable max mistakes (3, 5, or 10).
  - Notes (pencil marks) mode, Undo/Redo, Erase, Hint system, Pause/Resume overlay, and Timer.
  - Keyboard navigation (Arrow keys, `1–9`, `Backspace`/`Delete`, `N` for notes, `P` for pause, `Ctrl+Z`/`Ctrl+Y` for undo/redo).
- **Light & Dark Themes**: Persisted in `localStorage`, with responsive desktop and mobile layouts.

## Project Structure

```
sudoku-game/
├── app.py
├── requirements.txt
├── README.md
├── sudoku/
│   ├── __init__.py
│   ├── generator.py
│   ├── solver.py
│   ├── validator.py
│   └── game.py
├── templates/
│   └── index.html
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── game.js
└── tests/
    ├── test_api.py
    ├── test_generator.py
    ├── test_solver.py
    └── test_validator.py
```

## Setup & Running Locally

1. **Navigate to the project directory:**
   ```bash
   cd sudoku-game
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   python app.py
   ```

4. **Open in your browser:**
   Visit [http://127.0.0.1:5000](http://127.0.0.1:5000)

## Running Tests

```bash
python -m unittest discover -s tests -v
```
