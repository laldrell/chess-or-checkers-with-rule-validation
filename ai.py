PIECE_VALUES = {
    "P": 1,
    "N": 3,
    "B": 3,
    "R": 5,
    "Q": 9,
    "K": 0
}


def evaluate_board(board):
    """Evaluate material advantage on the board."""
    score = 0

    for row in board:
        for piece in row:
            if piece is not None:
                color = piece[0]
                piece_type = piece[1]
                value = PIECE_VALUES[piece_type]

                if color == "w":
                    score += value
                else:
                    score -= value

    return score


if __name__ == "__main__":
    board = [[None for _ in range(8)] for _ in range(8)]

    board[7][3] = "wQ"
    board[0][0] = "bR"
    board[6][4] = "wP"

    print("Board evaluation:", evaluate_board(board))
