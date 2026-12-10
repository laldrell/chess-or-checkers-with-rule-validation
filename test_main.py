"""Integration tests for the GUI's existing rules and AI adapters."""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import unittest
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
            [click(450, 625)],  # Return to menu
            [],
            [pygame.event.Event(pygame.QUIT)],
        ])
        with patch.object(app.pygame.event, "get", side_effect=lambda: next(events)), patch.object(app, "Game", wraps=Game) as constructor:
            app.main()
        self.assertIn(unittest.mock.call("pvc", "easy"), constructor.call_args_list)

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
