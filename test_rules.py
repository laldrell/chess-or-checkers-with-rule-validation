import unittest
from board import (
    WHITE, BLACK,
    create_initial_state, create_state, create_board_from_dict,
    from_algebraic, to_algebraic, copy_state
)
from rules import (
    is_square_attacked, is_in_check, apply_move,
    get_legal_moves_from, get_legal_moves,
    normalize_move, is_promotion_move, is_valid_move,
    CHECKMATE_SCORE, has_legal_moves, is_checkmate, is_stalemate,
    is_insufficient_material, is_fifty_move_draw,
    get_game_status, get_winner, get_game_over_score,
    get_position_key, is_threefold_repetition
)


def state_from(placements, current_turn=WHITE, **kwargs):
    """Build a game state from {"e1": "wK", ...} placements."""
    board = create_board_from_dict(placements)
    return create_state(board, current_turn=current_turn, **kwargs)


def move(text):
    """Convert "e2-e4" to ((6, 4), (4, 4))."""
    start, end = text.split("-")
    return (from_algebraic(start), from_algebraic(end))


def move_names(moves):
    """Convert a move list to a set like {"e2-e4", "g1-f3"}."""
    return {to_algebraic(m[0]) + "-" + to_algebraic(m[1]) for m in moves}


def attacked(state, square, by_color):
    """Shortcut for is_square_attacked with an algebraic square."""
    return is_square_attacked(state["board"], from_algebraic(square), by_color)


class TestSquareAttacks(unittest.TestCase):

    def test_initial_position(self):
        state = create_initial_state()

        self.assertTrue(attacked(state, "e3", WHITE))
        self.assertFalse(attacked(state, "e4", WHITE))
        self.assertTrue(attacked(state, "f6", BLACK))
        self.assertFalse(attacked(state, "e5", BLACK))

    def test_white_pawn_attacks_diagonally_upwards(self):
        state = state_from({"e4": "wP"})

        self.assertTrue(attacked(state, "d5", WHITE))
        self.assertTrue(attacked(state, "f5", WHITE))
        self.assertFalse(attacked(state, "e5", WHITE))
        self.assertFalse(attacked(state, "d3", WHITE))

    def test_black_pawn_attacks_diagonally_downwards(self):
        state = state_from({"d5": "bP"})

        self.assertTrue(attacked(state, "c4", BLACK))
        self.assertTrue(attacked(state, "e4", BLACK))
        self.assertFalse(attacked(state, "d4", BLACK))
        self.assertFalse(attacked(state, "c6", BLACK))

    def test_knight_attacks(self):
        state = state_from({"d4": "bN"})

        self.assertTrue(attacked(state, "e2", BLACK))
        self.assertTrue(attacked(state, "b5", BLACK))
        self.assertFalse(attacked(state, "d5", BLACK))

    def test_king_attacks(self):
        state = state_from({"e4": "wK"})

        self.assertTrue(attacked(state, "d5", WHITE))
        self.assertFalse(attacked(state, "e6", WHITE))

    def test_rook_attack_is_blocked(self):
        state = state_from({"a1": "wR", "a4": "bN"})

        self.assertTrue(attacked(state, "a3", WHITE))
        self.assertTrue(attacked(state, "a4", WHITE))
        self.assertFalse(attacked(state, "a8", WHITE))

    def test_bishop_and_queen_attacks(self):
        state = state_from({"c1": "wB", "h8": "wQ", "e5": "bP"})

        self.assertTrue(attacked(state, "h6", WHITE))
        self.assertTrue(attacked(state, "a8", WHITE))
        self.assertTrue(attacked(state, "e5", WHITE))
        self.assertFalse(attacked(state, "d4", WHITE))

    def test_pieces_only_attack_for_their_own_color(self):
        state = state_from({"e4": "wP", "d4": "wN"})

        self.assertFalse(attacked(state, "d5", BLACK))
        self.assertFalse(attacked(state, "e6", BLACK))


class TestCheck(unittest.TestCase):

    def test_no_check_at_start(self):
        state = create_initial_state()

        self.assertFalse(is_in_check(state, WHITE))
        self.assertFalse(is_in_check(state, BLACK))

    def test_rook_check_and_block(self):
        check = state_from({"e1": "wK", "e8": "bR", "h8": "bK"})
        blocked = state_from({"e1": "wK", "e4": "wN", "e8": "bR", "h8": "bK"})

        self.assertTrue(is_in_check(check, WHITE))
        self.assertFalse(is_in_check(blocked, WHITE))

    def test_knight_check(self):
        state = state_from({"e1": "wK", "f3": "bN", "a8": "bK"})

        self.assertTrue(is_in_check(state, WHITE))
        self.assertFalse(is_in_check(state, BLACK))

    def test_pawn_check(self):
        check = state_from({"e1": "wK", "d2": "bP", "a8": "bK"})
        no_check = state_from({"e1": "wK", "e2": "bP", "a8": "bK"})

        self.assertTrue(is_in_check(check, WHITE))
        self.assertFalse(is_in_check(no_check, WHITE))

    def test_black_king_in_check(self):
        state = state_from({"e8": "bK", "b5": "wB", "e1": "wK"})

        self.assertTrue(is_in_check(state, BLACK))

    def test_no_king_means_no_check(self):
        state = state_from({"a1": "wR"})

        self.assertFalse(is_in_check(state, BLACK))


