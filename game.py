
from ai import get_search_depth, choose_move


class Game:
    def __init__(self, mode="pvp", difficulty="medium"):
        if mode not in ("pvp", "pvc"):
            raise ValueError("Invalid game mode")

        self.mode = mode
        self.current_turn = "white"
        self.game_over = False
        self.winner = None
        self.move_history = []
        self.status = "ongoing"
        self.ai_depth = get_search_depth(difficulty)
        self.difficulty = difficulty

    def switch_turn(self):
        if self.game_over:
            return

        if self.current_turn == "white":
            self.current_turn = "black"
        else:
            self.current_turn = "white"

    def is_ai_turn(self):
        return (
            not self.game_over
            and self.mode == "pvc"
            and self.current_turn == "black"
        )

    def is_valid_position(self, position):
        """Check whether a chess position is valid."""
        return (
            isinstance(position, str)
            and len(position) == 2
            and position[0] in "abcdefgh"
            and position[1] in "12345678"
        )

    def record_move(self, start, end,
                    promotion=None, special=None):
        """Record a move with optional special-move metadata."""

        if self.game_over:
            raise ValueError("The game is already over")

        if not self.is_valid_position(start):
            raise ValueError("Invalid starting position")

        if not self.is_valid_position(end):
            raise ValueError("Invalid ending position")

        if start == end:
            raise ValueError("Start and end cannot be the same")

        if promotion is not None:
            if promotion not in ("Q", "R", "B", "N"):
                raise ValueError("Invalid promotion piece")

        if special is not None:
            if special not in ("castling", "en_passant"):
                raise ValueError("Invalid special move")

        if promotion is not None and special is not None:
            raise ValueError(
                "Promotion cannot be combined with this special move"
            )

        move = {
            "player": self.current_turn,
            "start": start,
            "end": end
        }

        if promotion is not None:
            move["promotion"] = promotion

        if special is not None:
            move["special"] = special

        self.move_history.append(move)

    def get_move_history(self):
        return [move.copy() for move in self.move_history]

    def update_game_status(self, in_check, has_legal_moves):
        if self.game_over:
            return

        if not has_legal_moves:
            self.game_over = True

            if in_check:
                self.status = "checkmate"

                if self.current_turn == "white":
                    self.winner = "black"
                else:
                    self.winner = "white"

            else:
                self.status = "stalemate"
                self.winner = None

        elif in_check:
            self.status = "check"

        else:
            self.status = "ongoing"

    def declare_draw(self):
        if self.game_over:
            return

        self.status = "draw"
        self.game_over = True
        self.winner = None

    def get_ai_move(self, state, get_legal_moves,
                    apply_move, get_score):
        """Choose an AI move using the selected difficulty."""

        if not self.is_ai_turn():
            return None

        return choose_move(
            state,
            self.ai_depth,
            get_legal_moves,
            apply_move,
            get_score
        )

    def reset_game(self):
        """Reset the game while keeping its settings."""
        self.current_turn = "white"
        self.game_over = False
        self.winner = None
        self.move_history = []
        self.status = "ongoing"


if __name__ == "__main__":
    game = Game(mode="pvc", difficulty="hard")

    game.record_move("e2", "e4")
    game.switch_turn()

    game.update_game_status(True, False)

    print("Before reset:")
    print("Status:", game.status)
    print("Game over:", game.game_over)
    print("Winner:", game.winner)

    game.reset_game()

    print("\nAfter reset:")
    print("Status:", game.status)
    print("Game over:", game.game_over)
    print("Winner:", game.winner)
    print("Current turn:", game.current_turn)
    print("Move history:", game.get_move_history())
    print("Mode:", game.mode)
    print("Difficulty:", game.difficulty)
