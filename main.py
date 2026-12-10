from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pygame

from board import create_initial_state, to_algebraic, copy_state
from ai import evaluate_board
from game import Game
from gui import BOARD_SIZE, SQUARE_SIZE, draw_board
from rules import (apply_move, get_game_status, get_legal_moves_from,
                   get_legal_moves, get_game_over_score)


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



class SearchCancelled(Exception):
    """Raised when a discarded AI search should stop."""


def search_ai_move(state, game, cancelled):
    """Use the existing AI with terminal scores and cancellation."""
    def check():
        if cancelled.is_set():
            raise SearchCancelled()

    def legal(position):
        check()
        if get_game_status(position) in ("checkmate", "stalemate", "draw"):
            return []
        return get_legal_moves(position)

    def score(position):
        check()
        terminal = get_game_over_score(position)
        return evaluate_board(position["board"]) if terminal is None else terminal

    def simulate(position, move):
        check()
        return apply_move(position, move)

    return game.get_ai_move(state, legal, simulate, score)


def draw_button(screen, rect, text, font, active=False):
    color = (37, 108, 77) if active else (65, 73, 86)
    pygame.draw.rect(screen, color, rect, border_radius=8)
    image = font.render(text, True, (255, 255, 255))
    screen.blit(image, image.get_rect(center=rect.center))


def main():
    pygame.init()
    executor = ThreadPoolExecutor(max_workers=1)
    cancelled = Event()
    try:
        screen = pygame.display.set_mode((BOARD_SIZE, BOARD_SIZE + 112))
        status_font = pygame.font.SysFont("Arial,DejaVu Sans", 23)
        hint_font = pygame.font.SysFont("Arial,DejaVu Sans", 16)
        restart_rect = pygame.Rect(BOARD_SIZE - 164, BOARD_SIZE + 28, 148, 48)
        font = pygame.font.SysFont("Apple Symbols,DejaVu Sans", 54)
        clock = pygame.time.Clock()
        state = create_initial_state()
        game = Game()
        selected = None
        moves = []
        menu = True
        mode = "pvp"
        difficulty = "medium"
        future = None
        error = ""
        mode_buttons = [
            (pygame.Rect(38, 210, 240, 52), "pvp", "İki Kişi (PvP)"),
            (pygame.Rect(298, 210, 240, 52), "pvc", "Bilgisayar (PvC)"),
        ]
        difficulty_buttons = [
            (pygame.Rect(38 + i * 174, 320, 152, 48), value, label)
            for i, (value, label) in enumerate([
                ("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")
            ])
        ]
        start_rect = pygame.Rect(168, 420, 240, 56)

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
                    continue
                if menu:
                    for rect, value, _ in mode_buttons:
                        if rect.collidepoint(event.pos):
                            mode = value
                    if mode == "pvc":
                        for rect, value, _ in difficulty_buttons:
                            if rect.collidepoint(event.pos):
                                difficulty = value
                    if start_rect.collidepoint(event.pos):
                        state = create_initial_state()
                        game = Game(mode, difficulty)
                        selected, moves = None, []
                        menu = False
                        error = ""
                    continue
                # Restart stays available even after checkmate or a draw.
                if restart_rect.collidepoint(event.pos):
                    state = create_initial_state()
                    game = Game(mode, difficulty)
                    selected = None
                    moves = []
                    cancelled.set()
                    future = None
                    menu = True
                    error = ""
                    continue
                x, y = event.pos
                # Panel clicks must never be used as board indices.
                if game.game_over or game.is_ai_turn() or not (0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE):
                    continue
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

            if menu:
                screen.fill((32, 36, 42))
                heading = status_font.render("SE307 Chess — Oyun Seçimi", True, (245, 245, 245))
                screen.blit(heading, heading.get_rect(center=(BOARD_SIZE // 2, 130)))
                for rect, value, text in mode_buttons:
                    draw_button(screen, rect, text, status_font, mode == value)
                if mode == "pvc":
                    for rect, value, text in difficulty_buttons:
                        draw_button(screen, rect, text, status_font, difficulty == value)
                    info = hint_font.render("Sen beyazsın. Bilgisayar siyah taşlarla oynar.", True, (220, 220, 220))
                    screen.blit(info, (38, 385))
                draw_button(screen, start_rect, "Oyunu Başlat", status_font, True)
                pygame.display.set_caption("SE307 Chess - Oyun Seçimi")
                pygame.display.flip()
                clock.tick(30)
                continue

            if future is not None and future.done():
                try:
                    move = future.result()
                    if move is not None and move in get_legal_moves(state):
                        state = play_move(state, game, move)
                    else:
                        error = "AI hamlesi alınamadı. Yeni Oyun'u seç."
                except Exception as exc:
                    error = "AI hatası. Yeni Oyun'u seç."
                    print("AI search failed:", repr(exc))
                future = None
            if game.is_ai_turn() and future is None and not error:
                cancelled = Event()
                future = executor.submit(search_ai_move, copy_state(state), game, cancelled)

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
            pygame.draw.rect(screen, (32, 36, 42),
                             (0, BOARD_SIZE, BOARD_SIZE, 112))
            turn_name = {"white": "Beyaz", "black": "Siyah"}
            if game.game_over:
                if game.winner:
                    label = "Mat! " + turn_name.get(game.winner, game.winner) + " kazandı"
                elif game.status == "stalemate":
                    label = "Pat — Berabere"
                else:
                    label = "Berabere"
                hint = "Yeni bir oyun başlatabilirsin."
            else:
                label = "Sıra: " + turn_name.get(game.current_turn, game.current_turn)
                if game.status == "check":
                    label += " — Şah!"
                hint = "Önce taşı, sonra hedef kareyi seç."
            if game.is_ai_turn() and not error:
                hint = "Bilgisayar düşünüyor (" + difficulty + ")..."
            if error:
                hint = error
            text = status_font.render(label, True, (245, 245, 245))
            screen.blit(text, (16, BOARD_SIZE + 24))
            hint_image = hint_font.render(hint, True, (185, 193, 203))
            screen.blit(hint_image, (16, BOARD_SIZE + 64))
            hovered = restart_rect.collidepoint(pygame.mouse.get_pos())
            button_color = (51, 137, 99) if hovered else (37, 108, 77)
            pygame.draw.rect(screen, button_color, restart_rect, border_radius=8)
            button_text = status_font.render("Yeni Oyun", True, (255, 255, 255))
            screen.blit(button_text, button_text.get_rect(center=restart_rect.center))
            pygame.display.flip()
            clock.tick(30)
    finally:
        cancelled.set()
        executor.shutdown(wait=False, cancel_futures=True)
        pygame.quit()


if __name__ == "__main__":
    main()
