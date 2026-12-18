import pygame
from pathlib import Path
from functools import lru_cache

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

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "pieces"

PIECE_SIZE = 60


@lru_cache(maxsize=12)
def load_piece_image(piece):
    path = ASSETS_DIR / f"{piece}.png"
    image = pygame.image.load(str(path))
    return pygame.transform.smoothscale(
        image, (PIECE_SIZE, PIECE_SIZE)
    )


def draw_board(screen, board, font):
    for row in range(8):
        for col in range(8):
            square = pygame.Rect(
                col * SQUARE_SIZE,
                row * SQUARE_SIZE,
                SQUARE_SIZE,
                SQUARE_SIZE,
            )

            color = (
                LIGHT_SQUARE
                if (row + col) % 2 == 0
                else DARK_SQUARE
            )

            pygame.draw.rect(screen, color, square)

            piece = board[row][col]

            if piece is not None:
                image = load_piece_image(piece)
                screen.blit(
                    image,
                    image.get_rect(center=square.center)
                )