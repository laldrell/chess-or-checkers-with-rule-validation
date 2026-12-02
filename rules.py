"""
rules.py

Chess rules for the SE307 chess project.

Responsibilities:
- Detect whether a square is attacked and whether a king is in check.
- Apply a move to a game state and return a new, independent state.
- Generate legal moves (moves that do not leave the own king in check).
- Validate moves coming from the GUI or the AI.

Interface used by the Game and AI modules (see ARCHITECTURE.md):
- is_valid_move(state, move) -> bool
- get_legal_moves(state) -> list
- is_in_check(state, color) -> bool
- apply_move(state, move) -> new_state
"""

from board import (
    BOARD_SIZE, BLACK, COLOR_PREFIX,
    copy_state, find_king, is_on_board
)
from pieces import (
    PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING,
    ROOK_DIRECTIONS, BISHOP_DIRECTIONS, KING_OFFSETS, KNIGHT_OFFSETS,
    PAWN_DIRECTION,
    get_opponent, get_piece_moves, is_inside
)


# ----------------------------------------------------------------------
# Attacks and check
# ----------------------------------------------------------------------

def is_attacked_along_lines(board, row, col, directions, attackers):
    """Return True if one of the attackers can slide to (row, col).

    From the square we walk outwards in each direction. The first piece
    we meet is the only one that can reach the square along that line.
    If it is one of the attackers (for example a rook or a queen),
    the square is attacked.
    """
    for row_change, col_change in directions:
        current_row = row + row_change
        current_col = col + col_change

        while is_inside(current_row, current_col):
            piece = board[current_row][current_col]

            if piece is not None:
                if piece in attackers:
                    return True
                break  # Any other piece blocks this line.

            current_row += row_change
            current_col += col_change

    return False


def is_square_attacked(board, square, by_color):
    """Return True if any piece of by_color attacks the given square.

    Instead of generating every move of the opponent, we look outwards
    from the square: if a knight of by_color stands one knight jump
    away, or a rook stands on a free straight line, and so on, then
    the square is attacked.
    """
    row, col = square
    prefix = COLOR_PREFIX[by_color]

    # Pawns attack one square diagonally forward. A white pawn moves
    # up the board, so a white pawn that attacks this square stands
    # one row below it (and a black pawn one row above it).
    pawn_row = row - PAWN_DIRECTION[by_color]

    for col_change in (-1, 1):
        pawn_col = col + col_change

        if (
            is_inside(pawn_row, pawn_col)
            and board[pawn_row][pawn_col] == prefix + PAWN
        ):
            return True

    # Knights.
    for row_change, col_change in KNIGHT_OFFSETS:
        knight_row = row + row_change
        knight_col = col + col_change

        if (
            is_inside(knight_row, knight_col)
            and board[knight_row][knight_col] == prefix + KNIGHT
        ):
            return True

    # The enemy king (one square away in any direction).
    for row_change, col_change in KING_OFFSETS:
        king_row = row + row_change
        king_col = col + col_change

        if (
            is_inside(king_row, king_col)
            and board[king_row][king_col] == prefix + KING
        ):
            return True

    # Rooks and queens on straight lines.
    if is_attacked_along_lines(board, row, col, ROOK_DIRECTIONS,
                               (prefix + ROOK, prefix + QUEEN)):
        return True

    # Bishops and queens on diagonals.
    if is_attacked_along_lines(board, row, col, BISHOP_DIRECTIONS,
                               (prefix + BISHOP, prefix + QUEEN)):
        return True

    return False


def is_in_check(state, color):
    """Return True if the king of the given color is under attack.

    Returns False if that king is not on the board (this can only
    happen in custom test positions).
    """
    board = state["board"]
    king_position = find_king(board, color)

    if king_position is None:
        return False

    return is_square_attacked(board, king_position, get_opponent(color))


# ----------------------------------------------------------------------
# Applying moves
# ----------------------------------------------------------------------

