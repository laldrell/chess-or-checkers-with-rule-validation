import unittest
from ai import evaluate_board, minimax, choose_move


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


if __name__ == "__main__":
    unittest.main()
