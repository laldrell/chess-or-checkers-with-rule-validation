from concurrent.futures import ThreadPoolExecutor
from threading import Event
from pathlib import Path

import pygame

from board import create_initial_state, to_algebraic, copy_state
from ai import evaluate_board
from game import Game
from gui import BOARD_SIZE, SQUARE_SIZE, draw_board, load_piece_image
from rules import (apply_move, get_game_status, get_legal_moves_from,
                   get_legal_moves, get_game_over_score)

from storage import save_game, load_game
from replay import make_history_entry

SAVE_PATH = Path.home() / ".se307_chess" / "saved_game.json"


def play_move(state, game, move):
    entry = make_history_entry(state, move)

    state = apply_move(state, move)

    game.record_move(
        entry["start"],
        entry["end"],
        promotion=entry.get("promotion"),
        special=entry.get("special")
    )

    game.switch_turn()
    status = get_game_status(state)

    if status == "draw":
        game.declare_draw()
    else:
        game.update_game_status(
            status in ("check", "checkmate"),
            status not in ("checkmate", "stalemate")
        )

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
        if get_game_status(position) in (
            "checkmate", "stalemate", "draw"
        ):
            return []
        return get_legal_moves(position)

    def score(position):
        check()
        terminal = get_game_over_score(position)
        return (
            evaluate_board(position["board"])
            if terminal is None else terminal
        )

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
        screen = pygame.display.set_mode(
            (BOARD_SIZE, BOARD_SIZE + 176)
        )

        status_font = pygame.font.SysFont(
            "Arial,DejaVu Sans", 23
        )
        hint_font = pygame.font.SysFont(
            "Arial,DejaVu Sans", 16
        )

        restart_rect = pygame.Rect(
            396, BOARD_SIZE + 112, 164, 48
        )
        save_rect = pygame.Rect(
            16, BOARD_SIZE + 112, 172, 48
        )
        load_rect = pygame.Rect(
            204, BOARD_SIZE + 112, 176, 48
        )
        menu_load_rect = pygame.Rect(168, 492, 240, 52)

        font = pygame.font.SysFont(
            "Apple Symbols,DejaVu Sans", 54
        )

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
        notice = ""
        pending_promotion = {}
        promotion_buttons = [
            (pygame.Rect(40 + i * 126, 250, 118, 100), code, label)
            for i, (code, label) in enumerate([
                ("Q", "Vezir"), ("R", "Kale"),
                ("B", "Fil"), ("N", "At")
            ])
        ]

        mode_buttons = [
            (
                pygame.Rect(38, 210, 240, 52),
                "pvp",
                "İki Kişi (PvP)"
            ),
            (
                pygame.Rect(298, 210, 240, 52),
                "pvc",
                "Bilgisayar (PvC)"
            ),
        ]

        difficulty_buttons = [
            (
                pygame.Rect(38 + i * 174, 320, 152, 48),
                value,
                label
            )
            for i, (value, label) in enumerate([
                ("easy", "Easy"),
                ("medium", "Medium"),
                ("hard", "Hard")
            ])
        ]

        start_rect = pygame.Rect(168, 420, 240, 56)

        while True:
            for event in pygame.event.get():

                if event.type == pygame.QUIT:
                    return

                if (pending_promotion and event.type == pygame.KEYDOWN
                        and event.key == pygame.K_ESCAPE):
                    pending_promotion = {}
                    continue

                if (
                    event.type != pygame.MOUSEBUTTONDOWN
                    or event.button != 1
                ):
                    continue

                if pending_promotion:
                    for rect, code, _ in promotion_buttons:
                        if rect.collidepoint(event.pos) and code in pending_promotion:
                            state = play_move(state, game, pending_promotion[code])
                            pending_promotion = {}
                            selected, moves = None, []
                            break
                    continue

                # Read and validate before replacing the active session.
                if (
                    menu and menu_load_rect.collidepoint(event.pos)
                ) or (
                    not menu and load_rect.collidepoint(event.pos)
                ):
                    try:
                        loaded_state, loaded_game = load_game(
                            SAVE_PATH
                        )

                    except (OSError, ValueError) as exc:
                        notice = (
                            "Kayıt yüklenemedi. "
                            "Geçerli bir kayıt gerekli."
                        )
                        print("Load failed:", exc)

                    else:
                        cancelled.set()

                        if future is not None:
                            future.cancel()

                        future = None
                        state, game = loaded_state, loaded_game
                        mode = game.mode
                        difficulty = game.difficulty
                        selected, moves = None, []
                        error = ""
                        notice = "Kayıt yüklendi."
                        menu = False

                    continue

                if (
                    not menu
                    and save_rect.collidepoint(event.pos)
                ):
                    try:
                        SAVE_PATH.parent.mkdir(
                            parents=True,
                            exist_ok=True
                        )

                        save_game(SAVE_PATH, state, game)

                    except (OSError, ValueError) as exc:
                        notice = "Oyun kaydedilemedi."
                        print("Save failed:", exc)

                    else:
                        notice = (
                            "Kaydedildi. "
                            "Önceki kaydın üzerine yazıldı."
                        )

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
                        notice = ""

                    continue

                # Restart stays available after checkmate or a draw.
                if restart_rect.collidepoint(event.pos):
                    state = create_initial_state()
                    game = Game(mode, difficulty)
                    selected = None
                    moves = []
                    cancelled.set()
                    future = None
                    menu = True
                    error = ""
                    notice = ""
                    continue

                x, y = event.pos

                # Panel clicks must never be used as board indices.
                if (
                    game.game_over
                    or game.is_ai_turn()
                    or not (
                        0 <= x < BOARD_SIZE
                        and 0 <= y < BOARD_SIZE
                    )
                ):
                    continue

                square = (
                    y // SQUARE_SIZE,
                    x // SQUARE_SIZE
                )

                candidates = [move for move in moves if move[1] == square]
                if candidates:
                    promotions = {
                        move[2]: move for move in candidates
                        if len(move) > 2 and move[2] in ("Q", "R", "B", "N")
                    }
                    if promotions:
                        pending_promotion = promotions
                    else:
                        state = play_move(state, game, candidates[0])
                        selected, moves = None, []
                else:
                    row, col = square
                    piece = state["board"][row][col]

                    if (
                        square != selected
                        and piece
                        and piece[0] == game.current_turn[0]
                    ):
                        selected = square
                        moves = get_legal_moves_from(
                            state, square
                        )

                    else:
                        selected = None
                        moves = []

            if menu:
                screen.fill((32, 36, 42))

                heading = status_font.render(
                    "SE307 Chess — Oyun Seçimi",
                    True,
                    (245, 245, 245)
                )

                screen.blit(
                    heading,
                    heading.get_rect(
                        center=(BOARD_SIZE // 2, 130)
                    )
                )

                for rect, value, text in mode_buttons:
                    draw_button(
                        screen,
                        rect,
                        text,
                        status_font,
                        mode == value
                    )

                if mode == "pvc":

                    for rect, value, text in difficulty_buttons:
                        draw_button(
                            screen,
                            rect,
                            text,
                            status_font,
                            difficulty == value
                        )

                    info = hint_font.render(
                        "Sen beyazsın. "
                        "Bilgisayar siyah taşlarla oynar.",
                        True,
                        (220, 220, 220)
                    )

                    screen.blit(info, (38, 385))

                draw_button(
                    screen,
                    start_rect,
                    "Oyunu Başlat",
                    status_font,
                    True
                )

                draw_button(
                    screen,
                    menu_load_rect,
                    "Kayıtlı Oyunu Yükle",
                    hint_font
                )

                message = hint_font.render(
                    notice,
                    True,
                    (220, 220, 220)
                )

                screen.blit(message, (16, 568))

                pygame.display.set_caption(
                    "SE307 Chess - Oyun Seçimi"
                )

                pygame.display.flip()
                clock.tick(30)
                continue

            if future is not None and future.done():

                try:
                    move = future.result()

                    if (
                        move is not None
                        and move in get_legal_moves(state)
                    ):
                        state = play_move(state, game, move)

                    else:
                        error = (
                            "AI hamlesi alınamadı. "
                            "Yeni Oyun'u seç."
                        )

                except Exception as exc:
                    error = "AI hatası. Yeni Oyun'u seç."
                    print("AI search failed:", repr(exc))

                future = None

            if (
                game.is_ai_turn()
                and not pending_promotion
                and future is None
                and not error
            ):
                cancelled = Event()

                future = executor.submit(
                    search_ai_move,
                    copy_state(state),
                    game,
                    cancelled
                )

            title = f"{game.current_turn.capitalize()} to move"

            if game.game_over:
                title = game.status.capitalize()

                if game.winner:
                    title += (
                        f" - {game.winner.capitalize()} wins"
                    )

            elif game.status == "check":
                title += " - Check"

            pygame.display.set_caption(
                f"SE307 Chess - {title}"
            )

            draw_board(screen, state["board"], font)

            if selected is not None:
                row, col = selected

                rect = pygame.Rect(
                    col * SQUARE_SIZE,
                    row * SQUARE_SIZE,
                    SQUARE_SIZE,
                    SQUARE_SIZE
                )

                pygame.draw.rect(
                    screen,
                    (30, 100, 65),
                    rect,
                    width=4
                )

            for move in moves:
                row, col = move[1]

                center = (
                    col * SQUARE_SIZE + SQUARE_SIZE // 2,
                    row * SQUARE_SIZE + SQUARE_SIZE // 2
                )

                pygame.draw.circle(
                    screen,
                    (30, 100, 65),
                    center,
                    9
                )

            pygame.draw.rect(
                screen,
                (32, 36, 42),
                (0, BOARD_SIZE, BOARD_SIZE, 176)
            )

            turn_name = {
                "white": "Beyaz",
                "black": "Siyah"
            }

            if game.game_over:

                if game.winner:
                    label = (
                        "Mat! "
                        + turn_name.get(game.winner, game.winner)
                        + " kazandı"
                    )

                elif game.status == "stalemate":
                    label = "Pat — Berabere"

                else:
                    label = "Berabere"

                hint = "Yeni bir oyun başlatabilirsin."

            else:
                label = (
                    "Sıra: "
                    + turn_name.get(
                        game.current_turn,
                        game.current_turn
                    )
                )

                if game.status == "check":
                    label += " — Şah!"

                hint = "Önce taşı, sonra hedef kareyi seç."

            if game.is_ai_turn() and not error:
                hint = (
                    "Bilgisayar düşünüyor ("
                    + difficulty
                    + ")..."
                )

            if error:
                hint = error

            text = status_font.render(
                label,
                True,
                (245, 245, 245)
            )

            screen.blit(
                text,
                (16, BOARD_SIZE + 24)
            )

            hint_image = hint_font.render(
                hint,
                True,
                (185, 193, 203)
            )

            screen.blit(
                hint_image,
                (16, BOARD_SIZE + 64)
            )

            message = hint_font.render(
                notice,
                True,
                (185, 220, 193)
            )

            screen.blit(
                message,
                (16, BOARD_SIZE + 88)
            )

            draw_button(
                screen,
                save_rect,
                "Kaydet",
                status_font
            )

            draw_button(
                screen,
                load_rect,
                "Yükle",
                status_font
            )

            hovered = restart_rect.collidepoint(
                pygame.mouse.get_pos()
            )

            button_color = (
                (51, 137, 99)
                if hovered else (37, 108, 77)
            )

            pygame.draw.rect(
                screen,
                button_color,
                restart_rect,
                border_radius=8
            )

            button_text = status_font.render(
                "Yeni Oyun",
                True,
                (255, 255, 255)
            )

            screen.blit(
                button_text,
                button_text.get_rect(
                    center=restart_rect.center
                )
            )

            if pending_promotion:
                pygame.draw.rect(screen, (32, 36, 42), (24, 180, 528, 220), border_radius=12)
                heading = status_font.render("Piyon terfisi: Taş seç", True, (245, 245, 245))
                screen.blit(heading, heading.get_rect(center=(BOARD_SIZE // 2, 215)))
                for rect, code, label in promotion_buttons:
                    if code not in pending_promotion:
                        continue
                    pygame.draw.rect(screen, (65, 73, 86), rect, border_radius=8)
                    image = load_piece_image(game.current_turn[0] + code)
                    screen.blit(image, image.get_rect(center=(rect.centerx, rect.y + 34)))
                    text = hint_font.render(label, True, (255, 255, 255))
                    screen.blit(text, text.get_rect(center=(rect.centerx, rect.bottom - 18)))
                hint = hint_font.render("Esc: İptal", True, (220, 220, 220))
                screen.blit(hint, hint.get_rect(center=(BOARD_SIZE // 2, 378)))

            pygame.display.flip()
            clock.tick(30)

    finally:
        cancelled.set()
        executor.shutdown(
            wait=False,
            cancel_futures=True
        )
        pygame.quit()


if __name__ == "__main__":
    main() 