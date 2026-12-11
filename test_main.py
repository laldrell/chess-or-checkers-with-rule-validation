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
from board import create_initial_state, copy_state, from_algebraic
from game import Game
from rules import get_legal_moves


class ApplicationTests(unittest.TestCase):
    def test_ai_legal_reply_preserves_state_and_updates_turn(self):
        for difficulty in ("easy", "medium", "hard"):
            with self.subTest(difficulty=difficulty):
                game = Game("pvc", difficulty)
                state = app.play_move(create_initial_state(), game,
                                      (from_algebraic("e2"), from_algebraic("e4")))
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
        state = app.play_move(create_initial_state(), game,
                              (from_algebraic("e2"), from_algebraic("e4")))
        with self.assertRaises(app.SearchCancelled):
            app.search_ai_move(state, game, cancelled)

    def test_menu_pvc_start_and_restart(self):
        def click(x, y):
            return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(x, y))
        events = iter([
            [click(350, 235)],  # PvC
            [click(65, 342)],   # Easy
            [click(250, 445)],  # Start
            [click(450, app.BOARD_SIZE + 135)],  # Return to menu
            [],
            [pygame.event.Event(pygame.QUIT)],
        ])
        with patch.object(app.pygame.event, "get", side_effect=lambda: next(events)), patch.object(app, "Game", wraps=Game) as constructor:
            app.main()
        self.assertIn(unittest.mock.call("pvc", "easy"), constructor.call_args_list)

    def run_ui(self, clicks):
        events = [[pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)]
                  for pos in clicks]
        events.append([pygame.event.Event(pygame.QUIT)])
        with patch.object(app.pygame.event, "get", side_effect=events):
            app.main()

    def test_save_reset_load_and_continue(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "save.json"
            with patch.object(app, "SAVE_PATH", path):
                self.run_ui([
                    (250, 445),  # Start PvP
                    (324, 468), (324, 324),  # e2-e4
                    (80, app.BOARD_SIZE + 135),  # Save
                    (450, app.BOARD_SIZE + 135),  # New game menu
                    (250, 515),  # Load from menu
                    (324, 108), (324, 252),  # e7-e5 after restoring black's turn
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
                    (250, 445), (324, 468), (324, 324),
                    (260, app.BOARD_SIZE + 135),  # No save exists
                    (80, app.BOARD_SIZE + 135),
                ])
            state, game = app.load_game(path)
            self.assertEqual(game.current_turn, "black")
            self.assertEqual(len(game.move_history), 1)
            self.assertEqual(state["board"][4][4], "wP")

    def test_checkmate_scores_and_stops_ai(self):
        game = Game("pvc", "easy")
        state = create_initial_state()
        for start, end in [("f2","f3"), ("e7","e5"), ("g2","g4"), ("d8","h4")]:
            state = app.play_move(state, game, (from_algebraic(start), from_algebraic(end)))
        self.assertEqual(game.status, "checkmate")
        self.assertFalse(game.is_ai_turn())
        self.assertLess(app.get_game_over_score(state), -100)


if __name__ == "__main__":
    unittest.main()
