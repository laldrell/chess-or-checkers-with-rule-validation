"""Integration tests for saved chess sessions."""
import json
from pathlib import Path
import tempfile
import unittest
from board import create_initial_state, from_algebraic
from game import Game
from main import play_move
from rules import get_legal_moves
from storage import save_game, load_game


class StorageTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "game.json"
        self.state = create_initial_state()
        self.game = Game("pvc", "hard")

    def moves(self, sequence):
        for start, end in sequence:
            self.state = play_move(self.state, self.game,
                                  (from_algebraic(start), from_algebraic(end)))

    def check_round_trip(self):
        save_game(self.path, self.state, self.game)
        state, game = load_game(self.path)
        self.assertEqual(state, self.state)
        self.assertEqual(vars(game), vars(self.game))
        self.assertEqual(get_legal_moves(state), get_legal_moves(self.state))
        return state, game

    def test_initial_settings(self):
        self.check_round_trip()

    def test_en_passant_and_independent_objects(self):
        self.moves([("e2","e4"), ("a7","a6"), ("e4","e5"), ("d7","d5")])
        state, game = self.check_round_trip()
        self.assertIsInstance(state["en_passant_target"], tuple)
        self.assertIn((from_algebraic("e5"), from_algebraic("d6")), get_legal_moves(state))
        state["board"][0][0] = None
        game.move_history.clear()
        self.assertEqual(self.state["board"][0][0], "bR")
        self.assertEqual(len(self.game.move_history), 4)

    def test_castling_rights_and_counters(self):
        self.moves([("h2","h4"), ("a7","a6"), ("h1","h3")])
        state, _ = self.check_round_trip()
        self.assertFalse(state["castling_rights"]["white"]["kingside"])

    def test_checkmate(self):
        self.moves([("f2","f3"), ("e7","e5"), ("g2","g4"), ("d8","h4")])
        _, game = self.check_round_trip()
        self.assertTrue(game.game_over)
        self.assertEqual(game.winner, "black")

    def test_missing_or_malformed_file(self):
        with self.assertRaises(FileNotFoundError):
            load_game(self.path)
        self.path.write_text("{broken")
        with self.assertRaises(ValueError):
            load_game(self.path)

    def test_invalid_fields(self):
        save_game(self.path, self.state, self.game)
        original = self.path.read_text()
        for field, value in [("current_turn", "red"), ("halfmove_clock", -1),
                             ("board", []), ("castling_rights", {}),
                             ("en_passant_target", [99, 0])]:
            with self.subTest(field=field):
                data = json.loads(original)
                data["state"][field] = value
                self.path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    load_game(self.path)

    def test_failed_save_preserves_old_file(self):
        save_game(self.path, self.state, self.game)
        original = self.path.read_bytes()
        self.game.current_turn = "black"
        with self.assertRaises(ValueError):
            save_game(self.path, self.state, self.game)
        self.assertEqual(self.path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
