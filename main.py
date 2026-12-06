import pygame

from board import create_initial_state
from gui import BOARD_SIZE, draw_board


def main():
    pygame.init()
    try:
        screen = pygame.display.set_mode((BOARD_SIZE, BOARD_SIZE))
        pygame.display.set_caption("SE307 Chess")
        font = pygame.font.SysFont("Apple Symbols,DejaVu Sans", 54)
        clock = pygame.time.Clock()

        state = create_initial_state()
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            draw_board(screen, state["board"], font)
            pygame.display.flip()
            clock.tick(30)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
    