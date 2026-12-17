import unittest
from threading import Event
from unittest.mock import patch

from ai import evaluate_board, minimax, choose_move
from ai import get_search_depth
from board import create_state, copy_state, from_algebraic
from game import Game
from rules import apply_move, get_game_status
from rules import get_game_over_score, get_legal_moves


class TestAI(unittest.TestCase):

    def test_empty_board(self):
        board = [[None for _ in range(8)] for _ in range(8)]
        self.assertEqual(evaluate_board(board), 0)

    def test_white_advantage(self):
        board = [[None for _ in range(8)] for _ in range(8)]
        board[7][3] = "wQ"
        board[0][0] = "bR"

        self.assertEqual(evaluate_board(board), 4)

    def test_black_advantage(self):
        board = [[None for _ in range(8)] for _ in range(8)]
        board[0][3] = "bQ"
        board[7][0] = "wR"

        self.assertEqual(evaluate_board(board), -4)

    def test_minimax(self):
        tree = {
            "root": ["A", "B"],
            "A": ["A1", "A2"],
            "B": ["B1", "B2"]
        }

        scores = {
            "A1": 3,
            "A2": 5,
            "B1": -4,
            "B2": -2
        }

        def get_moves(state):
            return tree.get(state, [])

        def apply_move(state, move):
            return move

        def get_score(state):
            return scores[state]

        result = minimax(
            "root", 2, False,
            get_moves, apply_move, get_score
        )

        self.assertEqual(result, -2)

    def test_choose_best_move(self):
        def get_moves(state):
            return ["A", "B", "C"]

        def apply_move(state, move):
            return move

        def get_score(state):
            scores = {"A": 3, "B": -5, "C": 1}
            return scores[state]

        result = choose_move(
            "root", 1, get_moves,
            apply_move, get_score
        )

        self.assertEqual(result, "B")

    def test_no_legal_moves(self):
        result = choose_move(
            "root", 1,
            lambda state: [],
            lambda state, move: move,
            lambda state: 0
        )

        self.assertIsNone(result)

    def test_single_legal_move(self):
        result = choose_move(
            "root", 1,
            lambda state: ["A"],
            lambda state, move: move,
            lambda state: 5
        )

        self.assertEqual(result, "A")

    def test_alpha_beta_pruning(self):
        tree = {
            "root": ["A", "B"],
            "A": ["A1", "A2"],
            "B": ["B1", "B2"]
        }

        scores = {
            "A1": 3,
            "A2": 5,
            "B1": 2,
            "B2": 9
        }

        evaluated_states = []

        def get_score(state):
            evaluated_states.append(state)
            return scores[state]

        result = minimax(
            "root", 2, True,
            lambda state: tree.get(state, []),
            lambda state, move: move,
            get_score
        )

        self.assertEqual(result, 3)
        self.assertEqual(len(evaluated_states), 3)
        self.assertNotIn("B2", evaluated_states)

    def test_minimax_negative_depth(self):
        with self.assertRaises(ValueError):
            minimax(
                "root", -1, True,
                lambda state: [],
                lambda state, move: move,
                lambda state: 0
            )

    def test_minimax_invalid_depth_type(self):
        with self.assertRaises(ValueError):
            minimax(
                "root", 1.5, True,
                lambda state: [],
                lambda state, move: move,
                lambda state: 0
            )

    def test_choose_move_zero_depth(self):
        with self.assertRaises(ValueError):
            choose_move(
                "root", 0,
                lambda state: [],
                lambda state, move: move,
                lambda state: 0
            )

    def test_choose_move_negative_depth(self):
        with self.assertRaises(ValueError):
            choose_move(
                "root", -1,
                lambda state: [],
                lambda state, move: move,
                lambda state: 0
            )

    def test_choose_move_invalid_depth_type(self):
        with self.assertRaises(ValueError):
            choose_move(
                "root", "hard",
                lambda state: [],
                lambda state, move: move,
                lambda state: 0
            )

    # Final AI integration tests

    def test_difficulty_search_depths(self):
        expected = {
            "easy": 1,
            "medium": 2,
            "hard": 3
        }

        for difficulty, depth in expected.items():
            with self.subTest(difficulty=difficulty):
                self.assertEqual(
                    get_search_depth(difficulty), depth
                )

                game = Game("pvc", difficulty)
                game.switch_turn()

                with patch(
                    "game.choose_move",
                    return_value="test_move"
                ) as mocked_choose:

                    get_moves = lambda state: []
                    simulate = lambda state, move: state
                    score = lambda state: 0

                    game.get_ai_move(
                        "root", get_moves, simulate, score
                    )

                    mocked_choose.assert_called_once_with(
                        "root", depth,
                        get_moves, simulate, score
                    )

    def test_checkmate_preferred_over_material(self):
        scores = {
            "capture": -9,
            "checkmate": -1000,
            "draw": 0
        }

        result = choose_move(
            "root", 1,
            lambda state: [
                "capture", "checkmate", "draw"
            ],
            lambda state, move: move,
            lambda state: scores[state]
        )

        self.assertEqual(result, "checkmate")

    def test_draw_preferred_over_losing(self):
        scores = {
            "losing": 5,
            "draw": 0
        }

        result = choose_move(
            "root", 1,
            lambda state: ["losing", "draw"],
            lambda state, move: move,
            lambda state: scores[state]
        )

        self.assertEqual(result, "draw")

    def test_real_checkmate_selection(self):
        from board import create_initial_state
        from main import play_move, search_ai_move

        game = Game("pvc", "easy")
        state = create_initial_state()

        sequence = [
            ("f2", "f3"),
            ("e7", "e5"),
            ("g2", "g4")
        ]

        for start, end in sequence:
            state = play_move(
                state, game,
                (
                    from_algebraic(start),
                    from_algebraic(end)
                )
            )

        original = copy_state(state)

        move = search_ai_move(
            state, game, Event()
        )

        self.assertIn(move, get_legal_moves(state))
        self.assertEqual(state, original)

        result = apply_move(state, move)

        self.assertEqual(
            get_game_status(result), "checkmate"
        )

        self.assertLess(
            get_game_over_score(result), -100
        )

    def test_real_draw_score(self):
        board = [
            [None for _ in range(8)]
            for _ in range(8)
        ]

        board[7][4] = "wK"
        board[0][4] = "bK"

        rights = {
            "white": {
                "kingside": False,
                "queenside": False
            },
            "black": {
                "kingside": False,
                "queenside": False
            }
        }

        state = create_state(
            board, "black", rights, None, 0, 1
        )

        self.assertEqual(
            get_game_status(state), "draw"
        )

        self.assertEqual(
            get_game_over_score(state), 0
        )


if __name__ == "__main__":
    unittest.main()