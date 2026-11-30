
class Game:
    def __init__(self):
        self.current_turn = "white"
        self.game_over = False
        self.winner = None
        self.move_history = []

    def switch_turn(self):
        if self.current_turn == "white":
            self.current_turn = "black"
        else:
            self.current_turn = "white"


if __name__ == "__main__":
    game = Game()

    print("Current turn:", game.current_turn)

    game.switch_turn()

    print("Current turn:", game.current_turn)
