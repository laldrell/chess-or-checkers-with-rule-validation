
class Game:
    def __init__(self, mode="pvp"):
        if mode not in ("pvp", "pvc"):
            raise ValueError("Invalid game mode")

        self.mode = mode
        self.current_turn = "white"
        self.game_over = False
        self.winner = None
        self.move_history = []

    def switch_turn(self):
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


if __name__ == "__main__":
    game = Game(mode="pvp")

    game.record_move("e2", "e4")
    game.switch_turn()

    game.record_move("e7", "e5")
    game.switch_turn()

    print("Move history:")

    for move in game.get_move_history():
        print(move)

    print("Current turn:", game.current_turn)
