import pygame


SQUARE_SIZE = 72
BOARD_SIZE = 8 * SQUARE_SIZE

LIGHT_SQUARE = (240, 217, 181)
DARK_SQUARE = (181, 136, 99)

PIECE_SYMBOLS = {
    "wK": "♔", "wQ": "♕", "wR": "♖",
    "wB": "♗", "wN": "♘", "wP": "♙",
    "bK": "♚", "bQ": "♛", "bR": "♜",
    "bB": "♝", "bN": "♞", "bP": "♟",
}


def draw_board(screen, board, font):
    for row in range(8):
        for col in range(8):
            square = pygame.Rect(
                col * SQUARE_SIZE, row * SQUARE_SIZE,
                SQUARE_SIZE, SQUARE_SIZE,
            )
            color = LIGHT_SQUARE if (row + col) % 2 == 0 else DARK_SQUARE
            pygame.draw.rect(screen, color, square)

            piece = board[row][col]
            if piece is not None:
                symbol = PIECE_SYMBOLS[piece]
                image = font.render(symbol, True, (32, 28, 25))
                screen.blit(image, image.get_rect(center=square.center))