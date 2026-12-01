"""Threaded TCP receiver. The Pygame display stays on the main thread."""
import json
import socket
import threading
import time

DIRECTIONS = frozenset({'left', 'right', 'up', 'down'})


def parse_message(raw):
    message = json.loads(raw)
    if not isinstance(message, dict):
        raise ValueError('Expected a JSON object')
    if message.get('action') == 'restart':
        return 'restart', frozenset()
    keys = message.get('keys')
    if not isinstance(keys, list) or not all(isinstance(k, str) and k in DIRECTIONS for k in keys):
        raise ValueError('keys must be an array of directions')
    return 'keys', frozenset(keys)


class ControllerServer:
    def __init__(self, host='0.0.0.0', port=5000):
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.keys = frozenset()
        self.last_input = 0
        self.input_timeout = 1.0
        self.restart = False
        self.quit = False
        self.peer = None
        self.listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.listener.bind((host, port))
            self.listener.listen(1)
            self.listener.settimeout(0.2)
        except OSError:
            self.listener.close()
            raise
        self.port = self.listener.getsockname()[1]
        self.thread = threading.Thread(target=self._run, name='controller-receiver', daemon=True)
        self.thread.start()

    def snapshot(self):
        with self.lock:
            keys = self.keys if time.monotonic() - self.last_input < self.input_timeout else frozenset()
            restart, self.restart = self.restart, False
            return keys, restart, self.peer, self.quit

    def _run(self):
        while not self.stop.is_set():
            try:
                conn, address = self.listener.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            with conn:
                conn.settimeout(0.2)
                with self.lock:
                    self.peer = address[0]
                buffer = b''
                protocol = None
                try:
                    while not self.stop.is_set():
                        try:
                            data = conn.recv(4096)
                        except socket.timeout:
                            continue
                        if not data:
                            break
                        if protocol is None:
                            protocol = 'json' if data.lstrip().startswith(b'{') else 'starter'
                        if protocol == 'starter':
                            # Starter clients send individual characters without delimiters.
                            # TCP can coalesce them; never compare an entire recv to one key.
                            mapping = {ord('a'): 'left', ord('d'): 'right',
                                       ord('w'): 'up', ord('s'): 'down'}
                            with self.lock:
                                self.keys = frozenset(mapping[c] for c in data if c in mapping)
                                self.last_input = time.monotonic()
                                self.input_timeout = 0.12
                                self.restart |= b'r' in data
                                self.quit |= b'q' in data
                            continue
                        buffer += data
                        if len(buffer) > 16384:
                            break
                        while b'\n' in buffer:
                            line, buffer = buffer.split(b'\n', 1)
                            try:
                                action, keys = parse_message(line)
                            except (ValueError, UnicodeError):
                                continue
                            with self.lock:
                                if action == 'restart':
                                    self.restart = True
                                else:
                                    self.keys = keys
                                    self.last_input = time.monotonic()
                                    self.input_timeout = 1.0
                except OSError:
                    pass
                finally:
                    with self.lock:
                        self.peer = None
                        self.keys = frozenset()

    def close(self):
        self.stop.set()
        self.listener.close()
        self.thread.join(timeout=1)
