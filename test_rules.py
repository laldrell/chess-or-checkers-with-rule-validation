import unittest
from board import (
    WHITE, BLACK,
    create_initial_state, create_state, create_board_from_dict,
    from_algebraic, to_algebraic, copy_state
)
from rules import (
    is_square_attacked, is_in_check, apply_move,
    get_legal_moves_from, get_legal_moves,
    normalize_move, is_valid_move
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


if __name__ == "__main__":
    unittest.main()