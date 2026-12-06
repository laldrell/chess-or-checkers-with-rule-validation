"""
pieces.py

Chess piece definitions for the SE307 chess project.

Responsibilities:
- Read the color and type of a piece code such as "wN".
- Describe how each piece moves (directions and offsets).
- Generate the basic moves of a piece on a board.

The moves generated here are "pseudo-legal": they follow the movement
pattern of each piece, but they do not check whether the player's own
king is left in check. Check detection and the special moves
(castling, en passant and pawn promotion) are handled in rules.py.

A move is a tuple of two positions:
    ((start_row, start_col), (end_row, end_col))
Example: ((6, 4), (4, 4)) is the move e2 -> e4.
"""

from board import BOARD_SIZE, WHITE, BLACK, COLOR_PREFIX, VALID_PIECES

# Piece types (second letter of a piece code).
PAWN = "P"
KNIGHT = "N"
BISHOP = "B"
ROOK = "R"
QUEEN = "Q"
KING = "K"

# First letter of a piece code -> player color.
PREFIX_COLOR = {
    "w": WHITE,
    "b": BLACK
}

# Pieces a pawn can be promoted to. Used by rules.py.
PROMOTION_PIECES = [QUEEN, ROOK, BISHOP, KNIGHT]

# Directions are (row_change, col_change) pairs.
# A row change of -1 moves up the board, towards rank 8.
ROOK_DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]
BISHOP_DIRECTIONS = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
QUEEN_DIRECTIONS = ROOK_DIRECTIONS + BISHOP_DIRECTIONS

# The king moves one square in any of the queen's directions.
KING_OFFSETS = QUEEN_DIRECTIONS

# The knight jumps in an "L" shape: two squares one way, one the other.
KNIGHT_OFFSETS = [
    (-2, -1), (-2, 1),
    (-1, -2), (-1, 2),
    (1, -2), (1, 2),
    (2, -1), (2, 1)
]

# White pawns move up the board (towards row 0),
# black pawns move down the board (towards row 7).
PAWN_DIRECTION = {
    WHITE: -1,
    BLACK: 1
}

# Row where each color's pawns start (rank 2 for white, rank 7 for black).
PAWN_START_ROW = {
    WHITE: 6,
    BLACK: 1
}

# Row where each color's pawns are promoted (rank 8 for white, rank 1 for black).
PROMOTION_ROW = {
    WHITE: 0,
    BLACK: 7
}


# ----------------------------------------------------------------------
# Piece helpers
# ----------------------------------------------------------------------

def get_piece_color(piece):
    """Return "white" or "black" for a piece code.

    Returns None for an empty square (None).
    Example: "wN" -> "white"
    """
    if piece is None:
        return None

    if piece not in VALID_PIECES:
        raise ValueError("Invalid piece code: " + str(piece))

    return PREFIX_COLOR[piece[0]]


def get_piece_type(piece):
    """Return the piece type letter of a piece code.

    Returns None for an empty square (None).
    Example: "wN" -> "N"
    """
    if piece is None:
        return None

    if piece not in VALID_PIECES:
        raise ValueError("Invalid piece code: " + str(piece))

    return piece[1]


def get_opponent(color):
    """Return the other player's color.

    Example: "white" -> "black"
    """
    if color == WHITE:
        return BLACK

    if color == BLACK:
        return WHITE

    raise ValueError("Invalid color: " + str(color))


def make_piece(color, piece_type):
    """Build a piece code from a color and a piece type.

    Example: ("white", "Q") -> "wQ"
    """
    if color not in COLOR_PREFIX:
        raise ValueError("Invalid color: " + str(color))

    piece = COLOR_PREFIX[color] + str(piece_type)

    if piece not in VALID_PIECES:
        raise ValueError("Invalid piece type: " + str(piece_type))

    return piece


def is_inside(row, col):
    """Return True if (row, col) is a square on the board.

    This is a fast check for move generation, where row and col
    are always integers. board.is_on_board also checks the types.
    """
    return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE


# ----------------------------------------------------------------------
# Basic move generation
# ----------------------------------------------------------------------

