import json
import unittest
from board import (
    BOARD_SIZE, WHITE, BLACK,
    create_empty_board, create_initial_board, create_board_from_dict,
    is_on_board, to_algebraic, from_algebraic,
    get_piece, copy_board, find_king, is_valid_board, board_to_string,
    create_initial_state, create_state, copy_state
)


class TestBoardCreation(unittest.TestCase):

    def test_empty_board_size(self):
        board = create_empty_board()

        self.assertEqual(len(board), BOARD_SIZE)
        for row in board:
            self.assertEqual(len(row), BOARD_SIZE)

    def test_empty_board_has_no_pieces(self):
        board = create_empty_board()

        for row in board:
            for square in row:
                self.assertIsNone(square)

    def test_empty_board_rows_are_independent(self):
        board = create_empty_board()
        board[0][0] = "wK"

        self.assertIsNone(board[1][0])
        self.assertIsNone(board[7][0])

    def test_initial_board_back_ranks(self):
        board = create_initial_board()

        self.assertEqual(
            board[0],
            ["bR", "bN", "bB", "bQ", "bK", "bB", "bN", "bR"]
        )
        self.assertEqual(
            board[7],
            ["wR", "wN", "wB", "wQ", "wK", "wB", "wN", "wR"]
        )

    def test_initial_board_pawns(self):
        board = create_initial_board()

        self.assertEqual(board[1], ["bP"] * 8)
        self.assertEqual(board[6], ["wP"] * 8)

    def test_initial_board_middle_is_empty(self):
        board = create_initial_board()

        for row in range(2, 6):
            self.assertEqual(board[row], [None] * 8)

    def test_initial_board_piece_count(self):
        board = create_initial_board()
        pieces = [square for row in board for square in row
                  if square is not None]

        self.assertEqual(len(pieces), 32)
        self.assertEqual(sum(p[0] == "w" for p in pieces), 16)
        self.assertEqual(sum(p[0] == "b" for p in pieces), 16)

    def test_queens_on_d_file_and_kings_on_e_file(self):
        board = create_initial_board()

        self.assertEqual(get_piece(board, from_algebraic("d1")), "wQ")
        self.assertEqual(get_piece(board, from_algebraic("e1")), "wK")
        self.assertEqual(get_piece(board, from_algebraic("d8")), "bQ")
        self.assertEqual(get_piece(board, from_algebraic("e8")), "bK")

    def test_board_from_dict(self):
        board = create_board_from_dict({"e1": "wK", "e8": "bK", "a7": "wP"})

        self.assertEqual(board[7][4], "wK")
        self.assertEqual(board[0][4], "bK")
        self.assertEqual(board[1][0], "wP")
        self.assertIsNone(board[4][4])

    def test_board_from_dict_invalid_piece(self):
        with self.assertRaises(ValueError):
            create_board_from_dict({"e1": "xK"})

    def test_board_from_dict_invalid_square(self):
        with self.assertRaises(ValueError):
            create_board_from_dict({"z9": "wK"})


class TestCoordinates(unittest.TestCase):

    def test_to_algebraic_examples(self):
        self.assertEqual(to_algebraic((6, 4)), "e2")
        self.assertEqual(to_algebraic((4, 4)), "e4")
        self.assertEqual(to_algebraic((0, 0)), "a8")
        self.assertEqual(to_algebraic((0, 7)), "h8")
        self.assertEqual(to_algebraic((7, 0)), "a1")
        self.assertEqual(to_algebraic((7, 7)), "h1")

    def test_from_algebraic_examples(self):
        self.assertEqual(from_algebraic("e2"), (6, 4))
        self.assertEqual(from_algebraic("e4"), (4, 4))
        self.assertEqual(from_algebraic("a8"), (0, 0))
        self.assertEqual(from_algebraic("h1"), (7, 7))

    def test_round_trip_for_all_squares(self):
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                square = to_algebraic((row, col))
                self.assertEqual(from_algebraic(square), (row, col))

    def test_to_algebraic_accepts_list(self):
        self.assertEqual(to_algebraic([6, 4]), "e2")

    def test_to_algebraic_invalid_positions(self):
        for position in [(8, 0), (0, 8), (-1, 0), (0, -1),
                         (1,), (1, 2, 3), "e2", None]:
            with self.assertRaises(ValueError):
                to_algebraic(position)

    def test_from_algebraic_invalid_squares(self):
        for square in ["i1", "a9", "a0", "e", "", "e22", "E2", None, 42]:
            with self.assertRaises(ValueError):
                from_algebraic(square)

    def test_is_on_board(self):
        self.assertTrue(is_on_board((0, 0)))
        self.assertTrue(is_on_board((7, 7)))
        self.assertTrue(is_on_board([3, 4]))

        self.assertFalse(is_on_board((8, 0)))
        self.assertFalse(is_on_board((0, -1)))
        self.assertFalse(is_on_board((1.0, 2)))
        self.assertFalse(is_on_board((True, 0)))
        self.assertFalse(is_on_board("a1"))
        self.assertFalse(is_on_board(None))


