import pygame

from board import create_initial_state, to_algebraic
from game import Game
from gui import BOARD_SIZE, SQUARE_SIZE, draw_board
from rules import apply_move, get_game_status, get_legal_moves_from


def play_move(state, game, move):
    state = apply_move(state, move)
    game.record_move(to_algebraic(move[0]), to_algebraic(move[1]))
    game.switch_turn()
    status = get_game_status(state)
    if status == "draw":
        game.declare_draw()
    else:
        game.update_game_status(status in ("check", "checkmate"),
                                status not in ("checkmate", "stalemate"))
    return state


def main():
    pygame.init()
    try:
        screen = pygame.display.set_mode((BOARD_SIZE, BOARD_SIZE))
        font = pygame.font.SysFont("Apple Symbols,DejaVu Sans", 54)
        clock = pygame.time.Clock()
        state = create_initial_state()
        game = Game()
        selected = None
        moves = []

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1 or game.game_over:
                    continue
                x, y = event.pos
                square = (y // SQUARE_SIZE, x // SQUARE_SIZE)
                for move in moves:
                    if move[1] == square and (len(move) == 2 or move[2] == "Q"):
                        state = play_move(state, game, move)
                        selected = None
                        moves = []
                        break
                else:
                    row, col = square
                    piece = state["board"][row][col]
                    if square != selected and piece and piece[0] == game.current_turn[0]:
                        selected = square
                        moves = get_legal_moves_from(state, square)
                    else:
                        selected = None
                        moves = []

            title = f"{game.current_turn.capitalize()} to move"
            if game.game_over:
                title = game.status.capitalize()
                if game.winner:
                    title += f" - {game.winner.capitalize()} wins"
            elif game.status == "check":
                title += " - Check"
            pygame.display.set_caption(f"SE307 Chess - {title}")
            draw_board(screen, state["board"], font)
            if selected is not None:
                row, col = selected
                rect = pygame.Rect(col * SQUARE_SIZE, row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
                pygame.draw.rect(screen, (30, 100, 65), rect, width=4)
            for move in moves:
                row, col = move[1]
                center = (col * SQUARE_SIZE + SQUARE_SIZE // 2,
                          row * SQUARE_SIZE + SQUARE_SIZE // 2)
                pygame.draw.circle(screen, (30, 100, 65), center, 9)
            pygame.display.flip()
            clock.tick(30)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
