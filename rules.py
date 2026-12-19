"""
rules.py

Chess rules for the SE307 chess project.

Responsibilities:
- Detect whether a square is attacked and whether a king is in check.
- Apply a move to a game state and return a new, independent state.
- Generate legal moves (moves that do not leave the own king in check).
- Validate moves coming from the GUI or the AI.
- Detect the end of the game (checkmate, stalemate and draws) and
  threefold repetition.

Interface used by the Game and AI modules (see ARCHITECTURE.md):
- is_valid_move(state, move) -> bool
- get_legal_moves(state) -> list
- is_in_check(state, color) -> bool
- apply_move(state, move) -> new_state
"""

from board import (
    BOARD_SIZE, WHITE, BLACK, COLOR_PREFIX,
    copy_state, find_king, is_on_board
)
from pieces import (
    PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING,
    ROOK_DIRECTIONS, BISHOP_DIRECTIONS, KING_OFFSETS, KNIGHT_OFFSETS,
    PAWN_DIRECTION, PROMOTION_ROW, PROMOTION_PIECES,
    get_opponent, get_piece_color, get_piece_moves, is_inside, make_piece
)

# ----------------------------------------------------------------------
# Castling data
# ----------------------------------------------------------------------

# Row of the king and rooks at the start (rank 1 for white, rank 8 for black).
BACK_ROW = {
    WHITE: 7,
    BLACK: 0
}

# The king starts on file e.
KING_START_COL = 4

# For each side of the board:
#   king_to    column the king moves to
#   rook_from  column where the rook starts
#   rook_to    column the rook moves to
#   empty      columns that must be empty between the king and the rook
#   safe       columns the king stands on, passes or lands on;
#              none of them may be attacked
CASTLING_SIDES = {
    "kingside": {
        "king_to": 6,
        "rook_from": 7,
        "rook_to": 5,
        "empty": [5, 6],
        "safe": [4, 5, 6]
    },
    "queenside": {
        "king_to": 2,
        "rook_from": 0,
        "rook_to": 3,
        "empty": [1, 2, 3],
        "safe": [4, 3, 2]
    }
}

# Starting squares of the rooks, and the castling right each one belongs to.
ROOK_START_SQUARES = {
    (7, 0): (WHITE, "queenside"),
    (7, 7): (WHITE, "kingside"),
    (0, 0): (BLACK, "queenside"),
    (0, 7): (BLACK, "kingside")
}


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

