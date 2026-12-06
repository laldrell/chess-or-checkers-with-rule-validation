import unittest
from board import (
    WHITE, BLACK,
    create_empty_board, create_initial_board, create_board_from_dict,
    from_algebraic, to_algebraic
)
from pieces import (
    get_piece_color, get_piece_type, get_opponent, make_piece, is_inside,
    get_sliding_moves, get_step_moves, get_pawn_moves,
    get_piece_moves, get_all_piece_moves,
    ROOK_DIRECTIONS, BISHOP_DIRECTIONS, QUEEN_DIRECTIONS,
    KNIGHT_OFFSETS, KING_OFFSETS
)


def targets(moves):
    """Return the set of target squares of a move list, e.g. {"e3", "e4"}."""
    return {to_algebraic(end) for start, end in moves}


def moves_from(placements, square):
    """Build a board from placements and return the moves of one piece."""
    board = create_board_from_dict(placements)
    return get_piece_moves(board, from_algebraic(square))


class TestPieceHelpers(unittest.TestCase):

    def test_get_piece_color(self):
        self.assertEqual(get_piece_color("wK"), WHITE)
        self.assertEqual(get_piece_color("bP"), BLACK)
        self.assertIsNone(get_piece_color(None))

    def test_get_piece_type(self):
        self.assertEqual(get_piece_type("wN"), "N")
        self.assertEqual(get_piece_type("bQ"), "Q")
        self.assertIsNone(get_piece_type(None))

    def test_invalid_piece_code(self):
        for piece in ["wX", "xK", "w", "", "wKK", 5]:
            with self.assertRaises(ValueError):
                get_piece_color(piece)
            with self.assertRaises(ValueError):
                get_piece_type(piece)

    def test_get_opponent(self):
        self.assertEqual(get_opponent(WHITE), BLACK)
        self.assertEqual(get_opponent(BLACK), WHITE)

        with self.assertRaises(ValueError):
            get_opponent("red")

    def test_make_piece(self):
        self.assertEqual(make_piece(WHITE, "Q"), "wQ")
        self.assertEqual(make_piece(BLACK, "N"), "bN")

        with self.assertRaises(ValueError):
            make_piece("red", "Q")

        with self.assertRaises(ValueError):
            make_piece(WHITE, "X")

    def test_is_inside(self):
        self.assertTrue(is_inside(0, 0))
        self.assertTrue(is_inside(7, 7))
        self.assertFalse(is_inside(-1, 0))
        self.assertFalse(is_inside(0, 8))


class TestSlidingPieces(unittest.TestCase):

    def test_rook_on_empty_board(self):
        moves = moves_from({"d4": "wR"}, "d4")

        self.assertEqual(len(moves), 14)
        self.assertIn("d8", targets(moves))
        self.assertIn("a4", targets(moves))

    def test_rook_in_corner(self):
        moves = moves_from({"a1": "wR"}, "a1")

        self.assertEqual(len(moves), 14)

    def test_rook_blocked_by_own_piece(self):
        moves = moves_from({"a1": "wR", "a3": "wP"}, "a1")

        self.assertEqual(targets(moves) & {"a2", "a3", "a4"}, {"a2"})

    def test_rook_captures_enemy_and_stops(self):
        moves = moves_from({"a1": "wR", "a3": "bP"}, "a1")

        self.assertIn("a3", targets(moves))
        self.assertNotIn("a4", targets(moves))

    def test_bishop_on_empty_board(self):
        moves = moves_from({"d4": "bB"}, "d4")

        self.assertEqual(len(moves), 13)
        self.assertEqual(
            targets(moves) & {"a1", "h8", "a7", "g1"},
            {"a1", "h8", "a7", "g1"}
        )

    def test_bishop_stays_on_its_color(self):
        moves = moves_from({"c1": "wB"}, "c1")

        for square in targets(moves):
            row, col = from_algebraic(square)
            self.assertEqual((row + col) % 2, (7 + 2) % 2)

    def test_queen_on_empty_board(self):
        moves = moves_from({"d4": "wQ"}, "d4")

        self.assertEqual(len(moves), 27)

    def test_queen_is_rook_plus_bishop(self):
        board = create_board_from_dict({"e5": "wQ", "e7": "bP", "c3": "wN"})
        position = from_algebraic("e5")

        queen = targets(get_sliding_moves(board, position, QUEEN_DIRECTIONS))
        rook = targets(get_sliding_moves(board, position, ROOK_DIRECTIONS))
        bishop = targets(get_sliding_moves(board, position, BISHOP_DIRECTIONS))

        self.assertEqual(queen, rook | bishop)

    def test_sliding_pieces_cannot_move_at_start(self):
        board = create_initial_board()

        for square in ["a1", "c1", "d1", "f1", "h1", "a8", "d8", "h8"]:
            self.assertEqual(get_piece_moves(board, from_algebraic(square)), [])


