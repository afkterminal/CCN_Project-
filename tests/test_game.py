import random
import socket
import time
import unittest

from game import Game, Ball, HEIGHT, WIDTH, BASKET_WIDTH
from network import ControllerServer
from client import Controller
import threading


class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = Game(random.Random(42))
        self.game.spawn_in = 100

    def test_catch_scores_and_removes_ball(self):
        g = self.game
        g.balls = [Ball(g.x + 50, g.y - 19)]
        g.update(0.03, set())
        self.assertEqual(g.score, 1)
        self.assertEqual(g.balls, [])

    def test_first_miss_ends_game_and_freezes_score(self):
        g = self.game
        g.balls = [Ball(20, HEIGHT - 19)]
        g.update(0.03, set())
        self.assertTrue(g.over)
        old_x = g.x
        g.update(0.2, {'right'})
        self.assertEqual(g.x, old_x)
        self.assertEqual(g.score, 0)

    def test_speed_increases_and_restart_resets(self):
        g = self.game
        speeds = g.ball_speed, g.basket_speed
        for _ in range(61):
            g.update(0.2, set())
        self.assertGreater(g.ball_speed, speeds[0])
        self.assertGreater(g.basket_speed, speeds[1])
        g.over, g.score = True, 5
        g.reset()
        self.assertEqual((g.over, g.score, g.level, g.balls), (False, 0, 1, []))

    def test_random_spawns_and_movement_bounds(self):
        g = self.game
        positions = []
        for _ in range(20):
            g.spawn_in = 0
            g.update(0.02, {'right', 'down'})
            positions.append(g.balls[-1].x)
            g.balls.clear()
        self.assertGreater(len(set(positions)), 1)
        for _ in range(30):
            g.update(0.2, {'right', 'down'})
        self.assertLessEqual(g.x + BASKET_WIDTH, WIDTH)
        self.assertLess(g.y, HEIGHT)


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.server = ControllerServer('127.0.0.1', 0)
        self.client = socket.create_connection(('127.0.0.1', self.server.port))

    def tearDown(self):
        self.client.close()
        self.server.close()

    def wait_for(self, predicate):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            snapshot = self.server.snapshot()
            if predicate(snapshot):
                return snapshot
            time.sleep(0.005)
        self.fail('Timed out waiting for receiver')

    def test_starter_combined_input_expiry_restart_quit(self):
        self.client.sendall(b'dw')
        self.wait_for(lambda s: s[0] == {'right', 'up'})
        time.sleep(0.15)
        self.assertFalse(self.server.snapshot()[0])
        self.client.sendall(b'r')
        self.wait_for(lambda s: s[1])
        self.client.sendall(b'q')
        self.wait_for(lambda s: s[3])

    def test_disconnect_and_reconnect(self):
        self.client.sendall(b'a')
        self.wait_for(lambda s: s[0] == {'left'})
        self.client.close()
        self.wait_for(lambda s: s[2] is None and not s[0])
        self.client = socket.create_connection(('127.0.0.1', self.server.port))
        self.client.sendall(b'd')
        self.wait_for(lambda s: s[0] == {'right'})

    def test_json_split_and_combined_messages(self):
        self.client.sendall(b'{"keys":[')
        self.client.sendall(b'"left"]}\ninvalid\n{"keys":["right"]}\n')
        self.wait_for(lambda s: s[0] == {'right'})
        self.client.sendall(b'{"keys":[]}\n')
        self.wait_for(lambda s: not s[0])

    def test_controller_drives_game_and_restarts_after_miss(self):
        self.client.close()
        controller = Controller('127.0.0.1', self.server.port)
        controller.connect()
        sender = threading.Thread(target=controller.send_loop, daemon=True)
        try:
            controller.press('right')
            sender.start()
            keys, _, peer, _ = self.wait_for(lambda s: s[0] == {'right'})
            self.assertIsNotNone(peer)
            self.assertTrue(self.server.thread.is_alive())
            game = Game()
            old_x = game.x
            game.update(0.1, keys)
            self.assertGreater(game.x, old_x)
            controller.release('right')
            keys, _, _, _ = self.wait_for(lambda s: not s[0])
            old_x = game.x
            game.update(0.1, keys)
            self.assertEqual(game.x, old_x)
            game.balls = [Ball(20, HEIGHT - 19)]
            game.update(0.03, set())
            self.assertTrue(game.over)
            controller.restart()
            _, restart, _, _ = self.wait_for(lambda s: s[1])
            if restart:
                game.reset()
            self.assertFalse(game.over)
            self.assertEqual(game.score, 0)
            controller.press('left')
            keys, _, _, _ = self.wait_for(lambda s: s[0] == {'left'})
            old_x = game.x
            game.update(0.1, keys)
            self.assertLess(game.x, old_x)
        finally:
            controller.running = False
            sender.join(timeout=1)
            controller.close()


if __name__ == '__main__':
    unittest.main()
