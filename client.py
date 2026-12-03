"""
Soccer Catch - CONTROLLER CLIENT (the "remote")
Reads the keyboard and sends it to the game server over TCP.

Run:  py client.py <server_ip>      e.g. py client.py 127.0.0.1
Controls: WASD / arrows move, R restarts, Esc quits.
Protocol: ~30 times a second, one JSON line with the held keys,
e.g. {"keys": ["left", "up"]}  and  {"action": "restart"} to restart.
"""
import argparse
import json
import socket
import threading
import time

DEFAULT_PORT = 5000
SEND_RATE = 30
LETTER_KEYS = {"w": "up", "a": "left", "s": "down", "d": "right"}


class Controller:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.sock = None
        self.held = set()
        self.lock = threading.Lock()
        self.running = True

    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.sock.settimeout(5)
        self.sock.connect((self.host, self.port))
        self.sock.settimeout(None)
        print(f"Connected to game server at {self.host}:{self.port}")

    def send(self, message):
        self.sock.sendall((json.dumps(message) + "\n").encode("utf-8"))

    def press(self, direction):
        with self.lock:
            self.held.add(direction)

    def release(self, direction):
        with self.lock:
            self.held.discard(direction)

    def restart(self):
        self.send({"action": "restart"})
        print("Restart sent")

    def send_loop(self):
        last_printed = None
        while self.running:
            with self.lock:
                keys = sorted(self.held)
            try:
                self.send({"keys": keys})
            except OSError:
                print("Lost connection to the game server.")
                self.running = False
                break
            if keys != last_printed:
                print("holding:", keys or "nothing")
                last_printed = keys
            time.sleep(1 / SEND_RATE)

    def close(self):
        self.running = False
        if self.sock:
            try:
                self.send({"keys": []})
            except OSError:
                pass
            self.sock.close()


def key_to_direction(key, keyboard):
    arrows = {keyboard.Key.up: "up", keyboard.Key.down: "down",
              keyboard.Key.left: "left", keyboard.Key.right: "right"}
    if key in arrows:
        return arrows[key]
    char = getattr(key, "char", None)
    if char:
        return LETTER_KEYS.get(char.lower())
    return None


def main():
    parser = argparse.ArgumentParser(description="Soccer Catch controller")
    parser.add_argument("host", help="IP address of the computer running server.py")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()

    from pynput import keyboard

    controller = Controller(args.host, args.port)
    try:
        controller.connect()
    except OSError as error:
        print(f"Could not connect to {args.host}:{args.port} ({error}).")
        print("Check that server.py is running, the IP is right, and both computers are on the same network.")
        return

    def on_press(key):
        if key == keyboard.Key.esc:
            controller.running = False
            return False
        char = getattr(key, "char", None)
        if char and char.lower() == "r":
            controller.restart()
            return
        direction = key_to_direction(key, keyboard)
        if direction:
            controller.press(direction)

    def on_release(key):
        direction = key_to_direction(key, keyboard)
        if direction:
            controller.release(direction)
        if not controller.running:
            return False

    threading.Thread(target=controller.send_loop, daemon=True).start()
    print("Controls: WASD / arrows to move, R to restart, Esc to quit.")
    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        listener.join()
    controller.close()
    print("Controller closed.")


if __name__ == "__main__":
    main()