class TestApplyMove(unittest.TestCase):

    def test_piece_moves(self):
        new_state = apply_move(create_initial_state(), move("e2-e4"))

        self.assertIsNone(new_state["board"][6][4])
        self.assertEqual(new_state["board"][4][4], "wP")

    def test_original_state_is_not_changed(self):
        state = create_initial_state()
        before = copy_state(state)

        apply_move(state, move("e2-e4"))
        apply_move(state, move("g1-f3"))

        self.assertEqual(state, before)

    def test_turn_switches(self):
        state = create_initial_state()

        state = apply_move(state, move("e2-e4"))
        self.assertEqual(state["current_turn"], BLACK)

        state = apply_move(state, move("e7-e5"))
        self.assertEqual(state["current_turn"], WHITE)

    def test_capture_removes_piece(self):
        state = create_initial_state()

        for text in ["e2-e4", "d7-d5", "e4-d5"]:
            state = apply_move(state, move(text))

        pieces = [p for row in state["board"] for p in row if p is not None]

        self.assertEqual(state["board"][3][3], "wP")
        self.assertEqual(len(pieces), 31)
        self.assertNotIn("bP", [state["board"][3][3], state["board"][1][3]])

    def test_halfmove_clock(self):
        state = create_initial_state()

        state = apply_move(state, move("g1-f3"))
        self.assertEqual(state["halfmove_clock"], 1)

        state = apply_move(state, move("b8-c6"))
        self.assertEqual(state["halfmove_clock"], 2)

        state = apply_move(state, move("e2-e4"))
        self.assertEqual(state["halfmove_clock"], 0)

    def test_halfmove_clock_resets_after_capture(self):
        state = state_from({"e1": "wK", "a1": "wR", "a8": "bR", "h8": "bK"},
                           halfmove_clock=10)
        new_state = apply_move(state, move("a1-a8"))

        self.assertEqual(new_state["halfmove_clock"], 0)

    def test_fullmove_number(self):
        state = create_initial_state()

        state = apply_move(state, move("e2-e4"))
        self.assertEqual(state["fullmove_number"], 1)

        state = apply_move(state, move("e7-e5"))
        self.assertEqual(state["fullmove_number"], 2)

    def test_en_passant_target_is_cleared(self):
        state = state_from({"e1": "wK", "g1": "wN", "e8": "bK"},
                           en_passant_target=(2, 3))
        new_state = apply_move(state, move("g1-f3"))

        self.assertIsNone(new_state["en_passant_target"])

    def test_move_as_lists(self):
        new_state = apply_move(create_initial_state(), [[6, 4], [4, 4]])

        self.assertEqual(new_state["board"][4][4], "wP")

    def test_empty_start_square(self):
        with self.assertRaises(ValueError):
            apply_move(create_initial_state(), move("e4-e5"))


