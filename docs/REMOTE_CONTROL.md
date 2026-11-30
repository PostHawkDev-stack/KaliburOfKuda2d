# Driving KaliburOfKuda from another program

PostHawk, a chat bot, a game or a script on the same computer can set off reactions, choose moods, move the
mouth and set dials. This is KaliburOfKuda's own protocol, kept simple on purpose.

## Switching it on

In the control window, under **HOTKEYS AND OTHER PROGRAMS**, switch **Other programs** on. It listens on port
**47821** unless you change **Port**. Only programs on this computer can connect: it listens on `127.0.0.1`,
never on the network, and nothing goes to the internet.

Started with `--connect` (`python start_kalibur.py --connect`, as PostHawk's **Open KaliburOfKuda** button does),
both **Spout2** and **Other programs** come on by themselves, and stay on.

## PostHawk

PostHawk's KaliburOfKuda layer shows the picture KaliburOfKuda sends over Spout2 (as "KaliburOfKuda" unless
you change **Spout2 name**), and drives her through this protocol: the mouth with the AI's voice (`voice`,
30 times a second), `speaking`, `thinking`, `look_x` and `look_y` (dials), and reactions to chat, donations and
raids (`react`; a reaction a rig does not have is skipped). Choose and rig the avatar in KaliburOfKuda itself.

## The protocol

- Connect with TCP to `127.0.0.1`, port 47821.
- Send one command per line: a JSON object with `"do"`, then a newline (`\n`), in UTF-8.
- Each command gets one answer line: `{"ok": true, ...}`, or `{"ok": false, "error": "plain words"}`.
- Keep the connection open for many commands, or connect once per command; both work.
- A line that is not a JSON object with `"do"` gets one answer saying so, and the connection is closed.
- The answer comes once KaliburOfKuda has done the command (within a picture, usually under 35 ms). If it
  cannot do it within 2 seconds (it is busy opening a rig), the answer says so.

## Commands

| Command | What it does | Answer |
|---|---|---|
| `{"do": "hello"}` | Says who it is | `program`, `version`, `commands`, `moods`, `mood`, `rig`, `reactions` |
| `{"do": "status"}` | As hello, plus every dial | also `dials`: `{name: {value, lowest, rest, highest, about}}` |
| `{"do": "react", "name": "happy"}` | A one-off reaction: one of `reactions` (flat-sheet rigs: blink, wink, twitch, curious, happy, flutter) | |
| `{"do": "mood", "name": "shy"}` | Chooses a mood (it fades in); `null` or `"none"` for no mood. Moods: calm, cheerful, shy, curious, sleepy, excited | `mood` |
| `{"do": "talk", "seconds": 3}` | Pretends to talk (as Test talking), 0.1 to 60 seconds | |
| `{"do": "voice", "level": 0.7, "hold": 0.3}` | Opens the mouth as a voice this loud would (0 to 1), for `hold` seconds (0.05 to 5, default 0.3). Send it about 30 times a second while your program speaks: this is how a text-to-speech voice moves the mouth. Add `"vowel": "o"` (one of a, e, i, o, u) and a layered rig's mouth takes that vowel's shape | |
| `{"do": "dial", "name": "look_x", "value": -0.5, "hold": 2}` | Sets a dial for `hold` seconds (0 to 60, default 2). `"mode": "add"` adds on top instead | `value` (the dial now) |
| `{"do": "dial", "name": "look_x", "release": true}` | Lets go of a dial straight away | |
| `{"do": "thinking", "on": true}` | The thinking look on or off (as the control window's Thinking switch) | |

Every dial a program writes **runs out** after its `hold`, so a program that stops or crashes cannot leave
her stuck. A program's writes count more than the control window's, the microphone's and the mouse's.

The dials every rig has:

| Dial | Lowest, rest, highest | What it does |
|---|---|---|
| `look_x` | -1, 0, 1 | where she looks: left to right |
| `look_y` | -1, 0, 1 | where she looks: up to down |
| `voice` | 0, 0, 1 | how loud her voice is: opens the mouth while she speaks |
| `speaking` | 0, 0, 1 | 1 while she speaks: the speaking look, perked-up wings, a small nod |
| `thinking` | 0, 0, 1 | 1 while she thinks: a head tilt, eyes up and aside |
| `liveliness` | 0, 1, 3 | how much she moves: 0 still, 1 as made |
| `vowel_open` | 0, 1, 1 | how open the vowel she says is: 1 as in "a", 0.55 as in "e" and "o", 0.15 as in "i" and "u" |
| `vowel_wide` | -1, 0, 1 | how the vowel shapes her lips: 1 spread (as in "i"), 0 relaxed, -1 rounded (as in "u") |

## Trying it

In a Command Prompt in the KaliburOfKuda folder, with the Python it runs with:

```
python tools\kalibur_remote.py status
python tools\kalibur_remote.py react happy
python tools\kalibur_remote.py mood cheerful
python tools\kalibur_remote.py voice 0.8
python tools\kalibur_remote.py dial look_x -0.6 2
```

## From another Python program

`tools/kalibur_remote.py` holds all a program needs. `send(command)` sends one command, and `Remote` keeps one
connection open for many. In short:

```python
import json, socket

with socket.create_connection(("127.0.0.1", 47821)) as s:
    s.sendall((json.dumps({"do": "react", "name": "happy"}) + "\n").encode("utf-8"))
    answer = json.loads(s.makefile("rb").readline())
```

To move the mouth with a voice your program plays, keep one `Remote` open and send
`{"do": "voice", "level": ...}` about 30 times a second while it plays. Use the loudness of the sound you are
playing, 0 to 1. When the voice stops, the mouth closes by itself once the last `hold` runs out. If your program
knows which vowel it is saying (a text-to-speech voice often can), add `"vowel"` and a layered rig's mouth takes
its shape.