def update_castling_rights(state, piece, start, end):
    """Remove castling rights that are lost because of a move.

    - A king move removes both rights of that color.
    - A rook leaving its starting square removes that side's right.
    - A piece landing on a rook's starting square captures the rook,
      so the opponent loses that side's right.

    This changes the given state, so it is only called on the new
    state inside apply_move.
    """
    rights = state["castling_rights"]

    if piece[1] == KING:
        color = get_piece_color(piece)
        rights[color]["kingside"] = False
        rights[color]["queenside"] = False

    for square in (start, end):
        if square in ROOK_START_SQUARES:
            color, side = ROOK_START_SQUARES[square]
            rights[color][side] = False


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
    en_passant_target = state["en_passant_target"]

    # En passant: a pawn moves diagonally to the empty en passant
    # target square and captures the pawn standing next to it.
    if (
        piece[1] == PAWN
        and start_col != end_col
        and captured is None
        and en_passant_target is not None
        and (end_row, end_col) == tuple(en_passant_target)
    ):
        captured = board[start_row][end_col]
        board[start_row][end_col] = None

    board[end_row][end_col] = piece
    board[start_row][start_col] = None

    # Pawn promotion: a pawn that reaches the last row becomes a new
    # piece. The third element of the move says which one; without it
    # the pawn becomes a queen.
    if piece[1] == PAWN and end_row == PROMOTION_ROW[get_piece_color(piece)]:
        promotion = move[2] if len(move) == 3 else QUEEN

        if promotion not in PROMOTION_PIECES:
            raise ValueError("Invalid promotion piece: " + str(promotion))

        board[end_row][end_col] = make_piece(get_piece_color(piece), promotion)

    # Castling: the king moves two squares and the rook jumps over it.
    if piece[1] == KING and abs(end_col - start_col) == 2:
        if end_col > start_col:
            side = CASTLING_SIDES["kingside"]
        else:
            side = CASTLING_SIDES["queenside"]

        board[start_row][side["rook_to"]] = board[start_row][side["rook_from"]]
        board[start_row][side["rook_from"]] = None

    update_castling_rights(new_state, piece,
                           (start_row, start_col), (end_row, end_col))

    # Fifty-move rule counter: reset after a pawn move or a capture.
    if piece[1] == PAWN or captured is not None:
        new_state["halfmove_clock"] = 0
    else:
        new_state["halfmove_clock"] = state["halfmove_clock"] + 1

    # After a two-square pawn move, the square the pawn passed over
    # becomes the en passant target. It is only valid for one move.
    if piece[1] == PAWN and abs(end_row - start_row) == 2:
        new_state["en_passant_target"] = ((start_row + end_row) // 2, start_col)
    else:
        new_state["en_passant_target"] = None

    # The full move number increases after each black move.
    if state["current_turn"] == BLACK:
        new_state["fullmove_number"] = state["fullmove_number"] + 1

    new_state["current_turn"] = get_opponent(state["current_turn"])

    return new_state


# ----------------------------------------------------------------------
# Legal moves
# ----------------------------------------------------------------------

def get_castling_moves(state, position):
    """Return the castling moves of the king on position.

    Castling is allowed only if:
    - the king and that rook have not moved (castling_rights),
    - the rook is on its starting square,
    - every square between the king and the rook is empty,
    - the king is not in check, and it does not pass through or land
      on a square that is attacked.

    A castling move is written as a king move of two squares,
    for example ((7, 4), (7, 6)) for white kingside castling.
    """
    color = state["current_turn"]
    row = BACK_ROW[color]

    if position != (row, KING_START_COL):
        return []

    board = state["board"]
    prefix = COLOR_PREFIX[color]

    if board[row][KING_START_COL] != prefix + KING:
        return []

    opponent = get_opponent(color)
    moves = []

    for side_name, side in CASTLING_SIDES.items():
        if not state["castling_rights"][color][side_name]:
            continue

        if board[row][side["rook_from"]] != prefix + ROOK:
            continue

        if any(board[row][col] is not None for col in side["empty"]):
            continue

        if any(is_square_attacked(board, (row, col), opponent)
               for col in side["safe"]):
            continue

        moves.append((position, (row, side["king_to"])))

    return moves


def get_en_passant_moves(state, position):
    """Return the en passant capture of the pawn on position, if any.

    Right after an enemy pawn moves two squares, a pawn standing next
    to it may capture it by moving diagonally to the square the enemy
    pawn passed over (the en passant target). This is only possible
    on the very next move.
    """
    target = state["en_passant_target"]

    if target is None:
        return []

    target_row, target_col = target
    row, col = position
    board = state["board"]
    pawn = board[row][col]
    color = get_piece_color(pawn)

    # The target must be one square diagonally forward.
    if target_row != row + PAWN_DIRECTION[color] or abs(target_col - col) != 1:
        return []

    # The pawn that moved two squares stands next to our pawn.
    enemy_pawn = COLOR_PREFIX[get_opponent(color)] + PAWN

    if board[row][target_col] != enemy_pawn:
        return []

    if board[target_row][target_col] is not None:
        return []

    return [(position, (target_row, target_col))]


def add_promotion_choices(pawn_moves, color):
    """Replace every pawn move to the last row with four promotion moves.

    Example for white: ((1, 0), (0, 0)) becomes
        ((1, 0), (0, 0), "Q"), ((1, 0), (0, 0), "R"),
        ((1, 0), (0, 0), "B"), ((1, 0), (0, 0), "N")
    Other moves are kept as they are.
    """
    result = []

    for start, end in pawn_moves:
        if end[0] == PROMOTION_ROW[color]:
            for piece_type in PROMOTION_PIECES:
                result.append((start, end, piece_type))
        else:
            result.append((start, end))

    return result


def get_candidate_moves(state, position):
    """Return the moves of the piece on position before the check test.

    These are the basic moves from pieces.py plus the special moves.
    """
    board = state["board"]
    row, col = position
    piece = board[row][col]
    moves = get_piece_moves(board, position)

    if piece is not None and piece[1] == KING:
        moves.extend(get_castling_moves(state, position))

    if piece is not None and piece[1] == PAWN:
        moves.extend(get_en_passant_moves(state, position))
        moves = add_promotion_choices(moves, get_piece_color(piece))

    return moves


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


def is_promotion_move(state, move):
    """Return True if the move takes a pawn to its last row.

    The GUI can use this to ask the player which piece they want
    before calling apply_move.
    """
    move = normalize_move(move)

    if move is None:
        return False

    start_row, start_col = move[0]
    end_row = move[1][0]
    piece = state["board"][start_row][start_col]

    if piece is None or piece[1] != PAWN:
        return False

    return end_row == PROMOTION_ROW[get_piece_color(piece)]


def is_valid_move(state, move):
    """Return True if move is legal for the player whose turn it is.

    A promotion move without a piece type is checked as a promotion
    to a queen, the same default that apply_move uses.
    """
    move = normalize_move(move)

    if move is None:
        return False

    if len(move) == 2 and is_promotion_move(state, move):
        move = move + (QUEEN,)

    return move in get_legal_moves_from(state, move[0])


# ----------------------------------------------------------------------
# End of the game
# ----------------------------------------------------------------------

# Score of a won game for the AI. It is much larger than any material
# score, because all pieces of one side together are worth 39 points.
CHECKMATE_SCORE = 1000


def has_legal_moves(state):
    """Return True if the player whose turn it is can make a move.

    This is faster than checking len(get_legal_moves(state)) > 0,
    because it stops as soon as one piece has a legal move.
    """
    board = state["board"]
    own_prefix = COLOR_PREFIX[state["current_turn"]]

    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            piece = board[row][col]

            if piece is not None and piece[0] == own_prefix:
                if get_legal_moves_from(state, (row, col)):
                    return True

    return False


def is_checkmate(state):
    """Return True if the player whose turn it is has been checkmated."""
    in_check = is_in_check(state, state["current_turn"])
    return in_check and not has_legal_moves(state)


def is_stalemate(state):
    """Return True if the player whose turn it is has no legal move
    but is not in check. A stalemate is a draw."""
    in_check = is_in_check(state, state["current_turn"])
    return not in_check and not has_legal_moves(state)


def is_insufficient_material(state):
    """Return True if neither player has enough pieces to checkmate.

    This is the case when only these pieces are left besides the kings:
    - nothing (king against king),
    - a single bishop or a single knight,
    - only bishops, all standing on squares of the same color.
    """
    minor_pieces = []

    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            piece = state["board"][row][col]

            if piece is None or piece[1] == KING:
                continue

            if piece[1] in (PAWN, ROOK, QUEEN):
                return False

            minor_pieces.append((piece[1], row, col))

    if len(minor_pieces) <= 1:
        return True

    if all(piece_type == BISHOP for piece_type, row, col in minor_pieces):
        square_colors = {(row + col) % 2 for piece_type, row, col in minor_pieces}
        return len(square_colors) == 1

    return False


def is_fifty_move_draw(state):
    """Return True if 50 moves by each player were made without
    a capture or a pawn move (100 half-moves)."""
    return state["halfmove_clock"] >= 100


# ----------------------------------------------------------------------
# Threefold repetition
# ----------------------------------------------------------------------

def has_legal_en_passant(state):
    """Return True if the player to move can really capture en passant.

    The en passant target is set after every two-square pawn move, even
    when no enemy pawn can use it, so it is checked here.
    """
    target = state["en_passant_target"]

    if target is None:
        return False

    target_row, target_col = target
    color = state["current_turn"]
    own_pawn = COLOR_PREFIX[color] + PAWN
    board = state["board"]

    # A pawn that can capture en passant stands next to the enemy pawn,
    # one row behind the target square.
    row = target_row - PAWN_DIRECTION[color]

    for col in (target_col - 1, target_col + 1):
        if not is_on_board((row, col)) or board[row][col] != own_pawn:
            continue

        for legal_move in get_legal_moves_from(state, (row, col)):
            if tuple(legal_move[1]) == (target_row, target_col):
                return True

    return False


def get_position_key(state):
    """Return a value that identifies the position, for repetition checks.

    Two positions are the same (FIDE Laws of Chess, Article 9.2) when
    the same pieces stand on the same squares, the same player is to
    move, the castling rights are the same and the same en passant
    capture is possible. The move counters do not matter.
    """
    board = tuple(tuple(row) for row in state["board"])
    rights = state["castling_rights"]
    castling = tuple(
        bool(rights.get(color, {}).get(side, False))
        for color in (WHITE, BLACK)
        for side in ("kingside", "queenside")
    )

    en_passant = None
    if has_legal_en_passant(state):
        en_passant = tuple(state["en_passant_target"])

    return (board, state["current_turn"], castling, en_passant)


def is_threefold_repetition(states):
    """Return True if the current position appeared at least three times.

    states is the list of game states from the start of the game up to
    and including the current state (the last item), for example the
    initial state and the state after every move.

    Under FIDE rules a player may claim a draw in this case. The rule is
    not part of get_game_status, because one state does not know the
    earlier positions; the caller keeps the list of states.
    """
    if not states:
        return False

    current_key = get_position_key(states[-1])
    count = sum(1 for state in states if get_position_key(state) == current_key)

    return count >= 3


def get_game_status(state):
    """Return the status of the game for the player whose turn it is.

    The values are the same as the statuses of the Game class:
    "checkmate", "stalemate", "draw", "check" or "ongoing".
    """
    in_check = is_in_check(state, state["current_turn"])

    if not has_legal_moves(state):
        if in_check:
            return "checkmate"
        return "stalemate"

    if is_insufficient_material(state) or is_fifty_move_draw(state):
        return "draw"

    if in_check:
        return "check"

    return "ongoing"


def get_winner(state):
    """Return the color of the winner after a checkmate, otherwise None."""
    if is_checkmate(state):
        return get_opponent(state["current_turn"])

    return None


def get_game_over_score(state):
    """Return the AI score of a finished game, or None if it is not over.

    Like ai.py, the score is positive when white is better:
    - black is checkmated (white wins):  +CHECKMATE_SCORE
    - white is checkmated (black wins):  -CHECKMATE_SCORE
    - stalemate or draw:                 0
    """
    status = get_game_status(state)

    if status == "checkmate":
        if state["current_turn"] == BLACK:
            return CHECKMATE_SCORE
        return -CHECKMATE_SCORE

    if status in ("stalemate", "draw"):
        return 0

    return None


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
          sorted(to_algebraic(m[0]) + "-" + to_algebraic(m[1])
                 for m in get_legal_moves(check_state)))

    # A white pawn on a7 can become a queen, rook, bishop or knight.
    promotion_state = create_state(create_board_from_dict(
        {"a7": "wP", "e1": "wK", "h7": "bK"}
    ))
    print("Promotion moves:",
          get_legal_moves_from(promotion_state, from_algebraic("a7")))

    # "Fool's mate", the fastest checkmate: 1. f3 e5 2. g4 Qh4#
    state = initial_state
    for start, end in [("f2", "f3"), ("e7", "e5"), ("g2", "g4"), ("d8", "h4")]:
        state = apply_move(state, (from_algebraic(start), from_algebraic(end)))

    print("Status after Fool's mate:", get_game_status(state))
    print("Winner:", get_winner(state))
    print("Score for the AI:", get_game_over_score(state))