class TestLegalMoves(unittest.TestCase):

    def test_twenty_moves_for_each_side_at_start(self):
        state = create_initial_state()

        self.assertEqual(len(get_legal_moves(state)), 20)

        state = apply_move(state, move("e2-e4"))
        self.assertEqual(len(get_legal_moves(state)), 20)

    def test_pinned_piece_cannot_leave_the_line(self):
        state = state_from({"e1": "wK", "e2": "wB", "e8": "bR", "a8": "bK"})

        self.assertEqual(get_legal_moves_from(state, from_algebraic("e2")), [])

    def test_pinned_piece_can_move_along_the_line(self):
        state = state_from({"e1": "wK", "e2": "wR", "e8": "bR", "a8": "bK"})
        moves = get_legal_moves_from(state, from_algebraic("e2"))

        self.assertEqual(
            move_names(moves),
            {"e2-e3", "e2-e4", "e2-e5", "e2-e6", "e2-e7", "e2-e8"}
        )

    def test_king_must_escape_check(self):
        state = state_from({"e1": "wK", "a1": "wR", "e8": "bR", "h8": "bK"})

        self.assertEqual(
            move_names(get_legal_moves(state)),
            {"e1-d1", "e1-d2", "e1-f1", "e1-f2"}
        )

    def test_check_can_be_blocked_or_captured(self):
        state = state_from({"e1": "wK", "e8": "bR", "a8": "bK", "h5": "wQ"})

        self.assertEqual(
            move_names(get_legal_moves(state)),
            {"e1-d1", "e1-d2", "e1-f1", "e1-f2",
             "h5-e2", "h5-e5", "h5-e8"}
        )

    def test_king_cannot_move_into_check(self):
        state = state_from({"e1": "wK", "d8": "bR", "a8": "bK"})

        self.assertEqual(
            move_names(get_legal_moves(state)),
            {"e1-e2", "e1-f1", "e1-f2"}
        )

    def test_king_cannot_capture_protected_piece(self):
        state = state_from({"e1": "wK", "d2": "bN", "b4": "bB", "a8": "bK"})
        moves = move_names(get_legal_moves(state))

        self.assertNotIn("e1-d2", moves)
        self.assertEqual(moves, {"e1-d1", "e1-e2", "e1-f2"})

    def test_black_legal_moves(self):
        state = state_from({"e8": "bK", "b5": "wB", "e1": "wK", "d7": "bP"},
                           current_turn=BLACK)
        moves = move_names(get_legal_moves(state))

        self.assertNotIn("d7-d6", moves)
        self.assertNotIn("d7-d5", moves)
        self.assertIn("e8-e7", moves)

    def test_no_moves_for_wrong_color_or_empty_square(self):
        state = create_initial_state()

        self.assertEqual(get_legal_moves_from(state, from_algebraic("e7")), [])
        self.assertEqual(get_legal_moves_from(state, from_algebraic("e4")), [])

    def test_invalid_position(self):
        state = create_initial_state()

        self.assertEqual(get_legal_moves_from(state, (9, 9)), [])
        self.assertEqual(get_legal_moves_from(state, "e2"), [])

    def test_position_as_list(self):
        state = create_initial_state()
        moves = get_legal_moves_from(state, [6, 4])

        self.assertIn(((6, 4), (4, 4)), moves)

    def test_legal_moves_do_not_change_state(self):
        state = state_from({"e1": "wK", "e8": "bR", "a8": "bK", "h5": "wQ"})
        before = copy_state(state)

        get_legal_moves(state)

        self.assertEqual(state, before)

    def test_move_counts_three_moves_deep(self):
        # "Perft": the number of possible move sequences from the start.
        # These numbers are well known: 20, 400 and 8902.
        def count(state, depth):
            if depth == 0:
                return 1
            return sum(count(apply_move(state, m), depth - 1)
                       for m in get_legal_moves(state))

        state = create_initial_state()

        self.assertEqual(count(state, 1), 20)
        self.assertEqual(count(state, 2), 400)
        self.assertEqual(count(state, 3), 8902)


class TestMoveValidation(unittest.TestCase):

    def test_normalize_move(self):
        self.assertEqual(normalize_move(((6, 4), (4, 4))), ((6, 4), (4, 4)))
        self.assertEqual(normalize_move([[6, 4], [4, 4]]), ((6, 4), (4, 4)))
        self.assertEqual(
            normalize_move([[1, 0], [0, 0], "Q"]),
            ((1, 0), (0, 0), "Q")
        )

    def test_normalize_bad_moves(self):
        for bad_move in ["e2e4", None, 42, ((6, 4),),
                         ((6, 4), (4, 4), "Q", "X"),
                         ((6, 4), (9, 9)), (("e", 2), (4, 4))]:
            self.assertIsNone(normalize_move(bad_move))

    def test_valid_and_invalid_moves_at_start(self):
        state = create_initial_state()

        self.assertTrue(is_valid_move(state, move("e2-e4")))
        self.assertTrue(is_valid_move(state, move("g1-f3")))
        self.assertFalse(is_valid_move(state, move("e2-e5")))
        self.assertFalse(is_valid_move(state, move("f1-c4")))
        self.assertFalse(is_valid_move(state, move("e1-e2")))

    def test_wrong_turn(self):
        state = create_initial_state()

        self.assertFalse(is_valid_move(state, move("e7-e5")))

        state = apply_move(state, move("e2-e4"))
        self.assertTrue(is_valid_move(state, move("e7-e5")))
        self.assertFalse(is_valid_move(state, move("d2-d4")))

    def test_bad_formats_are_invalid(self):
        state = create_initial_state()

        for bad_move in ["e2e4", None, ((6, 4),), ((6, 4), (9, 9))]:
            self.assertFalse(is_valid_move(state, bad_move))

    def test_move_as_lists_is_valid(self):
        self.assertTrue(is_valid_move(create_initial_state(), [[6, 4], [4, 4]]))

    def test_move_that_leaves_king_in_check_is_invalid(self):
        state = state_from({"e1": "wK", "e2": "wB", "e8": "bR", "a8": "bK"})

        self.assertFalse(is_valid_move(state, move("e2-d3")))
        self.assertTrue(is_valid_move(state, move("e1-d1")))

    def test_every_legal_move_is_valid(self):
        state = create_initial_state()

        for legal_move in get_legal_moves(state):
            self.assertTrue(is_valid_move(state, legal_move))


