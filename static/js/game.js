(() => {
  "use strict";

  const boardEl = document.getElementById("sudoku-board");
  const pauseOverlay = document.getElementById("pause-overlay");
  const feedbackEl = document.getElementById("feedback-banner");

  const statusDifficulty = document.getElementById("status-difficulty");
  const statusMistakes = document.getElementById("status-mistakes");
  const statusHints = document.getElementById("status-hints");
  const statusTimer = document.getElementById("status-timer");
  const dailyBadge = document.getElementById("daily-badge");

  const undoBtn = document.getElementById("undo-btn");
  const redoBtn = document.getElementById("redo-btn");
  const eraseBtn = document.getElementById("erase-btn");
  const notesBtn = document.getElementById("notes-btn");
  const notesStateEl = document.getElementById("notes-state");
  const hintBtn = document.getElementById("hint-btn");
  const pauseBtn = document.getElementById("pause-btn");
  const pauseIcon = document.getElementById("pause-icon");
  const pauseLabel = document.getElementById("pause-label");
  const resumeBtn = document.getElementById("resume-btn");

  const newGameBtn = document.getElementById("new-game-btn");
  const restartBtn = document.getElementById("restart-btn");
  const dailyBtn = document.getElementById("daily-btn");
  const maxMistakesSelect = document.getElementById("max-mistakes-select");

  const themeToggle = document.getElementById("theme-toggle");
  const themeIcon = document.getElementById("theme-icon");

  const resultModal = document.getElementById("result-modal");
  const resultTitle = document.getElementById("result-title");
  const resultSubtitle = document.getElementById("result-subtitle");
  const resultTime = document.getElementById("result-time");
  const resultMistakes = document.getElementById("result-mistakes");
  const resultHints = document.getElementById("result-hints");
  const modalRestartBtn = document.getElementById("modal-restart-btn");
  const modalNewGameBtn = document.getElementById("modal-new-game-btn");

  const statsBtn = document.getElementById("stats-btn");
  const statsModal = document.getElementById("stats-modal");
  const closeStatsBtn = document.getElementById("close-stats-btn");

  let gameState = null;
  let selectedCell = null; // { row, col }
  let notesMode = false;
  let elapsedSeconds = 0;
  let timerHandle = null;
  let modalShownForEnd = false;
  let flashCell = null;

  function formatTime(secs) {
    if (secs === null || secs === undefined) return "--:--";
    const m = Math.floor(secs / 60);
    const s = secs % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  function setFeedback(message, type = "") {
    feedbackEl.textContent = message;
    feedbackEl.className = "feedback-banner" + (type ? ` ${type}` : "");
  }

  async function api(url, method = "GET", body = null) {
    const opts = {
      method,
      headers: { "Content-Type": "application/json" },
    };
    if (body !== null) {
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(url, opts);
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "Request failed");
    }
    return data;
  }

  function syncTimerLoop() {
    if (timerHandle) {
      clearInterval(timerHandle);
      timerHandle = null;
    }
    if (!gameState || gameState.paused || gameState.completed || gameState.game_over) {
      return;
    }
    timerHandle = setInterval(() => {
      elapsedSeconds += 1;
      statusTimer.textContent = formatTime(elapsedSeconds);
    }, 1000);
  }

  function buildGridDOM() {
    boardEl.innerHTML = "";
    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        const cell = document.createElement("div");
        cell.className = "cell";
        cell.dataset.row = String(r);
        cell.dataset.col = String(c);
        cell.setAttribute("role", "gridcell");
        cell.setAttribute("tabindex", "0");
        cell.addEventListener("click", () => {
          selectedCell = { row: r, col: c };
          renderBoard();
        });
        boardEl.appendChild(cell);
      }
    }
  }

  function renderBoard() {
    if (!gameState) return;

    const { puzzle, board, notes, conflicts, incorrect_cells } = gameState;
    const conflictSet = new Set(conflicts.map(([r, c]) => `${r},${c}`));
    const incorrectSet = new Set(incorrect_cells.map(([r, c]) => `${r},${c}`));

    const selVal =
      selectedCell && board[selectedCell.row][selectedCell.col] !== 0
        ? board[selectedCell.row][selectedCell.col]
        : null;

    const digitCounts = Array(10).fill(0);
    for (let r = 0; r < 9; r++) {
      for (let c = 0; c < 9; c++) {
        const v = board[r][c];
        if (v >= 1 && v <= 9) digitCounts[v] += 1;
      }
    }

    document.querySelectorAll(".num-btn").forEach((btn) => {
      const n = Number(btn.dataset.num);
      btn.classList.toggle("completed-digit", digitCounts[n] >= 9);
    });

    const cells = boardEl.children;
    for (let i = 0; i < cells.length; i++) {
      const cell = cells[i];
      const r = Number(cell.dataset.row);
      const c = Number(cell.dataset.col);
      const val = board[r][c];
      const isFixed = puzzle[r][c] !== 0;

      cell.className = "cell";
      if (isFixed) cell.classList.add("fixed");

      if (selectedCell) {
        const sr = selectedCell.row;
        const sc = selectedCell.col;
        const sameBox =
          Math.floor(r / 3) === Math.floor(sr / 3) &&
          Math.floor(c / 3) === Math.floor(sc / 3);
        if (r === sr && c === sc) {
          cell.classList.add("selected");
        } else if (r === sr || c === sc || sameBox) {
          cell.classList.add("peer");
        }
      }

      if (selVal !== null && val === selVal) {
        cell.classList.add("same-number");
      }

      if (conflictSet.has(`${r},${c}`) || incorrectSet.has(`${r},${c}`)) {
        cell.classList.add("error");
      }

      if (flashCell && flashCell[0] === r && flashCell[1] === c) {
        cell.classList.add("hint-flash");
      }

      if (val !== 0) {
        cell.textContent = String(val);
      } else {
        const cellNotes = notes[r][c];
        if (cellNotes && cellNotes.length > 0) {
          const noteSet = new Set(cellNotes);
          const grid = document.createElement("div");
          grid.className = "notes-grid";
          for (let n = 1; n <= 9; n++) {
            const span = document.createElement("span");
            span.className = "note-num";
            span.textContent = noteSet.has(n) ? String(n) : "";
            grid.appendChild(span);
          }
          cell.innerHTML = "";
          cell.appendChild(grid);
        } else {
          cell.textContent = "";
        }
      }
    }
  }

  function renderStatusAndControls() {
    if (!gameState) return;

    const diffLabel =
      gameState.difficulty.charAt(0).toUpperCase() + gameState.difficulty.slice(1);
    statusDifficulty.textContent = diffLabel;
    statusMistakes.textContent = `${gameState.mistakes} / ${gameState.max_mistakes}`;
    statusHints.textContent = String(gameState.hints_used);
    statusTimer.textContent = formatTime(elapsedSeconds);
    dailyBadge.classList.toggle("hidden", !gameState.daily);

    document.querySelectorAll(".diff-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.difficulty === gameState.difficulty);
    });

    pauseOverlay.classList.toggle("hidden", !gameState.paused);
    pauseIcon.textContent = gameState.paused ? "▶" : "⏸";
    pauseLabel.textContent = gameState.paused ? "Resume" : "Pause";

    const ended = gameState.completed || gameState.game_over;
    undoBtn.disabled = !gameState.can_undo || gameState.paused || ended;
    redoBtn.disabled = !gameState.can_redo || gameState.paused || ended;
    eraseBtn.disabled = gameState.paused || ended;
    hintBtn.disabled = gameState.paused || ended;
    pauseBtn.disabled = ended;

    if ((gameState.completed || gameState.game_over) && !modalShownForEnd) {
      modalShownForEnd = true;
      showResultModal();
    }
  }

  function applyState(newState, { resetModal = false } = {}) {
    gameState = newState;
    elapsedSeconds = newState.elapsed_seconds || 0;
    if (resetModal) {
      modalShownForEnd = false;
      resultModal.classList.add("hidden");
    }
    renderBoard();
    renderStatusAndControls();
    syncTimerLoop();
  }

  function showResultModal() {
    if (gameState.completed) {
      resultTitle.textContent = "Puzzle Solved!";
      resultSubtitle.textContent = `Congratulations! You completed the ${gameState.difficulty} puzzle.`;
    } else {
      resultTitle.textContent = "Game Over";
      resultSubtitle.textContent = `You reached ${gameState.max_mistakes} mistakes. Try restarting or starting a new puzzle.`;
    }
    resultTime.textContent = formatTime(elapsedSeconds);
    resultMistakes.textContent = `${gameState.mistakes} / ${gameState.max_mistakes}`;
    resultHints.textContent = String(gameState.hints_used);
    resultModal.classList.remove("hidden");
  }

  async function enterNumber(num) {
    if (!gameState || gameState.paused || gameState.completed || gameState.game_over) {
      return;
    }
    if (!selectedCell) {
      setFeedback("Select a cell first.");
      return;
    }
    const { row, col } = selectedCell;
    if (gameState.puzzle[row][col] !== 0) {
      setFeedback("Pre-filled cells cannot be changed.", "error");
      return;
    }

    try {
      if (notesMode && num !== 0) {
        if (gameState.board[row][col] !== 0) {
          setFeedback("Clear the cell before adding notes.", "error");
          return;
        }
        const data = await api("/notes", "POST", {
          row,
          col,
          value: num,
          elapsed_seconds: elapsedSeconds,
        });
        applyState(data.state);
        setFeedback("");
      } else {
        const data = await api("/validate", "POST", {
          row,
          col,
          value: num,
          elapsed_seconds: elapsedSeconds,
        });
        applyState(data.state);
        if (num === 0) {
          setFeedback("");
        } else if (!data.correct) {
          setFeedback("Incorrect number! Mistake recorded.", "error");
        } else if (data.state.completed) {
          setFeedback("Puzzle solved!", "success");
        } else {
          setFeedback("");
        }
      }
    } catch (err) {
      setFeedback(err.message, "error");
    }
  }

  async function startNewGame({ difficulty = null, daily = false } = {}) {
    const activeDiff =
      difficulty ||
      document.querySelector(".diff-btn.active")?.dataset.difficulty ||
      "medium";
    const maxMistakes = Number(maxMistakesSelect.value) || 3;
    try {
      setFeedback("Generating puzzle...");
      const data = await api("/new-game", "POST", {
        difficulty: activeDiff,
        daily,
        max_mistakes: maxMistakes,
      });
      selectedCell = null;
      flashCell = null;
      applyState(data.state, { resetModal: true });
      setFeedback(daily ? "Daily Sudoku challenge loaded." : "");
    } catch (err) {
      setFeedback(err.message, "error");
    }
  }

  async function handleRestart() {
    try {
      const data = await api("/restart", "POST", {});
      flashCell = null;
      applyState(data.state, { resetModal: true });
      setFeedback("Puzzle restarted.");
    } catch (err) {
      setFeedback(err.message, "error");
    }
  }

  async function handlePauseToggle() {
    if (!gameState || gameState.completed || gameState.game_over) return;
    try {
      const data = await api("/pause", "POST", {
        elapsed_seconds: elapsedSeconds,
      });
      applyState(data.state);
    } catch (err) {
      setFeedback(err.message, "error");
    }
  }

  async function handleHint() {
    if (!gameState || gameState.paused || gameState.completed || gameState.game_over) {
      return;
    }
    try {
      const payload = { elapsed_seconds: elapsedSeconds };
      if (selectedCell) {
        payload.row = selectedCell.row;
        payload.col = selectedCell.col;
      }
      const data = await api("/hint", "POST", payload);
      flashCell = data.hint_cell;
      selectedCell = { row: data.hint_cell[0], col: data.hint_cell[1] };
      applyState(data.state);
      setFeedback(`Hint revealed (${data.hint_value}).`, "success");
      setTimeout(() => {
        flashCell = null;
      }, 950);
    } catch (err) {
      setFeedback(err.message, "error");
    }
  }

  async function handleUndo() {
    try {
      const data = await api("/undo", "POST", { elapsed_seconds: elapsedSeconds });
      applyState(data.state);
    } catch (err) {
      setFeedback(err.message, "error");
    }
  }

  async function handleRedo() {
    try {
      const data = await api("/redo", "POST", { elapsed_seconds: elapsedSeconds });
      applyState(data.state);
    } catch (err) {
      setFeedback(err.message, "error");
    }
  }

  async function openStatsModal() {
    try {
      const data = await api("/statistics");
      const s = data.statistics;
      document.getElementById("stat-played").textContent = String(s.games_played || 0);
      document.getElementById("stat-completed").textContent = String(s.games_completed || 0);
      document.getElementById("stat-best").textContent = formatTime(s.best_time);
      const bt = s.best_times || {};
      document.getElementById("stat-best-easy").textContent = formatTime(bt.easy);
      document.getElementById("stat-best-medium").textContent = formatTime(bt.medium);
      document.getElementById("stat-best-hard").textContent = formatTime(bt.hard);
      statsModal.classList.remove("hidden");
    } catch (err) {
      setFeedback(err.message, "error");
    }
  }

  function toggleNotesMode() {
    notesMode = !notesMode;
    notesBtn.classList.toggle("active", notesMode);
    notesBtn.setAttribute("aria-pressed", String(notesMode));
    notesStateEl.textContent = notesMode ? "ON" : "OFF";
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    themeIcon.textContent = theme === "dark" ? "☀" : "☾";
    localStorage.setItem("sudoku_theme", theme);
  }

  // Event bindings
  document.querySelectorAll(".diff-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      startNewGame({ difficulty: btn.dataset.difficulty, daily: false });
    });
  });

  document.querySelectorAll(".num-btn").forEach((btn) => {
    btn.addEventListener("click", () => enterNumber(Number(btn.dataset.num)));
  });

  eraseBtn.addEventListener("click", () => enterNumber(0));
  notesBtn.addEventListener("click", toggleNotesMode);
  hintBtn.addEventListener("click", handleHint);
  undoBtn.addEventListener("click", handleUndo);
  redoBtn.addEventListener("click", handleRedo);
  pauseBtn.addEventListener("click", handlePauseToggle);
  resumeBtn.addEventListener("click", handlePauseToggle);
  newGameBtn.addEventListener("click", () => startNewGame());
  restartBtn.addEventListener("click", handleRestart);
  dailyBtn.addEventListener("click", () => startNewGame({ daily: true }));

  modalRestartBtn.addEventListener("click", handleRestart);
  modalNewGameBtn.addEventListener("click", () => startNewGame());

  statsBtn.addEventListener("click", openStatsModal);
  closeStatsBtn.addEventListener("click", () => statsModal.classList.add("hidden"));
  statsModal.addEventListener("click", (e) => {
    if (e.target === statsModal) statsModal.classList.add("hidden");
  });

  themeToggle.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") || "light";
    applyTheme(current === "light" ? "dark" : "light");
  });

  // Keyboard navigation & input
  document.addEventListener("keydown", (e) => {
    if (!statsModal.classList.contains("hidden")) {
      if (e.key === "Escape") statsModal.classList.add("hidden");
      return;
    }

    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
      e.preventDefault();
      handleUndo();
      return;
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") {
      e.preventDefault();
      handleRedo();
      return;
    }

    if (e.key >= "1" && e.key <= "9") {
      enterNumber(Number(e.key));
      return;
    }
    if (e.key === "Backspace" || e.key === "Delete" || e.key === "0") {
      e.preventDefault();
      enterNumber(0);
      return;
    }
    if (e.key.toLowerCase() === "n") {
      toggleNotesMode();
      return;
    }
    if (e.key.toLowerCase() === "p") {
      handlePauseToggle();
      return;
    }

    if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key)) {
      e.preventDefault();
      if (!selectedCell) {
        selectedCell = { row: 0, col: 0 };
      } else {
        let { row, col } = selectedCell;
        if (e.key === "ArrowUp") row = (row + 8) % 9;
        if (e.key === "ArrowDown") row = (row + 1) % 9;
        if (e.key === "ArrowLeft") col = (col + 8) % 9;
        if (e.key === "ArrowRight") col = (col + 1) % 9;
        selectedCell = { row, col };
      }
      renderBoard();
    }
  });

  // Periodically save elapsed time on page unload
  window.addEventListener("beforeunload", () => {
    if (!gameState || gameState.paused || gameState.completed || gameState.game_over) {
      return;
    }
    const payload = JSON.stringify({ elapsed_seconds: elapsedSeconds });
    navigator.sendBeacon(
      "/save-game",
      new Blob([payload], { type: "application/json" })
    );
  });

  // Initialize
  (async function init() {
    applyTheme(localStorage.getItem("sudoku_theme") || "light");
    buildGridDOM();
    try {
      const data = await api("/game-state");
      applyState(data.state);
    } catch (err) {
      setFeedback("Failed to load game state.", "error");
    }
  })();
})();