def get_sliding_moves(board, position, directions):
    """Return moves for a piece that slides any number of squares.

    Used for the rook, bishop and queen. In each direction the piece
    keeps moving until it reaches the edge of the board or another
    piece. It can capture the first enemy piece it meets, but it can
    never jump over a piece.
    """
    row, col = position
    own_prefix = board[row][col][0]
    moves = []

    for row_change, col_change in directions:
        target_row = row + row_change
        target_col = col + col_change

        while is_inside(target_row, target_col):
            target = board[target_row][target_col]

            if target is None:
                moves.append((position, (target_row, target_col)))
            else:
                if target[0] != own_prefix:
                    moves.append((position, (target_row, target_col)))
                break  # The path is blocked after the first piece.

            target_row += row_change
            target_col += col_change

    return moves


def get_step_moves(board, position, offsets):
    """Return moves for a piece that moves exactly one offset.

    Used for the knight and the king. The target square must be on
    the board and must be empty or hold an enemy piece. The knight
    can jump over pieces, because only the target square is checked.
    """
    row, col = position
    own_prefix = board[row][col][0]
    moves = []

    for row_change, col_change in offsets:
        target_row = row + row_change
        target_col = col + col_change

        if not is_inside(target_row, target_col):
            continue

        target = board[target_row][target_col]

        if target is None or target[0] != own_prefix:
            moves.append((position, (target_row, target_col)))

    return moves


def get_pawn_moves(board, position):
    """Return the basic moves of a pawn.

    - One square forward if that square is empty.
    - Two squares forward from the starting row if both squares
      are empty.
    - One square diagonally forward to capture an enemy piece.

    En passant and promotion are handled in rules.py.
    """
    row, col = position
    pawn = board[row][col]
    color = get_piece_color(pawn)
    direction = PAWN_DIRECTION[color]
    moves = []

    one_step_row = row + direction

    # Forward moves (a pawn can never capture straight ahead).
    if is_inside(one_step_row, col) and board[one_step_row][col] is None:
        moves.append((position, (one_step_row, col)))

        two_step_row = row + 2 * direction

        if (
            row == PAWN_START_ROW[color]
            and board[two_step_row][col] is None
        ):
            moves.append((position, (two_step_row, col)))

    # Diagonal captures.
    for col_change in (-1, 1):
        target_col = col + col_change

        if not is_inside(one_step_row, target_col):
            continue

        target = board[one_step_row][target_col]

        if target is not None and target[0] != pawn[0]:
            moves.append((position, (one_step_row, target_col)))

    return moves


def get_piece_moves(board, position):
    """Return the basic moves of the piece on position.

    Returns an empty list if the square is empty.
    """
    row, col = position
    piece = board[row][col]

    if piece is None:
        return []

    piece_type = get_piece_type(piece)

    if piece_type == PAWN:
        return get_pawn_moves(board, position)

    if piece_type == KNIGHT:
        return get_step_moves(board, position, KNIGHT_OFFSETS)

    if piece_type == BISHOP:
        return get_sliding_moves(board, position, BISHOP_DIRECTIONS)

    if piece_type == ROOK:
        return get_sliding_moves(board, position, ROOK_DIRECTIONS)

    if piece_type == QUEEN:
        return get_sliding_moves(board, position, QUEEN_DIRECTIONS)

    return get_step_moves(board, position, KING_OFFSETS)


def get_all_piece_moves(board, color):
    """Return the basic moves of every piece of the given color."""
    if color not in COLOR_PREFIX:
        raise ValueError("Invalid color: " + str(color))

    own_prefix = COLOR_PREFIX[color]
    moves = []

    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            piece = board[row][col]

            if piece is not None and piece[0] == own_prefix:
                moves.extend(get_piece_moves(board, (row, col)))

    return moves


if __name__ == "__main__":
    from board import create_initial_board, to_algebraic

    initial_board = create_initial_board()

    white_moves = get_all_piece_moves(initial_board, WHITE)
    black_moves = get_all_piece_moves(initial_board, BLACK)
    print("White basic moves at the start:", len(white_moves))
    print("Black basic moves at the start:", len(black_moves))

    knight_moves = get_piece_moves(initial_board, (7, 1))
    print("Knight on b1 can go to:",
          [to_algebraic(end) for start, end in knight_moves])

    pawn_moves = get_piece_moves(initial_board, (6, 4))
    print("Pawn on e2 can go to:",
          [to_algebraic(end) for start, end in pawn_moves])