def apply_move(state, move):
    """Return a new state after making the move.

    The original state is never changed, so the AI can safely use this
    function to simulate moves. The move is not checked for legality
    here: the AI only passes legal moves, and the GUI should call
    is_valid_move first.

    The new state has the other player's turn and updated counters.
    """
    start, end = move[0], move[1]
    start_row, start_col = start
    end_row, end_col = end

    new_state = copy_state(state)
    board = new_state["board"]

    piece = board[start_row][start_col]

    if piece is None:
        raise ValueError("There is no piece on the starting square")

    captured = board[end_row][end_col]

    board[end_row][end_col] = piece
    board[start_row][start_col] = None

    # Fifty-move rule counter: reset after a pawn move or a capture.
    if piece[1] == PAWN or captured is not None:
        new_state["halfmove_clock"] = 0
    else:
        new_state["halfmove_clock"] = state["halfmove_clock"] + 1

    # An en passant target is only valid for one move.
    new_state["en_passant_target"] = None

    # The full move number increases after each black move.
    if state["current_turn"] == BLACK:
        new_state["fullmove_number"] = state["fullmove_number"] + 1

    new_state["current_turn"] = get_opponent(state["current_turn"])

    return new_state


# ----------------------------------------------------------------------
# Legal moves
# ----------------------------------------------------------------------

def get_candidate_moves(state, position):
    """Return the moves of the piece on position before the check test.

    For now these are the basic moves from pieces.py. The special moves
    (castling, en passant and pawn promotion) will be added here.
    """
    return get_piece_moves(state["board"], position)


def get_legal_moves_from(state, position):
    """Return the legal moves of the piece on position.

    A move is legal if it does not leave the player's own king in
    check. Returns an empty list if the square is empty or the piece
    does not belong to the player whose turn it is.

    The GUI can use this to highlight where a selected piece can go.
    """
    if not is_on_board(position):
        return []

    row, col = position
    position = (row, col)
    color = state["current_turn"]
    piece = state["board"][row][col]

    if piece is None or piece[0] != COLOR_PREFIX[color]:
        return []

    legal_moves = []

    for move in get_candidate_moves(state, position):
        new_state = apply_move(state, move)

        if not is_in_check(new_state, color):
            legal_moves.append(move)

    return legal_moves


def get_legal_moves(state):
    """Return every legal move of the player whose turn it is."""
    board = state["board"]
    own_prefix = COLOR_PREFIX[state["current_turn"]]
    legal_moves = []

    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            piece = board[row][col]

            if piece is not None and piece[0] == own_prefix:
                legal_moves.extend(get_legal_moves_from(state, (row, col)))

    return legal_moves


# ----------------------------------------------------------------------
# Move validation
# ----------------------------------------------------------------------

def normalize_move(move):
    """Return the move as a tuple of tuples, or None if its format is wrong.

    Lists are accepted too, for example after loading from JSON:
        [[6, 4], [4, 4]] -> ((6, 4), (4, 4))
    A promotion move has a third element, the new piece type:
        ((1, 0), (0, 0), "Q")
    """
    if not isinstance(move, (tuple, list)) or len(move) not in (2, 3):
        return None

    start, end = move[0], move[1]

    if not is_on_board(start) or not is_on_board(end):
        return None

    normalized = (tuple(start), tuple(end))

    if len(move) == 3:
        normalized += (move[2],)

    return normalized


def is_valid_move(state, move):
    """Return True if move is legal for the player whose turn it is."""
    move = normalize_move(move)

    if move is None:
        return False

    return move in get_legal_moves_from(state, move[0])


if __name__ == "__main__":
    from board import (
        create_initial_state, create_state, create_board_from_dict,
        from_algebraic, to_algebraic
    )

    initial_state = create_initial_state()
    print("Legal moves at the start:", len(get_legal_moves(initial_state)))

    # The bishop on e2 protects its king from the rook on e8 (a "pin").
    pinned_state = create_state(create_board_from_dict(
        {"e1": "wK", "e2": "wB", "e8": "bR", "a8": "bK"}
    ))
    bishop_moves = get_legal_moves_from(pinned_state, from_algebraic("e2"))
    print("Legal moves of the pinned bishop:", len(bishop_moves))

    # The white king is in check from the rook on e8.
    check_state = create_state(create_board_from_dict(
        {"e1": "wK", "a1": "wR", "e8": "bR", "h8": "bK"}
    ))
    print("White in check:", is_in_check(check_state, "white"))
    print("Moves that escape the check:",
          sorted(to_algebraic(start) + "-" + to_algebraic(end)
                 for start, end in get_legal_moves(check_state)))