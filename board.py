"""
board.py

Chessboard structure for the SE307 chess project.

Responsibilities:
- Create an empty 8x8 board and the standard starting position.
- Convert between (row, col) coordinates and algebraic notation ("e2").
- Provide small helper functions to read, copy and print the board.
- Create and copy the full game state used by rules.py and ai.py.

Shared standards (see ARCHITECTURE.md):
- The board is an 8x8 nested list.
- Empty squares are None.
- Pieces are two-character strings such as "wP" or "bK".
- Row 0 is rank 8 and row 7 is rank 1.
- Column 0 is file a and column 7 is file h.
- Player colors are "white" and "black".
"""

BOARD_SIZE = 8

# Index of a letter in FILES is the column number: "a" -> 0, "h" -> 7.
FILES = "abcdefgh"

# Index of a digit in RANKS is the row number: "8" -> 0, "1" -> 7.
RANKS = "87654321"

WHITE = "white"
BLACK = "black"

# First letter of a piece code for each player color.
COLOR_PREFIX = {
    WHITE: "w",
    BLACK: "b"
}

PIECE_TYPES = "PNBRQK"

# All 12 valid piece codes: wP, wN, ..., bQ, bK.
VALID_PIECES = {
    prefix + piece_type
    for prefix in COLOR_PREFIX.values()
    for piece_type in PIECE_TYPES
}

# Piece order on the first and last rank, from file a to file h.
BACK_RANK_ORDER = ["R", "N", "B", "Q", "K", "B", "N", "R"]


# ----------------------------------------------------------------------
# Board creation
# ----------------------------------------------------------------------