def all_castling_rights():
    """Return castling rights where both players may castle on both sides."""
    return {
        WHITE: {"kingside": True, "queenside": True},
        BLACK: {"kingside": True, "queenside": True}
    }


def castling_state(extra=None, current_turn=WHITE, castling_rights=None):
    """Kings and rooks on their starting squares, plus extra pieces."""
    placements = {"e1": "wK", "a1": "wR", "h1": "wR",
                  "e8": "bK", "a8": "bR", "h8": "bR"}

    if extra:
        placements.update(extra)

    if castling_rights is None:
        castling_rights = all_castling_rights()

    return state_from(placements, current_turn=current_turn,
                      castling_rights=castling_rights)


def king_moves(state, square):
    """Return the legal moves of the king on square as a set of names."""
    return move_names(get_legal_moves_from(state, from_algebraic(square)))


class TestCastling(unittest.TestCase):

    def test_white_can_castle_on_both_sides(self):
        moves = king_moves(castling_state(), "e1")

        self.assertIn("e1-g1", moves)
        self.assertIn("e1-c1", moves)

    def test_black_can_castle_on_both_sides(self):
        moves = king_moves(castling_state(current_turn=BLACK), "e8")

        self.assertIn("e8-g8", moves)
        self.assertIn("e8-c8", moves)

    def test_no_castling_without_rights(self):
        rights = all_castling_rights()
        rights[WHITE]["kingside"] = False
        moves = king_moves(castling_state(castling_rights=rights), "e1")

        self.assertNotIn("e1-g1", moves)
        self.assertIn("e1-c1", moves)

    def test_no_castling_when_path_is_blocked(self):
        moves = king_moves(castling_state({"g1": "wN", "b1": "wN"}), "e1")

        self.assertNotIn("e1-g1", moves)
        self.assertNotIn("e1-c1", moves)

    def test_no_castling_when_rook_is_missing(self):
        state = state_from({"e1": "wK", "e8": "bK"},
                           castling_rights=all_castling_rights())

        self.assertEqual(king_moves(state, "e1"),
                         {"e1-d1", "e1-d2", "e1-e2", "e1-f1", "e1-f2"})

    def test_no_castling_out_of_check(self):
        moves = king_moves(castling_state({"e4": "bR"}), "e1")

        self.assertNotIn("e1-g1", moves)
        self.assertNotIn("e1-c1", moves)

    def test_no_castling_through_attacked_square(self):
        moves = king_moves(castling_state({"f6": "bR"}), "e1")

        self.assertNotIn("e1-g1", moves)
        self.assertIn("e1-c1", moves)

    def test_no_castling_into_attacked_square(self):
        moves = king_moves(castling_state({"c5": "bB"}), "e1")

        self.assertNotIn("e1-g1", moves)
        self.assertIn("e1-c1", moves)

    def test_queenside_allowed_when_b_square_is_attacked(self):
        moves = king_moves(castling_state({"b6": "bR"}), "e1")

        self.assertIn("e1-c1", moves)

    def test_kingside_castling_moves_the_rook(self):
        new_state = apply_move(castling_state(), move("e1-g1"))
        board = new_state["board"]

        self.assertEqual(board[7][6], "wK")
        self.assertEqual(board[7][5], "wR")
        self.assertIsNone(board[7][7])
        self.assertIsNone(board[7][4])

    def test_queenside_castling_moves_the_rook(self):
        state = castling_state(current_turn=BLACK)
        board = apply_move(state, move("e8-c8"))["board"]

        self.assertEqual(board[0][2], "bK")
        self.assertEqual(board[0][3], "bR")
        self.assertIsNone(board[0][0])
        self.assertEqual(board[0][7], "bR")

    def test_castling_removes_both_rights(self):
        rights = apply_move(castling_state(), move("e1-g1"))["castling_rights"]

        self.assertEqual(rights[WHITE], {"kingside": False, "queenside": False})
        self.assertEqual(rights[BLACK], {"kingside": True, "queenside": True})

    def test_king_move_removes_both_rights(self):
        rights = apply_move(castling_state(), move("e1-f1"))["castling_rights"]

        self.assertEqual(rights[WHITE], {"kingside": False, "queenside": False})

    def test_rook_move_removes_one_right(self):
        rights = apply_move(castling_state(), move("h1-h2"))["castling_rights"]

        self.assertEqual(rights[WHITE], {"kingside": False, "queenside": True})

    def test_capturing_a_rook_removes_the_opponent_right(self):
        rights = apply_move(castling_state(), move("a1-a8"))["castling_rights"]

        self.assertFalse(rights[WHITE]["queenside"])
        self.assertFalse(rights[BLACK]["queenside"])
        self.assertTrue(rights[BLACK]["kingside"])

    def test_rights_do_not_come_back(self):
        state = castling_state()

        for text in ["h1-h2", "e8-e7", "h2-h1"]:
            state = apply_move(state, move(text))

        self.assertFalse(state["castling_rights"][WHITE]["kingside"])
        self.assertNotIn("e1-g1", king_moves(state, "e1"))

    def test_castling_does_not_change_original_state(self):
        state = castling_state()
        before = copy_state(state)

        apply_move(state, move("e1-c1"))

        self.assertEqual(state, before)

    def test_castling_with_is_valid_move(self):
        rights = all_castling_rights()
        rights[WHITE]["queenside"] = False
        state = castling_state(castling_rights=rights)

        self.assertTrue(is_valid_move(state, move("e1-g1")))
        self.assertFalse(is_valid_move(state, move("e1-c1")))

    def test_castling_in_a_real_game(self):
        state = create_initial_state()

        for text in ["e2-e4", "e7-e5", "g1-f3", "b8-c6", "f1-c4", "f8-c5"]:
            state = apply_move(state, move(text))

        self.assertTrue(is_valid_move(state, move("e1-g1")))

        state = apply_move(state, move("e1-g1"))

        self.assertEqual(state["board"][7][6], "wK")
        self.assertEqual(state["board"][7][5], "wR")
        self.assertEqual(state["current_turn"], BLACK)

        # Black cannot castle yet: the knight is still on g8.
        self.assertNotIn("e8-g8", king_moves(state, "e8"))


