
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



if __name__ == "__main__":
    unittest.main()