class TestBoardHelpers(unittest.TestCase):

    def test_get_piece(self):
        board = create_initial_board()

        self.assertEqual(get_piece(board, (6, 4)), "wP")
        self.assertIsNone(get_piece(board, (4, 4)))

    def test_get_piece_outside_board(self):
        board = create_initial_board()

        with self.assertRaises(ValueError):
            get_piece(board, (8, 8))

    def test_copy_board_is_independent(self):
        board = create_initial_board()
        board_copy = copy_board(board)

        board_copy[6][4] = None
        board_copy[4][4] = "wP"

        self.assertEqual(board[6][4], "wP")
        self.assertIsNone(board[4][4])

    def test_copy_board_has_same_content(self):
        board = create_initial_board()

        self.assertEqual(copy_board(board), board)

    def test_find_king_initial_position(self):
        board = create_initial_board()

        self.assertEqual(find_king(board, WHITE), (7, 4))
        self.assertEqual(find_king(board, BLACK), (0, 4))

    def test_find_king_missing(self):
        board = create_board_from_dict({"e1": "wK"})

        self.assertIsNone(find_king(board, BLACK))

    def test_find_king_invalid_color(self):
        with self.assertRaises(ValueError):
            find_king(create_initial_board(), "red")

    def test_is_valid_board(self):
        self.assertTrue(is_valid_board(create_initial_board()))
        self.assertTrue(is_valid_board(create_empty_board()))

    def test_is_valid_board_wrong_size(self):
        self.assertFalse(is_valid_board([[None] * 8] * 7))
        self.assertFalse(is_valid_board([[None] * 7 for _ in range(8)]))
        self.assertFalse(is_valid_board("board"))

    def test_is_valid_board_invalid_piece(self):
        board = create_empty_board()
        board[3][3] = "wX"

        self.assertFalse(is_valid_board(board))

    def test_board_to_string(self):
        text = board_to_string(create_initial_board())
        lines = text.split("\n")

        self.assertEqual(len(lines), 10)
        self.assertTrue(lines[1].startswith("8  bR bN bB bQ bK"))
        self.assertTrue(lines[4].startswith("5  .. .."))
        self.assertTrue(lines[8].startswith("1  wR wN wB wQ wK"))


class TestGameState(unittest.TestCase):

    def test_initial_state_fields(self):
        state = create_initial_state()

        self.assertEqual(state["board"], create_initial_board())
        self.assertEqual(state["current_turn"], WHITE)
        self.assertIsNone(state["en_passant_target"])
        self.assertEqual(state["halfmove_clock"], 0)
        self.assertEqual(state["fullmove_number"], 1)

    def test_initial_castling_rights(self):
        state = create_initial_state()

        for color in (WHITE, BLACK):
            self.assertTrue(state["castling_rights"][color]["kingside"])
            self.assertTrue(state["castling_rights"][color]["queenside"])

    def test_create_state_defaults(self):
        board = create_board_from_dict({"e1": "wK", "e8": "bK"})
        state = create_state(board)

        self.assertEqual(state["current_turn"], WHITE)
        self.assertIsNone(state["en_passant_target"])

        for color in (WHITE, BLACK):
            self.assertFalse(state["castling_rights"][color]["kingside"])
            self.assertFalse(state["castling_rights"][color]["queenside"])

    def test_create_state_custom_values(self):
        board = create_board_from_dict({"e1": "wK", "e8": "bK"})
        state = create_state(board, current_turn=BLACK,
                             en_passant_target=[5, 3])

        self.assertEqual(state["current_turn"], BLACK)
        self.assertEqual(state["en_passant_target"], (5, 3))

    def test_create_state_does_not_share_board(self):
        board = create_board_from_dict({"e1": "wK", "e8": "bK"})
        state = create_state(board)

        board[4][4] = "wQ"

        self.assertIsNone(state["board"][4][4])

    def test_create_state_invalid_values(self):
        board = create_board_from_dict({"e1": "wK", "e8": "bK"})

        with self.assertRaises(ValueError):
            create_state(board, current_turn="red")

        with self.assertRaises(ValueError):
            create_state(board, en_passant_target=(9, 9))

        with self.assertRaises(ValueError):
            create_state([[None] * 8])

    def test_copy_state_is_independent(self):
        state = create_initial_state()
        state_copy = copy_state(state)

        state_copy["board"][6][4] = None
        state_copy["current_turn"] = BLACK
        state_copy["castling_rights"][WHITE]["kingside"] = False
        state_copy["en_passant_target"] = (5, 4)

        self.assertEqual(state["board"][6][4], "wP")
        self.assertEqual(state["current_turn"], WHITE)
        self.assertTrue(state["castling_rights"][WHITE]["kingside"])
        self.assertIsNone(state["en_passant_target"])

    def test_copy_state_has_same_content(self):
        state = create_initial_state()

        self.assertEqual(copy_state(state), state)

    def test_state_can_be_saved_as_json(self):
        state = create_initial_state()
        text = json.dumps(state)

        self.assertEqual(json.loads(text)["current_turn"], WHITE)


if __name__ == "__main__":
    unittest.main()