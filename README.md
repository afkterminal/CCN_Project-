# Soccer Catch

Pygame game/server for the CS 35201 bucket-catch project. Move a basket net to
catch falling soccer balls. Each catch scores one point. The first ball to touch
the bottom ends the game. Ball speed and basket speed increase every 12 seconds.
Press **R** to restart, or **Escape** to quit.

## Run on Windows

On the current development machine, Python and Pygame are already installed
in the project's `.venv`. Paste these two commands into PowerShell, even if
your terminal starts in `C:\Users\shaga`:

```powershell
Set-Location 'C:\Users\shaga\OneDrive\Desktop\hackthon 2026\CCN_Project'
.\.venv\Scripts\python.exe server.py
```

Use `server.py --local` for keyboard-only play.
WASD and arrow keys move the basket. The window must have keyboard focus.

For a fresh checkout on another computer, install Python 3.13, open PowerShell
in that checkout's directory, and run the following. `python` must refer to that
Python installation (check with `python --version`):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py
```

## Teammate's controller integration

The supplied `Sockets/3-SocketGameInput/GameServer.py` is the starting reference:
the game retains its Pygame display, TCP input receiver, WASD controls, and
separate network/game execution. The display runs on the main thread and the
receiver runs on a worker thread, sharing input through a lock.

The server binds to `0.0.0.0:5000` by default, matching `GameClient.py`'s port.
The client connects to the **game computer's LAN IPv4 address**, not `0.0.0.0`.
Find that address using `ipconfig`. In the starter client, set `host` to that
address, replacing its automatic local-IP detection. Both computers need network
access to each other; allow Python's inbound TCP port 5000 on the private network
if Windows Firewall prompts. No internet connection is needed to play.

The teammate owns the controller implementation. No controller app is included.
The game accepts the existing starter's raw UTF-8 bytes, with no newline needed:

| Byte | Action |
| --- | --- |
| `a` / `d` | Move left / right |
| `w` / `s` | Move up / down |
| `r` | Restart (extension to the starter) |
| `q` | Quit the game |

Repeat movement bytes while a key is held, as in the starter's 0.03-second loop.
Movement expires 0.12 seconds after the last raw input, so releasing a key stops
the basket. The server handles combined bytes and accepts a new client after a
disconnect. No reply from the server is required. Use `--port NUMBER` to change
the port on the game side and use that same port in the controller.

An optional alternative is newline-delimited JSON. A connection must use one
format consistently. Send the full held-key state about 20-30 times per second:

```json
{"keys":["left","up"]}
{"keys":[]}
{"action":"restart"}
```

Every JSON object ends with `\n`. Directions are `left`, `right`, `up`, `down`.
JSON movement expires after one second without an update. Local keyboard input
also works while a controller is connected.

## Verify

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests cover catching, losing, progression, restart, input bounds, actual TCP
starter input, reconnecting, and JSON framing. A two-computer test with the
teammate's controller is still needed before the class demo.

## Repository authorship

Only the two human teammates should be commit authors. Do not add Codex,
Copilot, or other AI co-author trailers to commits. Each teammate should use
their own Git name/email when committing their work.
