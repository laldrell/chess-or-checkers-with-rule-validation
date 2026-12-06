import pygame

from board import create_initial_state
from gui import BOARD_SIZE, SQUARE_SIZE, draw_board
from rules import get_legal_moves_from


def draw_selection(screen, selected, legal_moves):
    if selected is None:
        return

    row, col = selected
    square = pygame.Rect(
        col * SQUARE_SIZE, row * SQUARE_SIZE,
        SQUARE_SIZE, SQUARE_SIZE,
    )
    pygame.draw.rect(screen, (30, 100, 65), square, width=4)

    for move in legal_moves:
        target_row, target_col = move[1]
        center = (
            target_col * SQUARE_SIZE + SQUARE_SIZE // 2,
            target_row * SQUARE_SIZE + SQUARE_SIZE // 2,
        )
        pygame.draw.circle(screen, (30, 100, 65), center, 9)


def main():
    pygame.init()
    try:
        screen = pygame.display.set_mode((BOARD_SIZE, BOARD_SIZE))
        pygame.display.set_caption("SE307 Chess")
        font = pygame.font.SysFont("Apple Symbols,DejaVu Sans", 54)
        clock = pygame.time.Clock()

        state = create_initial_state()
        selected = None
        legal_moves = []
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    x, y = event.pos
                    row = y // SQUARE_SIZE
                    col = x // SQUARE_SIZE
                    position = (row, col)
                    piece = state["board"][row][col]

                    if position == selected or piece is None:
                        selected = None
                        legal_moves = []
                    elif piece[0] == state["current_turn"][0]:
                        selected = position
                        legal_moves = get_legal_moves_from(state, position)
                    else:
                        selected = None
                        legal_moves = []

            draw_board(screen, state["board"], font)
            draw_selection(screen, selected, legal_moves)
            pygame.display.flip()
            clock.tick(30)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
    