def play(moves, state=None):
    """Play a list of moves like ["e2-e4", "e7-e5"] and return the state."""
    if state is None:
        state = create_initial_state()

    for text in moves:
        state = apply_move(state, move(text))

    return state


class TestEnPassant(unittest.TestCase):

    def test_double_step_sets_the_target(self):
        state = play(["e2-e4"])
        self.assertEqual(state["en_passant_target"], from_algebraic("e3"))

        state = play(["e7-e5"], state)
        self.assertEqual(state["en_passant_target"], from_algebraic("e6"))

    def test_other_moves_clear_the_target(self):
        self.assertIsNone(play(["e2-e3"])["en_passant_target"])
        self.assertIsNone(play(["e2-e4", "g8-f6"])["en_passant_target"])

    def test_white_can_capture_en_passant(self):
        state = play(["e2-e4", "a7-a6", "e4-e5", "d7-d5"])
        moves = move_names(get_legal_moves_from(state, from_algebraic("e5")))

        self.assertEqual(moves, {"e5-e6", "e5-d6"})

    def test_black_can_capture_en_passant(self):
        state = play(["a2-a3", "e7-e5", "a3-a4", "e5-e4", "d2-d4"])
        moves = move_names(get_legal_moves_from(state, from_algebraic("e4")))

        self.assertEqual(moves, {"e4-e3", "e4-d3"})

    def test_white_en_passant_removes_the_captured_pawn(self):
        state = play(["e2-e4", "a7-a6", "e4-e5", "d7-d5", "e5-d6"])
        board = state["board"]
        pieces = [p for row in board for p in row if p is not None]

        self.assertEqual(board[2][3], "wP")
        self.assertIsNone(board[3][3])
        self.assertIsNone(board[3][4])
        self.assertEqual(len(pieces), 31)

    def test_black_en_passant_removes_the_captured_pawn(self):
        state = play(["a2-a3", "e7-e5", "a3-a4", "e5-e4", "d2-d4", "e4-d3"])
        board = state["board"]

        self.assertEqual(board[5][3], "bP")
        self.assertIsNone(board[4][3])
        self.assertIsNone(board[4][4])

    def test_en_passant_only_on_the_next_move(self):
        state = play(["e2-e4", "a7-a6", "e4-e5", "d7-d5", "g1-f3", "a6-a5"])
        moves = move_names(get_legal_moves_from(state, from_algebraic("e5")))

        self.assertEqual(moves, {"e5-e6"})

    def test_no_en_passant_without_a_target(self):
        state = state_from({"e1": "wK", "e5": "wP", "d5": "bP", "e8": "bK"})
        moves = move_names(get_legal_moves_from(state, from_algebraic("e5")))

        self.assertEqual(moves, {"e5-e6"})

    def test_no_en_passant_for_a_pawn_that_is_not_next_to_it(self):
        state = state_from({"e1": "wK", "b5": "wP", "d5": "bP", "e8": "bK"},
                           en_passant_target=from_algebraic("d6"))
        moves = move_names(get_legal_moves_from(state, from_algebraic("b5")))

        self.assertEqual(moves, {"b5-b6"})

    def test_en_passant_that_exposes_the_king_is_illegal(self):
        state = state_from(
            {"a5": "wK", "b5": "wP", "c5": "bP", "h5": "bR", "h8": "bK"},
            en_passant_target=from_algebraic("c6")
        )
        moves = move_names(get_legal_moves_from(state, from_algebraic("b5")))

        self.assertEqual(moves, {"b5-b6"})

    def test_en_passant_can_remove_a_checking_pawn(self):
        state = state_from({"e4": "wK", "e5": "wP", "d5": "bP", "a8": "bK"},
                           en_passant_target=from_algebraic("d6"))

        self.assertTrue(is_in_check(state, WHITE))
        self.assertIn("e5-d6", move_names(get_legal_moves(state)))

        new_state = apply_move(state, move("e5-d6"))
        self.assertFalse(is_in_check(new_state, WHITE))

    def test_target_as_list_after_loading_from_json(self):
        state = play(["e2-e4", "a7-a6", "e4-e5", "d7-d5"])
        state["en_passant_target"] = [2, 3]

        self.assertTrue(is_valid_move(state, move("e5-d6")))
        self.assertIsNone(apply_move(state, move("e5-d6"))["board"][3][3])

    def test_en_passant_resets_the_halfmove_clock(self):
        state = play(["g1-f3", "g8-f6", "e2-e4", "b8-c6", "e4-e5", "d7-d5"])
        state["halfmove_clock"] = 7

        self.assertEqual(apply_move(state, move("e5-d6"))["halfmove_clock"], 0)

    def test_en_passant_does_not_change_the_original_state(self):
        state = play(["e2-e4", "a7-a6", "e4-e5", "d7-d5"])
        before = copy_state(state)

        apply_move(state, move("e5-d6"))

        self.assertEqual(state, before)


