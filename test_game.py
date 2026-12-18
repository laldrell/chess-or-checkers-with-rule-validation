
import unittest
from game import Game


class TestGame(unittest.TestCase):

    def test_initial_state(self):
        game = Game()

        self.assertEqual(game.current_turn, "white")
        self.assertFalse(game.game_over)
        self.assertIsNone(game.winner)
        self.assertEqual(game.move_history, [])

    def test_switch_turn(self):
        game = Game()

        game.switch_turn()
        self.assertEqual(game.current_turn, "black")

        game.switch_turn()
        self.assertEqual(game.current_turn, "white")

    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            Game(mode="invalid")

    def test_ai_turn(self):
        game = Game(mode="pvc")

        self.assertFalse(game.is_ai_turn())

        game.switch_turn()
        self.assertTrue(game.is_ai_turn())

    def test_pvp_mode(self):
        game = Game(mode="pvp")
        game.switch_turn()

        self.assertFalse(game.is_ai_turn())

    def test_move_history(self):
        game = Game()
        game.record_move("e2", "e4")

        self.assertEqual(len(game.move_history), 1)
        self.assertEqual(game.move_history[0]["start"], "e2")
        self.assertEqual(game.move_history[0]["end"], "e4")

    def test_initial_status(self):
        game = Game()

        self.assertEqual(game.status, "ongoing")
        self.assertFalse(game.game_over)
        self.assertIsNone(game.winner)

    def test_check_status(self):
        game = Game()
        game.update_game_status(True, True)

        self.assertEqual(game.status, "check")
        self.assertFalse(game.game_over)

    def test_checkmate_white_loses(self):
        game = Game()
        game.update_game_status(True, False)

        self.assertEqual(game.status, "checkmate")
        self.assertTrue(game.game_over)
        self.assertEqual(game.winner, "black")

    def test_checkmate_black_loses(self):
        game = Game()
        game.switch_turn()
        game.update_game_status(True, False)

        self.assertEqual(game.status, "checkmate")
        self.assertTrue(game.game_over)
        self.assertEqual(game.winner, "white")

    def test_stalemate(self):
        game = Game()
        game.update_game_status(False, False)

        self.assertEqual(game.status, "stalemate")
        self.assertTrue(game.game_over)
        self.assertIsNone(game.winner)

    def test_declare_draw(self):
        game = Game()
        game.declare_draw()

        self.assertEqual(game.status, "draw")
        self.assertTrue(game.game_over)
        self.assertIsNone(game.winner)

    def test_no_turn_switch_after_game_over(self):
        game = Game()
        game.declare_draw()
        game.switch_turn()

        self.assertEqual(game.current_turn, "white")

    def test_no_ai_turn_after_game_over(self):
        game = Game(mode="pvc")
        game.switch_turn()
        game.declare_draw()

        self.assertFalse(game.is_ai_turn())

    def test_status_cannot_change_after_game_over(self):
        game = Game()
        game.declare_draw()
        game.update_game_status(True, False)

        self.assertEqual(game.status, "draw")
        self.assertIsNone(game.winner)

    def test_default_difficulty(self):
        game = Game()

        self.assertEqual(game.difficulty, "medium")
        self.assertEqual(game.ai_depth, 2)

    def test_easy_difficulty(self):
        game = Game(mode="pvc", difficulty="easy")

        self.assertEqual(game.ai_depth, 1)

    def test_hard_difficulty(self):
        game = Game(mode="pvc", difficulty="hard")

        self.assertEqual(game.ai_depth, 3)

    def test_invalid_difficulty(self):
        with self.assertRaises(ValueError):
            Game(mode="pvc", difficulty="invalid")

    def test_ai_move_selection(self):
        game = Game(mode="pvc", difficulty="easy")
        game.switch_turn()

        result = game.get_ai_move(
            "root",
            lambda state: ["A", "B"],
            lambda state, move: move,
            lambda state: {"A": 5, "B": -3}[state]
        )

        self.assertEqual(result, "B")

    def test_no_ai_move_on_human_turn(self):
        game = Game(mode="pvc")

        result = game.get_ai_move(
            "root",
            lambda state: ["A"],
            lambda state, move: move,
            lambda state: 0
        )

        self.assertIsNone(result)

    def test_valid_positions(self):
        game = Game()

        for position in ["a1", "e4", "h8"]:
            with self.subTest(position=position):
                self.assertTrue(
                    game.is_valid_position(position)
                )

    def test_invalid_positions(self):
        game = Game()

        positions = [
            "a0", "h9", "z5", "e10",
            "", None, 42, "E4"
        ]

        for position in positions:
            with self.subTest(position=position):
                self.assertFalse(
                    game.is_valid_position(position)
                )

    def test_invalid_start_position(self):
        game = Game()

        with self.assertRaises(ValueError):
            game.record_move("z2", "e4")

        self.assertEqual(game.move_history, [])

    def test_invalid_end_position(self):
        game = Game()

        with self.assertRaises(ValueError):
            game.record_move("e2", "e9")

        self.assertEqual(game.move_history, [])

    def test_same_start_and_end(self):
        game = Game()

        with self.assertRaises(ValueError):
            game.record_move("e2", "e2")

        self.assertEqual(game.move_history, [])

    def test_no_move_after_game_over(self):
        game = Game()
        game.declare_draw()

        with self.assertRaises(ValueError):
            game.record_move("e2", "e4")

        self.assertEqual(game.move_history, [])

    def test_reset_game(self):
        game = Game(mode="pvc", difficulty="hard")

        game.record_move("e2", "e4")
        game.switch_turn()
        game.update_game_status(True, False)

        game.reset_game()

        self.assertEqual(game.current_turn, "white")
        self.assertFalse(game.game_over)
        self.assertIsNone(game.winner)
        self.assertEqual(game.move_history, [])
        self.assertEqual(game.status, "ongoing")

        game.record_move("d2", "d4")
        self.assertEqual(len(game.move_history), 1)

    def test_reset_preserves_settings(self):
        game = Game(mode="pvc", difficulty="hard")
        game.declare_draw()
        game.reset_game()

        self.assertEqual(game.mode, "pvc")
        self.assertEqual(game.difficulty, "hard")
        self.assertEqual(game.ai_depth, 3)

    # Special move history tests

    def test_record_promotion_choices(self):
        for piece in ("Q", "R", "B", "N"):
            with self.subTest(piece=piece):
                game = Game()
                game.record_move("a7", "a8", promotion=piece)

                self.assertEqual(game.move_history[0], {
                    "player": "white",
                    "start": "a7",
                    "end": "a8",
                    "promotion": piece
                })

    def test_record_black_promotion(self):
        game = Game()
        game.switch_turn()
        game.record_move("a2", "a1", promotion="N")

        self.assertEqual(game.move_history[0], {
            "player": "black",
            "start": "a2",
            "end": "a1",
            "promotion": "N"
        })

    def test_record_castling(self):
        game = Game()
        game.record_move("e1", "g1", special="castling")

        self.assertEqual(game.move_history[0], {
            "player": "white",
            "start": "e1",
            "end": "g1",
            "special": "castling"
        })

    def test_record_en_passant(self):
        game = Game()
        game.record_move("e5", "d6", special="en_passant")

        self.assertEqual(game.move_history[0], {
            "player": "white",
            "start": "e5",
            "end": "d6",
            "special": "en_passant"
        })

    def test_invalid_promotion(self):
        game = Game()

        for piece in ("K", "P", "X", "", 42):
            with self.subTest(piece=piece):
                with self.assertRaises(ValueError):
                    game.record_move("a7", "a8", promotion=piece)

        self.assertEqual(game.move_history, [])

    def test_invalid_special_move(self):
        game = Game()

        for special in ("invalid", "jump", "", 42):
            with self.subTest(special=special):
                with self.assertRaises(ValueError):
                    game.record_move("e1", "g1", special=special)

        self.assertEqual(game.move_history, [])

    def test_promotion_and_special_cannot_combine(self):
        game = Game()

        for special in ("castling", "en_passant"):
            with self.subTest(special=special):
                with self.assertRaises(ValueError):
                    game.record_move(
                        "a7", "a8",
                        promotion="Q",
                        special=special
                    )

        self.assertEqual(game.move_history, [])

    def test_normal_move_history_unchanged(self):
        game = Game()
        game.record_move("e2", "e4")

        self.assertEqual(game.move_history[0], {
            "player": "white",
            "start": "e2",
            "end": "e4"
        })

    def test_special_move_history_copy(self):
        game = Game()
        game.record_move("a7", "a8", promotion="Q")

        history = game.get_move_history()
        history[0]["promotion"] = "N"
        history.clear()

        self.assertEqual(len(game.move_history), 1)
        self.assertEqual(
            game.move_history[0]["promotion"], "Q"
        )

    def test_reset_clears_special_move_history(self):
        game = Game()
        game.record_move("a7", "a8", promotion="Q")
        game.switch_turn()
        game.record_move("e8", "g8", special="castling")

        game.reset_game()

        self.assertEqual(game.move_history, [])
        self.assertEqual(game.current_turn, "white")


if __name__ == "__main__":
    unittest.main()
