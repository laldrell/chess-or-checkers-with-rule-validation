"""Reconstruct legal move histories without changing the live game."""
from copy import deepcopy

from board import create_initial_state, copy_state, from_algebraic, to_algebraic
from rules import apply_move, get_legal_moves, get_game_status


def make_history_entry(state, move):
    """Describe a move before applying it, including special-move metadata."""
    start, end = move[:2]
    piece = state["board"][start[0]][start[1]]
    entry = {"player": state["current_turn"],
             "start": to_algebraic(start), "end": to_algebraic(end)}
    if len(move) == 3:
        entry["promotion"] = move[2]
    if piece and piece[1] == "K" and abs(end[1] - start[1]) == 2:
        entry["special"] = "castling"
    elif (piece and piece[1] == "P" and start[1] != end[1]
          and state["board"][end[0]][end[1]] is None):
        entry["special"] = "en_passant"
    return entry


class Replay:
    """Browse independent position snapshots; index zero is the initial board.

    Normal application games begin at the standard starting position. A custom
    position must be supplied explicitly. Ambiguous promotion histories are
    rejected rather than silently changing the promoted piece.
    """

    def __init__(self, history, initial_state=None, expected_state=None):
        if not isinstance(history, list):
            raise ValueError("Move history must be a list")
        state = (create_initial_state() if initial_state is None
                 else copy_state(initial_state))
        self._history = deepcopy(history)
        self._states = [copy_state(state)]
        self._index = 0
        for number, entry in enumerate(self._history, 1):
            try:
                if not isinstance(entry, dict):
                    raise ValueError("History entry must be an object")
                if entry.get("player") != state["current_turn"]:
                    raise ValueError("Wrong player")
                if get_game_status(state) in ("checkmate", "stalemate", "draw"):
                    raise ValueError("Move after game over")
                move = (from_algebraic(entry["start"]),
                        from_algebraic(entry["end"]))
                if "promotion" in entry:
                    if entry["promotion"] not in ("Q", "R", "B", "N"):
                        raise ValueError("Invalid promotion")
                    move += (entry["promotion"],)
                if move not in get_legal_moves(state):
                    raise ValueError("Illegal or incomplete move")
                metadata = make_history_entry(state, move)
                if "special" in entry and entry["special"] != metadata.get("special"):
                    raise ValueError("Incorrect special move metadata")
                state = apply_move(state, move)
            except (KeyError, TypeError, IndexError, ValueError) as exc:
                raise ValueError(f"Invalid replay move {number}: {exc}") from exc
            self._states.append(copy_state(state))
        if expected_state is not None and state != expected_state:
            raise ValueError("History does not reproduce the current position")

    @property
    def index(self):
        return self._index

    @property
    def total_moves(self):
        return len(self._history)

    @property
    def state(self):
        return copy_state(self._states[self._index])

    @property
    def last_move(self):
        return deepcopy(self._history[self._index - 1]) if self._index else None

    def seek(self, index):
        """Select a position without exposing mutable internal snapshots."""
        if type(index) is not int or not 0 <= index <= self.total_moves:
            raise ValueError("Replay index is outside the history")
        self._index = index
        return self.state

    def next(self):
        return self.seek(min(self.total_moves, self._index + 1))

    def previous(self):
        return self.seek(max(0, self._index - 1))

    def first(self):
        return self.seek(0)

    def last(self):
        return self.seek(self.total_moves)