def create_empty_board():
    """Return an 8x8 board where every square is None.

    Each row is a separate list. Using [[None] * 8] * 8 would be wrong,
    because all eight rows would then be the same list object.
    """
    return [[None for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]


def create_initial_board():
    """Return a board with all 32 pieces on their starting squares."""
    board = create_empty_board()

    for col, piece_type in enumerate(BACK_RANK_ORDER):
        board[0][col] = "b" + piece_type    # rank 8
        board[1][col] = "bP"                # rank 7
        board[6][col] = "wP"                # rank 2
        board[7][col] = "w" + piece_type    # rank 1

    return board


def create_board_from_dict(placements):
    """Return a board built from algebraic squares and piece codes.

    This is mainly used to set up custom positions in tests.

    Example:
        create_board_from_dict({"e1": "wK", "e8": "bK", "d1": "wQ"})
    """
    board = create_empty_board()

    for square, piece in placements.items():
        if piece not in VALID_PIECES:
            raise ValueError("Invalid piece code: " + str(piece))

        row, col = from_algebraic(square)
        board[row][col] = piece

    return board


# ----------------------------------------------------------------------
# Coordinates
# ----------------------------------------------------------------------

def is_on_board(position):
    """Return True if position is a (row, col) pair inside the board.

    Lists are also accepted, because JSON files store tuples as lists.
    """
    if not isinstance(position, (tuple, list)) or len(position) != 2:
        return False

    row, col = position

    # type(...) is int also rejects True and False,
    # because bool is a subclass of int in Python.
    if type(row) is not int or type(col) is not int:
        return False

    return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE


def to_algebraic(position):
    """Convert a (row, col) position to algebraic notation.

    Example: (6, 4) -> "e2"
    """
    if not is_on_board(position):
        raise ValueError("Position is outside the board: " + str(position))

    row, col = position
    return FILES[col] + RANKS[row]


def from_algebraic(square):
    """Convert algebraic notation to a (row, col) position.

    Example: "e2" -> (6, 4)
    """
    if (
        not isinstance(square, str)
        or len(square) != 2
        or square[0] not in FILES
        or square[1] not in RANKS
    ):
        raise ValueError("Invalid square: " + str(square))

    col = FILES.index(square[0])
    row = RANKS.index(square[1])
    return (row, col)


# ----------------------------------------------------------------------
# Reading and copying the board
# ----------------------------------------------------------------------

def get_piece(board, position):
    """Return the piece at position, or None if the square is empty."""
    if not is_on_board(position):
        raise ValueError("Position is outside the board: " + str(position))

    row, col = position
    return board[row][col]


def copy_board(board):
    """Return an independent copy of the board.

    Piece codes are strings, and strings cannot be changed in place,
    so copying each row is enough. This is much faster than
    copy.deepcopy, which matters during AI search.
    """
    return [row[:] for row in board]


def find_king(board, color):
    """Return the (row, col) position of the king of the given color.

    Returns None if that king is not on the board.
    """
    if color not in COLOR_PREFIX:
        raise ValueError("Invalid color: " + str(color))

    king = COLOR_PREFIX[color] + "K"

    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            if board[row][col] == king:
                return (row, col)

    return None


def is_valid_board(board):
    """Return True if board is an 8x8 nested list of valid squares.

    Every square must be None or one of the 12 valid piece codes.
    This is useful after loading a board from a file.
    """
    if not isinstance(board, list) or len(board) != BOARD_SIZE:
        return False

    for row in board:
        if not isinstance(row, list) or len(row) != BOARD_SIZE:
            return False

        for piece in row:
            if piece is not None and piece not in VALID_PIECES:
                return False

    return True


def board_to_string(board):
    """Return a printable text version of the board.

    Empty squares are shown as "..". Rank 8 is printed at the top,
    exactly like the board is stored (row 0 first).
    """
    file_labels = "   " + "  ".join(FILES)
    lines = [file_labels]

    for row in range(BOARD_SIZE):
        rank = RANKS[row]
        squares = []

        for col in range(BOARD_SIZE):
            piece = board[row][col]
            squares.append(piece if piece is not None else "..")

        lines.append(rank + "  " + " ".join(squares) + "  " + rank)

    lines.append(file_labels)
    return "\n".join(lines)


# ----------------------------------------------------------------------
# Game state
# ----------------------------------------------------------------------
#
# The state is a dictionary with everything the rules need to decide
# whether a move is legal. Its fields follow the standard FEN fields:
#
#   board              8x8 nested list
#   current_turn       "white" or "black" (same name as Game.current_turn)
#   castling_rights    {"white": {"kingside": bool, "queenside": bool},
#                       "black": {"kingside": bool, "queenside": bool}}
#   en_passant_target  (row, col) square a pawn can capture onto, or None
#   halfmove_clock     moves since the last capture or pawn move
#                      (used for the fifty-move rule)
#   fullmove_number    starts at 1, increases after each black move
#
# Only basic types are used, so the state can be saved as JSON.

def create_no_castling_rights():
    """Return castling rights where nobody is allowed to castle."""
    return {
        WHITE: {"kingside": False, "queenside": False},
        BLACK: {"kingside": False, "queenside": False}
    }


def create_initial_state():
    """Return the game state for the standard starting position."""
    return {
        "board": create_initial_board(),
        "current_turn": WHITE,
        "castling_rights": {
            WHITE: {"kingside": True, "queenside": True},
            BLACK: {"kingside": True, "queenside": True}
        },
        "en_passant_target": None,
        "halfmove_clock": 0,
        "fullmove_number": 1
    }


def create_state(board, current_turn=WHITE, castling_rights=None,
                 en_passant_target=None, halfmove_clock=0,
                 fullmove_number=1):
    """Return a game state for a custom position.

    If castling_rights is not given, nobody is allowed to castle.
    This is the safe default for custom test positions.
    """
    if not is_valid_board(board):
        raise ValueError("Invalid board")

    if current_turn not in COLOR_PREFIX:
        raise ValueError("Invalid color: " + str(current_turn))

    if castling_rights is None:
        castling_rights = create_no_castling_rights()

    if en_passant_target is not None:
        if not is_on_board(en_passant_target):
            raise ValueError("Invalid en passant target")
        en_passant_target = tuple(en_passant_target)

    return {
        "board": copy_board(board),
        "current_turn": current_turn,
        "castling_rights": {
            color: dict(rights) for color, rights in castling_rights.items()
        },
        "en_passant_target": en_passant_target,
        "halfmove_clock": halfmove_clock,
        "fullmove_number": fullmove_number
    }


def copy_state(state):
    """Return an independent copy of a game state.

    Changing the copy never changes the original. The AI relies on
    this when it simulates moves.
    """
    new_state = dict(state)
    new_state["board"] = copy_board(state["board"])
    new_state["castling_rights"] = {
        color: dict(rights)
        for color, rights in state["castling_rights"].items()
    }
    return new_state


if __name__ == "__main__":
    initial_state = create_initial_state()

    print(board_to_string(initial_state["board"]))
    print()
    print("Current turn:", initial_state["current_turn"])
    print("e2 ->", from_algebraic("e2"))
    print("(4, 4) ->", to_algebraic((4, 4)))
    print("White king:", to_algebraic(find_king(initial_state["board"], WHITE)))
    print("Black king:", to_algebraic(find_king(initial_state["board"], BLACK)))