class TestPromotion(unittest.TestCase):

    def test_white_promotion_has_four_choices(self):
        state = state_from({"a7": "wP", "e1": "wK", "h7": "bK"})
        moves = get_legal_moves_from(state, from_algebraic("a7"))

        self.assertEqual(moves, [((1, 0), (0, 0), "Q"), ((1, 0), (0, 0), "R"),
                                 ((1, 0), (0, 0), "B"), ((1, 0), (0, 0), "N")])

    def test_black_promotion_has_four_choices(self):
        state = state_from({"d2": "bP", "a1": "wK", "h8": "bK"},
                           current_turn=BLACK)
        moves = get_legal_moves_from(state, from_algebraic("d2"))

        self.assertEqual(len(moves), 4)
        self.assertEqual({m[2] for m in moves}, {"Q", "R", "B", "N"})
        self.assertTrue(all(m[1] == from_algebraic("d1") for m in moves))

    def test_promotion_by_capture(self):
        state = state_from({"b7": "wP", "a8": "bR", "c8": "bR",
                            "e1": "wK", "h7": "bK"})
        moves = get_legal_moves_from(state, from_algebraic("b7"))

        self.assertEqual(len(moves), 12)
        self.assertEqual(move_names(moves), {"b7-a8", "b7-b8", "b7-c8"})

    def test_blocked_pawn_cannot_promote(self):
        state = state_from({"a7": "wP", "a8": "bR", "e1": "wK", "h7": "bK"})

        self.assertEqual(get_legal_moves_from(state, from_algebraic("a7")), [])

    def test_each_promotion_piece(self):
        state = state_from({"a7": "wP", "e1": "wK", "h7": "bK"})

        for piece_type in ["Q", "R", "B", "N"]:
            new_state = apply_move(state, ((1, 0), (0, 0), piece_type))
            self.assertEqual(new_state["board"][0][0], "w" + piece_type)
            self.assertIsNone(new_state["board"][1][0])

    def test_black_promotion_to_knight(self):
        state = state_from({"d2": "bP", "a1": "wK", "h8": "bK"},
                           current_turn=BLACK)
        new_state = apply_move(state, ((6, 3), (7, 3), "N"))

        self.assertEqual(new_state["board"][7][3], "bN")

    def test_promotion_without_piece_becomes_queen(self):
        state = state_from({"a7": "wP", "e1": "wK", "h7": "bK"})
        new_state = apply_move(state, move("a7-a8"))

        self.assertEqual(new_state["board"][0][0], "wQ")

    def test_invalid_promotion_piece(self):
        state = state_from({"a7": "wP", "e1": "wK", "h7": "bK"})

        for piece_type in ["K", "P", "X"]:
            with self.assertRaises(ValueError):
                apply_move(state, ((1, 0), (0, 0), piece_type))

    def test_promotion_with_is_valid_move(self):
        state = state_from({"a7": "wP", "e2": "wP", "e1": "wK", "h7": "bK"})

        self.assertTrue(is_valid_move(state, move("a7-a8")))
        self.assertTrue(is_valid_move(state, ((1, 0), (0, 0), "N")))
        self.assertTrue(is_valid_move(state, [[1, 0], [0, 0], "R"]))
        self.assertFalse(is_valid_move(state, ((1, 0), (0, 0), "K")))
        self.assertFalse(is_valid_move(state, ((6, 4), (4, 4), "Q")))

    def test_is_promotion_move(self):
        state = state_from({"a7": "wP", "e2": "wP", "h1": "wR",
                            "e1": "wK", "h7": "bK"})

        self.assertTrue(is_promotion_move(state, move("a7-a8")))
        self.assertFalse(is_promotion_move(state, move("e2-e4")))
        self.assertFalse(is_promotion_move(state, move("h1-h8")))
        self.assertFalse(is_promotion_move(state, move("c7-c8")))
        self.assertFalse(is_promotion_move(state, "a7a8"))

    def test_promoted_queen_gives_check(self):
        state = state_from({"a7": "wP", "e1": "wK", "h8": "bK"})

        queen_state = apply_move(state, ((1, 0), (0, 0), "Q"))
        knight_state = apply_move(state, ((1, 0), (0, 0), "N"))

        self.assertTrue(is_in_check(queen_state, BLACK))
        self.assertFalse(is_in_check(knight_state, BLACK))

    def test_promoted_piece_moves_like_its_new_type(self):
        state = state_from({"a7": "wP", "e1": "wK", "h7": "bK"})
        state = apply_move(state, ((1, 0), (0, 0), "R"))
        state = apply_move(state, move("h7-g7"))
        moves = move_names(get_legal_moves_from(state, from_algebraic("a8")))

        self.assertIn("a8-h8", moves)
        self.assertIn("a8-a1", moves)
        self.assertNotIn("a8-b7", moves)

    def test_promotion_resets_halfmove_clock(self):
        state = state_from({"a7": "wP", "e1": "wK", "h7": "bK"},
                           halfmove_clock=12)

        self.assertEqual(apply_move(state, move("a7-a8"))["halfmove_clock"], 0)

    def test_promotion_does_not_change_the_original_state(self):
        state = state_from({"a7": "wP", "e1": "wK", "h7": "bK"})
        before = copy_state(state)

        apply_move(state, ((1, 0), (0, 0), "N"))

        self.assertEqual(state, before)


