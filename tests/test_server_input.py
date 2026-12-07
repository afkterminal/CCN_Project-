"""Check input routing through the server's actual GUI/game loop."""
from collections import defaultdict
from contextlib import ExitStack
import sys
import unittest
from unittest.mock import patch

import pygame
import server
from game import Game


class ServerInputTests(unittest.TestCase):
    def run_frames(self, local=False, remote_restart=False):
        game = Game()
        game.spawn_in = 100
        game.score = 7
        initial_x = game.x
        pressed = defaultdict(bool, {pygame.K_RIGHT: True})
        events = [[pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r)],
                  [pygame.event.Event(pygame.QUIT)]]
        with ExitStack() as stack:
            stack.enter_context(patch.object(sys, 'argv', ['server.py'] + (['--local'] if local else [])))
            stack.enter_context(patch.object(server, 'Game', return_value=game))
            receiver = stack.enter_context(patch.object(server, 'ControllerServer')).return_value
            remote_keys = {'left'} if remote_restart else set()
            receiver.snapshot.side_effect = [(remote_keys, remote_restart, 'test-client', False),
                                             (set(), False, 'test-client', False)]
            for target in ('init', 'quit', 'display.set_mode', 'display.set_caption',
                           'display.flip', 'font.SysFont'):
                stack.enter_context(patch('server.pygame.' + target))
            clock = stack.enter_context(patch('server.pygame.time.Clock')).return_value
            clock.tick.return_value = 100
            stack.enter_context(patch('server.pygame.event.get', side_effect=events))
            read_keys = stack.enter_context(patch('server.pygame.key.get_pressed', return_value=pressed))
            resets = stack.enter_context(patch.object(game, 'reset', wraps=game.reset))
            rendering = stack.enter_context(patch.object(server, 'draw'))
            server.main()
            if local:
                read_keys.assert_called()
            else:
                read_keys.assert_not_called()
                receiver.close.assert_called_once()
            self.assertEqual(rendering.call_args.kwargs['local'], local)
            return game, initial_x, resets.call_count

    def test_network_mode_ignores_server_movement_and_restart(self):
        game, initial_x, resets = self.run_frames()
        self.assertEqual(game.x, initial_x)
        self.assertEqual(game.score, 7)
        self.assertEqual(resets, 0)

    def test_network_mode_accepts_client_movement_and_restart(self):
        game, initial_x, resets = self.run_frames(remote_restart=True)
        self.assertLess(game.x, initial_x)
        self.assertEqual(game.score, 0)
        self.assertEqual(resets, 1)

    def test_explicit_local_mode_keeps_keyboard_controls(self):
        game, initial_x, resets = self.run_frames(local=True)
        self.assertGreater(game.x, initial_x)
        self.assertEqual(game.score, 0)
        self.assertEqual(resets, 1)
