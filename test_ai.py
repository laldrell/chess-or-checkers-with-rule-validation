import unittest
from ai import evaluate_board, minimax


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


if __name__ == "__main__":
    unittest.main()
