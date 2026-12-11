"""Replay navigation, special moves, isolation, and saved history tests."""
import tempfile
import unittest
from pathlib import Path

from board import create_initial_state, create_state, from_algebraic, copy_state
from game import Game
from rules import apply_move, get_game_status
from replay import Replay, make_history_entry
from storage import save_game, load_game


def record_moves(pairs, state=None):
    state = create_initial_state() if state is None else copy_state(state)
    history = []
    for pair in pairs:
        move = (from_algebraic(pair[0]), from_algebraic(pair[1])) + tuple(pair[2:])
        history.append(make_history_entry(state, move))
        state = apply_move(state, move)
    return state, history


class ReplayTests(unittest.TestCase):
    def test_empty_history_and_boundaries(self):
        replay = Replay([])
        self.assertEqual(replay.next(), create_initial_state())
        self.assertEqual(replay.previous(), create_initial_state())
        self.assertIsNone(replay.last_move)
        self.assertEqual(replay.total_moves, 0)

    def test_navigation_and_capture(self):
        state, history = record_moves([("e2", "e4"), ("d7", "d5"), ("e4", "d5")])
        replay = Replay(history, expected_state=state)
        self.assertEqual(replay.next()["current_turn"], "black")
        self.assertEqual(replay.last(), state)
        self.assertEqual(replay.previous()["board"][3][3], "bP")
        self.assertEqual(replay.next()["board"][3][3], "wP")
        self.assertEqual(replay.first(), create_initial_state())

    def test_input_and_output_are_independent(self):
        state, history = record_moves([("e2", "e4")])
        replay = Replay(history)
        history[0]["end"] = "e3"
        result = replay.last()
        result["board"][4][4] = None
        replay.last_move["end"] = "a1"
        self.assertEqual(replay.state, state)
        self.assertEqual(replay.last_move["end"], "e4")

    def test_en_passant_and_rewind(self):
        state, history = record_moves([("e2", "e4"), ("a7", "a6"),
            ("e4", "e5"), ("d7", "d5"), ("e5", "d6")])
        self.assertEqual(history[-1]["special"], "en_passant")
        replay = Replay(history, expected_state=state)
        replay.last()
        before = replay.previous()
        self.assertEqual(before["en_passant_target"], from_algebraic("d6"))
        self.assertEqual(before["board"][3][3], "bP")
        self.assertIsNone(replay.next()["board"][3][3])

    def test_castling_and_rights(self):
        state, history = record_moves([("e2", "e4"), ("e7", "e5"),
            ("g1", "f3"), ("b8", "c6"), ("f1", "c4"), ("g8", "f6"), ("e1", "g1")])
        self.assertEqual(history[-1]["special"], "castling")
        replay = Replay(history, expected_state=state)
        self.assertEqual(replay.last()["board"][7][5], "wR")
        self.assertEqual(replay.previous()["board"][7][7], "wR")
        self.assertTrue(replay.state["castling_rights"]["white"]["kingside"])

    def test_all_promotions(self):
        board = [[None] * 8 for _ in range(8)]
        board[7][4], board[0][4], board[1][0] = "wK", "bK", "wP"
        initial = create_state(board)
        for piece in ("Q", "R", "B", "N"):
            with self.subTest(piece=piece):
                state, history = record_moves([("a7", "a8", piece)], initial)
                replay = Replay(history, initial, state)
                self.assertEqual(replay.last()["board"][0][0], "w" + piece)
                self.assertEqual(replay.previous(), initial)
                del history[0]["promotion"]
                with self.assertRaises(ValueError):
                    Replay(history, initial)

    def test_invalid_history_rejected(self):
        for history in (None, [None], [{}],
                        [{"player": "black", "start": "e2", "end": "e4"}],
                        [{"player": "white", "start": "e2", "end": "e5"}],
                        [{"player": "white", "start": "z9", "end": "e4"}],
                        [{"player": "white", "start": "e2", "end": "e4", "special": "castling"}]):
            with self.subTest(history=history), self.assertRaises(ValueError):
                Replay(history)

    def test_invalid_index_and_final_state(self):
        replay = Replay([])
        for index in (-1, 1, True, "0"):
            with self.assertRaises(ValueError):
                replay.seek(index)
        state, _ = record_moves([("e2", "e4")])
        with self.assertRaises(ValueError):
            Replay([], expected_state=state)
        self.assertEqual(replay.index, 0)

    def test_checkmate_and_extra_move(self):
        state, history = record_moves([("f2", "f3"), ("e7", "e5"),
                                      ("g2", "g4"), ("d8", "h4")])
        replay = Replay(history, expected_state=state)
        self.assertEqual(get_game_status(replay.last()), "checkmate")
        history.append({"player": "white", "start": "a2", "end": "a3"})
        with self.assertRaises(ValueError):
            Replay(history)

    def test_saved_history_replays_after_loading(self):
        state, history = record_moves([("e2", "e4"), ("a7", "a6"),
            ("e4", "e5"), ("d7", "d5"), ("e5", "d6")])
        game = Game("pvc", "hard")
        game.current_turn = state["current_turn"]
        game.move_history = history
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.json"
            save_game(path, state, game)
            loaded_state, loaded_game = load_game(path)
        replay = Replay(loaded_game.get_move_history(), expected_state=loaded_state)
        self.assertEqual(replay.last(), state)
        self.assertEqual(replay.last_move["special"], "en_passant")


if __name__ == "__main__":
    unittest.main()
