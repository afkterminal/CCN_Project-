# Soccer Catch

Pygame game/server for the CS 35201 bucket-catch project. Move a basket net to
catch falling soccer balls. Each catch scores one point. The first ball to touch
the bottom ends the game. Ball speed and basket speed increase every 12 seconds.
Press **R on the client** to restart. Escape in the server window closes it.

## Run on Windows

Download and extract the GitHub repository ZIP, then double-click **Launch
Server.cmd**. It launches only the server using the included
`dist/SoccerCatchServer.exe`; Python is not required. The Python setup below is
for running or editing the source instead.

On the current development machine, Python and Pygame are already installed
in the project's `.venv`. Paste these two commands into PowerShell, even if
your terminal starts in `C:\Users\shaga`:

```powershell
Set-Location 'C:\Users\shaga\OneDrive\Desktop\hackthon 2026\CCN_Project'
.\.venv\Scripts\python.exe server.py
```

Use `server.py --local` for keyboard-only play.
Only in `--local` mode do WASD/arrows and R in the game window control the game.
During normal network play, movement and restart come exclusively from the
client, even when the server window has keyboard focus.

To demonstrate client-server play, leave the server running and open a second
PowerShell terminal in this directory:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-client.txt
.\.venv\Scripts\python.exe client.py 127.0.0.1
```

The teammate's client captures WASD or arrow keys through `pynput`. The net
moves in the **Game Server** window. Press R to restart after a miss; Escape
closes the controller. The server stays open for reconnection.
For two computers, run `client.py SERVER_LAN_IP` on the controller PC
(install `requirements-client.txt` there). Both programs default to port 5000.

For a fresh checkout on another computer, install Python 3.13, open PowerShell
in that checkout's directory, and run the following. `python` must refer to that
Python installation (check with `python --version`):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py
```

## Teammate's controller integration

For the presentation, your computer runs only the server and displays the game.
Your teammate's computer runs only their client and captures keyboard input.
Before presenting:

1. Connect both computers to the same network that permits device-to-device connections.
2. Start your server, then run `ipconfig` and share your active adapter's IPv4 address.
3. Your teammate sets their client's destination to that address and TCP port **5000**.
4. Allow the server through Windows Firewall for the network you are using if prompted.
5. Check that the game shows `CONTROLLER: <address>`, then demonstrate movement,
   a catch increasing the score, a miss ending the game, and R restarting it.

The game starts falling balls as soon as the server launches. Press R after the
client connects to begin the demonstration from a fresh game. Your teammate's
client must send `r` or the JSON restart action for remote restart. The server
window ignores movement and restart keys in network mode. Local TCP tests pass; the actual teammate client
and presentation network still need this rehearsal.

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

The teammate's `client.py` sends newline-delimited JSON key states 30 times per
second, including an empty state when keys are released.
The teammate's starter controller also works: the game accepts its raw UTF-8
bytes, with no newline needed:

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
JSON movement expires after one second without an update. Local movement and
restart input are enabled only when launching with `--local` (no network socket).

## GlobalProtect and connection timeouts

When the server is off campus and the controller is at Kent State, the client
must use the server computer's **GlobalProtect-assigned IPv4 address** and TCP
port **5000**. The home Wi-Fi address is for the home network. A VPN address can
change after reconnecting; check it again before presenting.

The server already listens on all IPv4 interfaces by default. Start
`SoccerCatchServer.exe` and keep both its game and console windows open.
Connecting to GlobalProtect alone does not confirm that Kent's network allows
incoming connections from a campus computer to a VPN-connected computer.

On the development server, Windows Firewall was configured to allow the
downloaded `SoccerCatchServer.exe` on **TCP port 5000**, restricted to the active
**GlobalProtect adapter and its VPN IPv4 address**. The two broader app rules
were disabled. The rule applies to that executable's exact location; moving
the executable, changing its name, or reconnecting with a different VPN address
requires checking the rule again. Firewall changes require Windows administrator
approval and are local machine settings: downloading or updating this repository
does not install them.

If a client times out:

1. Confirm the server is open and the client has the current VPN IPv4 address
   and matching port.
2. Check Windows Firewall's inbound rule for the exact executable location,
   TCP port, VPN adapter, and current VPN address. GlobalProtect can be classified
   as a Public network, so a Private-only rule may not apply.
3. Retry from the teammate's computer. A successful connection from the server
   computer to itself confirms that it is listening, but does not verify the
   remote network route.
4. If it still times out, ask Kent IT whether campus clients may connect to
   GlobalProtect-connected student computers on TCP port 5000.

Local game/client tests and the executable smoke check pass. A successful
connection from the teammate's campus computer is still needed to confirm this
presentation setup.

## Verify

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests cover catching, losing, progression, restart, input bounds, actual TCP
starter input, reconnecting, JSON framing, and the included controller sending
key input through TCP to move the game basket and restart after a miss.
A two-computer test on the demo network is still needed before the class demo.

## Standalone Windows executable

`SoccerCatchServer.exe` bundles the server and its Python/Pygame dependencies.
The presentation computer can run this file without installing Python. Build it
on Windows from the repository root:

```powershell
.\.venv\Scripts\python.exe -m ensurepip
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
powershell -NoProfile -ExecutionPolicy Bypass -File '.\Build Server.ps1'
```

The output is `dist/SoccerCatchServer.exe`. Double-click it to launch the game
and TCP server on port 5000. Keep its console open; closing it stops the server.
The console also reports errors such as an occupied port.

The tested executable is included in `dist/SoccerCatchServer.exe` in the
repository. Download the repository ZIP and extract it, or open that file on
GitHub and choose **Download raw file**. Run it locally; the GitHub webpage
itself does not run the server. Other build output is ignored by Git. Rebuild
and retest the executable whenever the server source changes.

## Feature checklist

| Requirement | Implementation / demonstration |
| --- | --- |
| Client-server connection (3 pts) | `client.py` connects by TCP to `ControllerServer` in `network.py`. |
| Client captures and sends keys (3 pts) | Controller reads WASD/arrows and sends held directions at 30 Hz. |
| Server receives client data (3 pts) | Receiver parses TCP messages and shares the current input under a lock. |
| Threads manage GUI and server (2 pts) | `server.py` runs the Pygame/game loop on the main thread; `network.py` runs the receiver on a worker thread. |
| Bucket moves from client input (2 pts) | Server passes received directions to `Game.update()`. |
| Random objects (1 pt) | Soccer balls spawn at random horizontal positions. |
| Falling speed increases (1 pt) | Ball speed increases every 12 seconds of active play. |
| Bucket speed increases (1 pt) | Basket speed increases at the same level changes. |
| Collision detection (1 pt) | A ball crossing the basket rim is caught and removed. |
| First object reaching bottom ends game (1 pt) | First missed ball freezes play and shows the game-over screen. |
| Functional scoreboard (1 pt) | Each catch adds one; the GUI shows the current and final scores. |
| Restart after finishing | R on the client clears score, balls, difficulty, and game-over state. Local R works only with `--local`. |

## Repository authorship

Only the two human teammates should be commit authors. Do not add Codex,
Copilot, or other AI co-author trailers to commits. Each teammate should use
their own Git name/email when committing their work.