def count_positions(state, depth):
    """Count every possible move sequence of the given length ("perft")."""
    if depth == 0:
        return 1

    return sum(count_positions(apply_move(state, m), depth - 1)
               for m in get_legal_moves(state))


class TestKnownPositions(unittest.TestCase):
    """Positions with well-known move counts, used by chess programmers
    to check that every rule (castling, en passant, promotion, check)
    works together."""

    def test_kiwipete(self):
        state = state_from(
            {"a8": "bR", "e8": "bK", "h8": "bR",
             "a7": "bP", "c7": "bP", "d7": "bP", "e7": "bQ", "f7": "bP",
             "g7": "bB",
             "a6": "bB", "b6": "bN", "e6": "bP", "f6": "bN", "g6": "bP",
             "d5": "wP", "e5": "wN",
             "b4": "bP", "e4": "wP",
             "c3": "wN", "f3": "wQ", "h3": "bP",
             "a2": "wP", "b2": "wP", "c2": "wP", "d2": "wB", "e2": "wB",
             "f2": "wP", "g2": "wP", "h2": "wP",
             "a1": "wR", "e1": "wK", "h1": "wR"},
            castling_rights=all_castling_rights()
        )

        self.assertEqual(count_positions(state, 1), 48)
        self.assertEqual(count_positions(state, 2), 2039)

    def test_position_with_promotions(self):
        rights = all_castling_rights()
        rights[WHITE] = {"kingside": False, "queenside": False}

        state = state_from(
            {"a8": "bR", "e8": "bK", "h8": "bR",
             "a7": "wP", "b7": "bP", "c7": "bP", "d7": "bP", "f7": "bP",
             "g7": "bP", "h7": "bP",
             "b6": "bB", "f6": "bN", "g6": "bB", "h6": "wN",
             "a5": "bN", "b5": "wP",
             "a4": "wB", "b4": "wB", "c4": "wP", "e4": "wP",
             "a3": "bQ", "f3": "wN",
             "a2": "wP", "b2": "bP", "d2": "wP", "g2": "wP", "h2": "wP",
             "a1": "wR", "d1": "wQ", "f1": "wR", "g1": "wK"},
            castling_rights=rights
        )

        self.assertEqual(count_positions(state, 1), 6)
        self.assertEqual(count_positions(state, 2), 264)

