PIECE_VALUES = {
    "P": 1,
    "N": 3,
    "B": 3,
    "R": 5,
    "Q": 9,
    "K": 0
}

DIFFICULTY_LEVELS = {
    "easy": 1,
    "medium": 2,
    "hard": 3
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


def minimax(state, depth, maximizing_player,
            get_legal_moves, apply_move, get_score,
            alpha=float("-inf"), beta=float("inf")):
    """Search possible moves using alpha-beta pruning."""

    if not isinstance(depth, int) or depth < 0:
        raise ValueError("Invalid search depth")

    if depth == 0:
        return get_score(state)

    legal_moves = get_legal_moves(state)

    if not legal_moves:
        return get_score(state)

    if maximizing_player:
        best_score = float("-inf")

        for move in legal_moves:
            new_state = apply_move(state, move)

            score = minimax(
                new_state, depth - 1, False,
                get_legal_moves, apply_move, get_score,
                alpha, beta
            )

            best_score = max(best_score, score)
            alpha = max(alpha, best_score)

            if alpha >= beta:
                break

        return best_score

    else:
        best_score = float("inf")

        for move in legal_moves:
            new_state = apply_move(state, move)

            score = minimax(
                new_state, depth - 1, True,
                get_legal_moves, apply_move, get_score,
                alpha, beta
            )

            best_score = min(best_score, score)
            beta = min(beta, best_score)

            if alpha >= beta:
                break

        return best_score


def choose_move(state, depth, get_legal_moves,
                apply_move, get_score):
    """Choose the best move for the black player."""

    if not isinstance(depth, int) or depth < 1:
        raise ValueError("Invalid search depth")

    legal_moves = get_legal_moves(state)

    if not legal_moves:
        return None

    best_move = None
    best_score = float("inf")

    for move in legal_moves:
        new_state = apply_move(state, move)

        score = minimax(
            new_state, depth - 1, True,
            get_legal_moves, apply_move, get_score,
            float("-inf"), best_score
        )

        if best_move is None or score < best_score:
            best_score = score
            best_move = move

    return best_move


def get_search_depth(difficulty):
    """Return the search depth for the selected difficulty."""

    if difficulty not in DIFFICULTY_LEVELS:
        raise ValueError("Invalid difficulty level")

    return DIFFICULTY_LEVELS[difficulty]


if __name__ == "__main__":
    board = [[None for _ in range(8)] for _ in range(8)]

    board[7][3] = "wQ"
    board[0][0] = "bR"
    board[6][4] = "wP"

    print("Board evaluation:", evaluate_board(board))
