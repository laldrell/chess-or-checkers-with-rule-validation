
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


if __name__ == "__main__":
    unittest.main()