class TestGameEnd(unittest.TestCase):

    def test_fools_mate(self):
        state = play(["f2-f3", "e7-e5", "g2-g4", "d8-h4"])

        self.assertTrue(is_checkmate(state))
        self.assertFalse(has_legal_moves(state))
        self.assertEqual(get_game_status(state), "checkmate")
        self.assertEqual(get_winner(state), BLACK)
        self.assertEqual(get_game_over_score(state), -CHECKMATE_SCORE)

    def test_back_rank_mate_for_white(self):
        state = state_from({"h8": "bK", "g7": "bP", "h7": "bP",
                            "a8": "wR", "e1": "wK"}, current_turn=BLACK)

        self.assertEqual(get_game_status(state), "checkmate")
        self.assertEqual(get_winner(state), WHITE)
        self.assertEqual(get_game_over_score(state), CHECKMATE_SCORE)

    def test_stalemate(self):
        state = state_from({"a8": "bK", "c7": "wQ", "b6": "wK"},
                           current_turn=BLACK)

        self.assertTrue(is_stalemate(state))
        self.assertFalse(is_checkmate(state))
        self.assertEqual(get_game_status(state), "stalemate")
        self.assertIsNone(get_winner(state))
        self.assertEqual(get_game_over_score(state), 0)

    def test_ongoing_and_check(self):
        start = create_initial_state()
        check = state_from({"e1": "wK", "e8": "bR", "h8": "bK"})

        self.assertEqual(get_game_status(start), "ongoing")
        self.assertTrue(has_legal_moves(start))
        self.assertIsNone(get_game_over_score(start))
        self.assertEqual(get_game_status(check), "check")
        self.assertIsNone(get_game_over_score(check))

    def test_insufficient_material(self):
        def draw(placements):
            return is_insufficient_material(state_from(placements))

        self.assertTrue(draw({"e1": "wK", "e8": "bK"}))
        self.assertTrue(draw({"e1": "wK", "e8": "bK", "g1": "wN"}))
        self.assertTrue(draw({"e1": "wK", "e8": "bK", "c1": "wB", "f8": "bB"}))
        self.assertFalse(draw({"e1": "wK", "e8": "bK", "c1": "wB", "c8": "bB"}))
        self.assertFalse(draw({"e1": "wK", "e8": "bK", "a2": "wP"}))
        self.assertFalse(draw({"e1": "wK", "e8": "bK", "a1": "wR"}))
        self.assertEqual(get_game_status(state_from({"e1": "wK", "e8": "bK"})),
                         "draw")

    def test_fifty_move_rule(self):
        placements = {"e1": "wK", "a1": "wR", "e8": "bK"}

        self.assertFalse(is_fifty_move_draw(state_from(placements,
                                                       halfmove_clock=99)))
        self.assertTrue(is_fifty_move_draw(state_from(placements,
                                                      halfmove_clock=100)))
        self.assertEqual(get_game_status(state_from(placements,
                                                    halfmove_clock=100)),
                         "draw")

    def test_checkmate_counts_even_after_fifty_moves(self):
        state = state_from({"h8": "bK", "g7": "bP", "h7": "bP",
                            "a8": "wR", "e1": "wK"},
                           current_turn=BLACK, halfmove_clock=100)

        self.assertEqual(get_game_status(state), "checkmate")


def play_all(moves, state):
    """Play moves like ["g1-f3", "g8-f6"] and return every state,
    starting with the given state."""
    states = [state]

    for text in moves:
        states.append(apply_move(states[-1], move(text)))

    return states


KNIGHT_CYCLE = ["g1-f3", "g8-f6", "f3-g1", "f6-g8"]


class TestThreefoldRepetition(unittest.TestCase):

    def test_same_position_three_times(self):
        states = play_all(KNIGHT_CYCLE, create_initial_state())

        # The start position has appeared twice: not enough.
        self.assertFalse(is_threefold_repetition(states))

        states += play_all(KNIGHT_CYCLE, states[-1])[1:]
        self.assertTrue(is_threefold_repetition(states))

    def test_castling_rights_are_part_of_the_position(self):
        start = castling_state()
        rook_cycle = ["h1-g1", "h8-g8", "g1-h1", "g8-h8"]
        states = play_all(rook_cycle, start)
        states += play_all(rook_cycle, states[-1])[1:]

        # Same board three times, but the first time both sides could
        # still castle kingside, so it is a different position.
        self.assertNotEqual(get_position_key(start),
                            get_position_key(states[-1]))
        self.assertFalse(is_threefold_repetition(states))

        states += play_all(rook_cycle, states[-1])[1:]
        self.assertTrue(is_threefold_repetition(states))

    def test_en_passant_capture_is_part_of_the_position(self):
        start = state_from({"e1": "wK", "g1": "wN", "e5": "wP",
                            "e8": "bK", "g8": "bN", "d7": "bP"},
                           current_turn=BLACK)
        # After d7-d5 white can capture en passant (e5xd6).
        states = play_all(["d7-d5"] + KNIGHT_CYCLE * 2, start)

        self.assertFalse(is_threefold_repetition(states))

        states += play_all(KNIGHT_CYCLE, states[-1])[1:]
        self.assertTrue(is_threefold_repetition(states))

    def test_unusable_en_passant_target_is_ignored(self):
        # After 1. e4 the target is e3, but no black pawn can use it.
        after_e4 = play(["e2-e4"])
        same_board = copy_state(after_e4)
        same_board["en_passant_target"] = None

        self.assertIsNotNone(after_e4["en_passant_target"])
        self.assertEqual(get_position_key(after_e4),
                         get_position_key(same_board))


if __name__ == "__main__":
    unittest.main()