class TestStepPieces(unittest.TestCase):

    def test_knight_in_center(self):
        moves = moves_from({"d4": "wN"}, "d4")

        self.assertEqual(
            targets(moves),
            {"b3", "b5", "c2", "c6", "e2", "e6", "f3", "f5"}
        )

    def test_knight_in_corner(self):
        moves = moves_from({"a1": "wN"}, "a1")

        self.assertEqual(targets(moves), {"b3", "c2"})

    def test_knight_jumps_over_pieces(self):
        board = create_initial_board()
        moves = get_piece_moves(board, from_algebraic("b1"))

        self.assertEqual(targets(moves), {"a3", "c3"})

    def test_knight_captures_enemy_but_not_own_piece(self):
        moves = moves_from({"d4": "wN", "e6": "bP", "c6": "wP"}, "d4")

        self.assertIn("e6", targets(moves))
        self.assertNotIn("c6", targets(moves))

    def test_king_in_center(self):
        moves = moves_from({"e4": "wK"}, "e4")

        self.assertEqual(
            targets(moves),
            {"d3", "d4", "d5", "e3", "e5", "f3", "f4", "f5"}
        )

    def test_king_in_corner(self):
        moves = moves_from({"h8": "bK"}, "h8")

        self.assertEqual(targets(moves), {"g8", "g7", "h7"})

    def test_king_cannot_move_at_start(self):
        board = create_initial_board()

        self.assertEqual(get_piece_moves(board, from_algebraic("e1")), [])
        self.assertEqual(get_piece_moves(board, from_algebraic("e8")), [])

    def test_step_moves_with_offsets(self):
        board = create_board_from_dict({"g1": "wN", "e1": "wK"})

        knight = get_step_moves(board, from_algebraic("g1"), KNIGHT_OFFSETS)
        king = get_step_moves(board, from_algebraic("e1"), KING_OFFSETS)

        self.assertEqual(targets(knight), {"e2", "f3", "h3"})
        self.assertEqual(targets(king), {"d1", "d2", "e2", "f1", "f2"})


class TestPawnMoves(unittest.TestCase):

    def test_white_pawn_from_start(self):
        moves = moves_from({"e2": "wP"}, "e2")

        self.assertEqual(targets(moves), {"e3", "e4"})

    def test_black_pawn_from_start(self):
        moves = moves_from({"e7": "bP"}, "e7")

        self.assertEqual(targets(moves), {"e6", "e5"})

    def test_pawn_moves_one_square_after_start(self):
        self.assertEqual(targets(moves_from({"e3": "wP"}, "e3")), {"e4"})
        self.assertEqual(targets(moves_from({"d6": "bP"}, "d6")), {"d5"})

    def test_pawn_blocked_in_front(self):
        moves = moves_from({"e2": "wP", "e3": "bN"}, "e2")

        self.assertEqual(moves, [])

    def test_double_step_blocked_on_second_square(self):
        moves = moves_from({"e2": "wP", "e4": "bN"}, "e2")

        self.assertEqual(targets(moves), {"e3"})

    def test_pawn_captures_diagonally(self):
        moves = moves_from({"e4": "wP", "d5": "bP", "f5": "bN"}, "e4")

        self.assertEqual(targets(moves), {"e5", "d5", "f5"})

    def test_black_pawn_captures_diagonally(self):
        moves = moves_from({"e5": "bP", "d4": "wP", "f4": "wB"}, "e5")

        self.assertEqual(targets(moves), {"e4", "d4", "f4"})

    def test_pawn_does_not_capture_own_piece(self):
        moves = moves_from({"e4": "wP", "d5": "wN"}, "e4")

        self.assertEqual(targets(moves), {"e5"})

    def test_pawn_does_not_capture_forward(self):
        moves = moves_from({"e4": "wP", "e5": "bP"}, "e4")

        self.assertEqual(moves, [])

    def test_pawn_on_edge_file(self):
        moves = moves_from({"a4": "wP", "b5": "bP"}, "a4")

        self.assertEqual(targets(moves), {"a5", "b5"})

    def test_pawn_on_last_row_has_no_moves(self):
        self.assertEqual(moves_from({"e8": "wP"}, "e8"), [])
        self.assertEqual(moves_from({"e1": "bP"}, "e1"), [])

    def test_get_pawn_moves_directly(self):
        board = create_initial_board()
        moves = get_pawn_moves(board, from_algebraic("a7"))

        self.assertEqual(targets(moves), {"a6", "a5"})


class TestAllPieceMoves(unittest.TestCase):

    def test_twenty_moves_at_start(self):
        board = create_initial_board()

        self.assertEqual(len(get_all_piece_moves(board, WHITE)), 20)
        self.assertEqual(len(get_all_piece_moves(board, BLACK)), 20)

    def test_empty_square_has_no_moves(self):
        board = create_initial_board()

        self.assertEqual(get_piece_moves(board, from_algebraic("e4")), [])

    def test_empty_board_has_no_moves(self):
        board = create_empty_board()

        self.assertEqual(get_all_piece_moves(board, WHITE), [])

    def test_move_format(self):
        board = create_initial_board()
        moves = get_piece_moves(board, from_algebraic("e2"))

        self.assertIn(((6, 4), (5, 4)), moves)
        self.assertIn(((6, 4), (4, 4)), moves)

        for move in moves:
            self.assertIsInstance(move, tuple)
            self.assertEqual(len(move), 2)

    def test_only_own_pieces_move(self):
        board = create_initial_board()

        for start, end in get_all_piece_moves(board, BLACK):
            self.assertEqual(board[start[0]][start[1]][0], "b")

    def test_invalid_color(self):
        with self.assertRaises(ValueError):
            get_all_piece_moves(create_initial_board(), "red")

    def test_board_is_not_changed(self):
        board = create_initial_board()
        before = [row[:] for row in board]

        get_all_piece_moves(board, WHITE)
        get_all_piece_moves(board, BLACK)

        self.assertEqual(board, before)


if __name__ == "__main__":
    unittest.main()