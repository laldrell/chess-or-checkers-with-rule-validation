"""Save and restore a complete chess session using versioned JSON."""
import copy
import json
import os
from pathlib import Path
import tempfile

from board import create_state, is_valid_board
from game import Game
from rules import get_game_status

FORMAT_VERSION = 1


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _restore(data):
    """Validate a saved session before returning new, independent objects."""
    _require(isinstance(data, dict), "Save must be a JSON object")
    _require(type(data.get("version")) is int and
             data["version"] == FORMAT_VERSION, "Unsupported save version")
    state = data.get("state")
    info = data.get("game")
    _require(isinstance(state, dict) and isinstance(info, dict),
             "Missing state or game information")
    board = state.get("board")
    _require(is_valid_board(board), "Invalid board")
    for king in ("wK", "bK"):
        _require(sum(row.count(king) for row in board) == 1,
                 "Board must contain one king of each color")
    turn = state.get("current_turn")
    _require(turn in ("white", "black"), "Invalid turn")
    _require(info.get("current_turn") == turn, "Game and board turns disagree")
    rights = state.get("castling_rights")
    _require(isinstance(rights, dict), "Missing castling rights")
    for color in ("white", "black"):
        _require(isinstance(rights.get(color), dict), "Invalid castling rights")
        for side in ("kingside", "queenside"):
            _require(type(rights[color].get(side)) is bool,
                     "Castling rights must be booleans")
    target = state.get("en_passant_target")
    _require("en_passant_target" in state, "Missing en passant target")
    if target is not None:
        _require(isinstance(target, (list, tuple)) and len(target) == 2 and
                 all(type(n) is int and 0 <= n < 8 for n in target),
                 "Invalid en passant target")
        _require(target[0] == (2 if turn == "white" else 5) and
                 board[target[0]][target[1]] is None,
                 "En passant target does not match the active turn")
    for key, minimum in (("halfmove_clock", 0), ("fullmove_number", 1)):
        _require(type(state.get(key)) is int and state[key] >= minimum,
                 "Invalid move counter: " + key)
    _require(info.get("mode") in ("pvp", "pvc"), "Invalid game mode")
    _require(info.get("difficulty") in ("easy", "medium", "hard"),
             "Invalid difficulty")
    game = Game(info["mode"], info["difficulty"])
    history = info.get("move_history")
    _require(isinstance(history, list), "Invalid move history")
    for move in history:
        _require(isinstance(move, dict), "Invalid history entry")
        _require(move.get("player") in ("white", "black") and
                 game.is_valid_position(move.get("start")) and
                 game.is_valid_position(move.get("end")) and
                 move["start"] != move["end"], "Invalid recorded move")
        if "promotion" in move:
            _require(move["promotion"] in ("Q", "R", "B", "N"),
                     "Invalid promotion")
    restored = create_state(
        board, turn, rights, target,
        state["halfmove_clock"], state["fullmove_number"])
    status = get_game_status(restored)
    winner = ("black" if turn == "white" else "white") if status == "checkmate" else None
    finished = status in ("checkmate", "stalemate", "draw")
    _require(info.get("status") == status and
             type(info.get("game_over")) is bool and
             info["game_over"] == finished and info.get("winner") == winner,
             "Saved game result does not match the board")
    game.current_turn = turn
    game.status = status
    game.game_over = finished
    game.winner = winner
    game.move_history = copy.deepcopy(history)
    return restored, game


def save_game(filename, state, game):
    """Atomically save a session, preserving an existing file on failure."""
    data = {
        "version": FORMAT_VERSION,
        "state": copy.deepcopy(state),
        "game": {
            "mode": game.mode, "difficulty": game.difficulty,
            "current_turn": game.current_turn, "status": game.status,
            "game_over": game.game_over, "winner": game.winner,
            "move_history": copy.deepcopy(game.move_history),
        },
    }
    _restore(data)
    path = Path(filename)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=path.parent,
                prefix=path.name + ".", suffix=".tmp", delete=False) as stream:
            temporary = stream.name
            json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)


def load_game(filename):
    """Return (state, game); raise ValueError for malformed save contents."""
    with Path(filename).open("r", encoding="utf-8") as stream:
        try:
            data = json.load(stream)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError("The save file is not valid JSON") from exc
    try:
        return _restore(data)
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError("The save file contains invalid data") from exc
