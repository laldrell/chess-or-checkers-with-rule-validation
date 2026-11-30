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

    def record_move(self, start, end):
        move = {
            "player": self.current_turn,
            "start": start,
            "end": end
        }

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



if __name__ == "__main__":
    game = Game(mode="pvp")

    print("Initial status:", game.status)

    game.update_game_status(True, True)
    print("Status:", game.status)
    print("Game over:", game.game_over)

    game.update_game_status(True, False)
    print("Status:", game.status)
    print("Game over:", game.game_over)
    print("Winner:", game.winner)
