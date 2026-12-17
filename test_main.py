"""Integration tests for the GUI's existing rules and AI adapters."""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import unittest
import tempfile
from pathlib import Path
from threading import Event
from unittest.mock import patch
import pygame
import main as app

from board import (
    create_initial_state,
    create_state,
    copy_state,
    from_algebraic
)
from game import Game
from rules import get_legal_moves
from replay import Replay
from storage import save_game, load_game


class ApplicationTests(unittest.TestCase):

    def test_ai_legal_reply_preserves_state_and_updates_turn(self):
        for difficulty in ("easy", "medium", "hard"):
            with self.subTest(difficulty=difficulty):
                game = Game("pvc", difficulty)
                state = app.play_move(
                    create_initial_state(), game,
                    (from_algebraic("e2"), from_algebraic("e4"))
                )

                original = copy_state(state)
                move = app.search_ai_move(state, game, Event())

                self.assertIn(move, get_legal_moves(state))
                self.assertEqual(state, original)

                state = app.play_move(state, game, move)

                self.assertEqual(state["current_turn"], "white")
                self.assertEqual(game.current_turn, "white")
                self.assertEqual(len(game.move_history), 2)

    def test_cancelled_search(self):
        cancelled = Event()
        cancelled.set()

        game = Game("pvc", "hard")

        state = app.play_move(
            create_initial_state(), game,
            (from_algebraic("e2"), from_algebraic("e4"))
        )

        with self.assertRaises(app.SearchCancelled):
            app.search_ai_move(state, game, cancelled)

    def test_menu_pvc_start_and_restart(self):
        def click(x, y):
            return pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(x, y)
            )

        events = iter([
            [click(350, 235)],
            [click(65, 342)],
            [click(250, 445)],
            [click(450, app.BOARD_SIZE + 135)],
            [],
            [pygame.event.Event(pygame.QUIT)],
        ])

        with patch.object(
            app.pygame.event, "get",
            side_effect=lambda: next(events)
        ), patch.object(app, "Game", wraps=Game) as constructor:
            app.main()

        self.assertIn(
            unittest.mock.call("pvc", "easy"),
            constructor.call_args_list
        )

    def run_ui(self, clicks):
        events = [
            [
                pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    button=1,
                    pos=pos
                )
            ]
            for pos in clicks
        ]

        events.append([pygame.event.Event(pygame.QUIT)])

        with patch.object(
            app.pygame.event, "get",
            side_effect=events
        ):
            app.main()

    def test_save_reset_load_and_continue(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "save.json"

            with patch.object(app, "SAVE_PATH", path):
                self.run_ui([
                    (250, 445),
                    (324, 468), (324, 324),
                    (80, app.BOARD_SIZE + 135),
                    (450, app.BOARD_SIZE + 135),
                    (250, 515),
                    (324, 108), (324, 252),
                    (80, app.BOARD_SIZE + 135),
                ])

            state, game = app.load_game(path)

            self.assertEqual(game.current_turn, "white")
            self.assertEqual(len(game.move_history), 2)
            self.assertEqual(state["board"][4][4], "wP")
            self.assertEqual(state["board"][3][4], "bP")

    def test_failed_load_keeps_current_session(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"

            with patch.object(app, "SAVE_PATH", path):
                self.run_ui([
                    (250, 445),
                    (324, 468), (324, 324),
                    (260, app.BOARD_SIZE + 135),
                    (80, app.BOARD_SIZE + 135),
                ])

            state, game = app.load_game(path)

            self.assertEqual(game.current_turn, "black")
            self.assertEqual(len(game.move_history), 1)
            self.assertEqual(state["board"][4][4], "wP")

    def test_checkmate_scores_and_stops_ai(self):
        game = Game("pvc", "easy")
        state = create_initial_state()

        for start, end in [
            ("f2", "f3"),
            ("e7", "e5"),
            ("g2", "g4"),
            ("d8", "h4")
        ]:
            state = app.play_move(
                state, game,
                (from_algebraic(start), from_algebraic(end))
            )

        self.assertEqual(game.status, "checkmate")
        self.assertFalse(game.is_ai_turn())
        self.assertLess(app.get_game_over_score(state), -100)

    # Special move integration helpers

    def promotion_state(self, color="white"):
        board = [[None for _ in range(8)] for _ in range(8)]

        board[7][4] = "wK"
        board[0][4] = "bK"

        if color == "white":
            board[1][0] = "wP"
        else:
            board[6][0] = "bP"

        rights = {
            "white": {
                "kingside": False,
                "queenside": False
            },
            "black": {
                "kingside": False,
                "queenside": False
            }
        }

        return create_state(
            board, color, rights, None, 0, 1
        )

    def play_sequence(self, state, game, sequence):
        for start, end in sequence:
            move = (
                from_algebraic(start),
                from_algebraic(end)
            )

            state = app.play_move(state, game, move)

        return state

    # New integration tests

    def test_white_promotion_history(self):
        for piece in ("Q", "R", "B", "N"):
            with self.subTest(piece=piece):
                game = Game()
                state = self.promotion_state("white")

                move = (
                    from_algebraic("a7"),
                    from_algebraic("a8"),
                    piece
                )

                self.assertIn(move, get_legal_moves(state))

                state = app.play_move(state, game, move)

                self.assertEqual(
                    state["board"][0][0],
                    "w" + piece
                )

                self.assertEqual(game.move_history[0], {
                    "player": "white",
                    "start": "a7",
                    "end": "a8",
                    "promotion": piece
                })

    def test_black_promotion_history(self):
        game = Game("pvc", "easy")
        game.switch_turn()

        state = self.promotion_state("black")

        move = (
            from_algebraic("a2"),
            from_algebraic("a1"),
            "N"
        )

        self.assertIn(move, get_legal_moves(state))

        state = app.play_move(state, game, move)

        self.assertEqual(state["board"][7][0], "bN")

        self.assertEqual(game.move_history[0], {
            "player": "black",
            "start": "a2",
            "end": "a1",
            "promotion": "N"
        })

    def test_castling_history(self):
        game = Game()
        state = create_initial_state()

        sequence = [
            ("e2", "e4"),
            ("e7", "e5"),
            ("g1", "f3"),
            ("b8", "c6"),
            ("f1", "c4"),
            ("g8", "f6"),
            ("e1", "g1")
        ]

        state = self.play_sequence(state, game, sequence)

        self.assertEqual(state["board"][7][6], "wK")
        self.assertEqual(state["board"][7][5], "wR")

        self.assertEqual(game.move_history[-1], {
            "player": "white",
            "start": "e1",
            "end": "g1",
            "special": "castling"
        })

    def test_en_passant_history(self):
        game = Game()
        state = create_initial_state()

        sequence = [
            ("e2", "e4"),
            ("a7", "a6"),
            ("e4", "e5"),
            ("d7", "d5"),
            ("e5", "d6")
        ]

        state = self.play_sequence(state, game, sequence)

        self.assertEqual(state["board"][2][3], "wP")
        self.assertIsNone(state["board"][3][3])

        self.assertEqual(game.move_history[-1], {
            "player": "white",
            "start": "e5",
            "end": "d6",
            "special": "en_passant"
        })

    def test_normal_move_history_compatibility(self):
        game = Game()
        state = create_initial_state()

        state = app.play_move(
            state, game,
            (from_algebraic("e2"), from_algebraic("e4"))
        )

        self.assertEqual(game.move_history[0], {
            "player": "white",
            "start": "e2",
            "end": "e4"
        })

    def test_replay_with_special_moves(self):
        scenarios = [
            [
                ("e2", "e4"),
                ("e7", "e5"),
                ("g1", "f3"),
                ("b8", "c6"),
                ("f1", "c4"),
                ("g8", "f6"),
                ("e1", "g1")
            ],
            [
                ("e2", "e4"),
                ("a7", "a6"),
                ("e4", "e5"),
                ("d7", "d5"),
                ("e5", "d6")
            ]
        ]

        for sequence in scenarios:
            with self.subTest(sequence=sequence):
                game = Game()
                state = create_initial_state()

                state = self.play_sequence(
                    state, game, sequence
                )

                original = copy_state(state)

                replay = Replay(
                    game.get_move_history(),
                    expected_state=state
                )

                self.assertEqual(
                    replay.total_moves,
                    len(sequence)
                )

                self.assertEqual(replay.last(), state)
                self.assertEqual(
                    replay.first(),
                    create_initial_state()
                )
                self.assertEqual(state, original)

        game = Game()
        initial = self.promotion_state("white")
        state = copy_state(initial)

        state = app.play_move(
            state, game,
            (
                from_algebraic("a7"),
                from_algebraic("a8"),
                "N"
            )
        )

        replay = Replay(
            game.get_move_history(),
            initial_state=initial,
            expected_state=state
        )

        self.assertEqual(replay.last(), state)
        self.assertEqual(replay.first(), initial)

    def test_save_load_preserves_promotion(self):
        game = Game()
        state = self.promotion_state("white")

        state = app.play_move(
            state, game,
            (
                from_algebraic("a7"),
                from_algebraic("a8"),
                "Q"
            )
        )

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "promotion_save.json"

            save_game(path, state, game)

            loaded_state, loaded_game = load_game(path)

            self.assertEqual(loaded_state, state)

            self.assertEqual(
                loaded_game.move_history,
                game.move_history
            )

            self.assertEqual(
                loaded_game.move_history[0]["promotion"],
                "Q"
            )

            self.assertEqual(
                loaded_state["board"][0][0],
                "wQ"
            )


if __name__ == "__main__":
    unittest.main()