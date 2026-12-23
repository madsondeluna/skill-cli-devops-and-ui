"""Loading states and state spinners made only of typed characters.

Optional companion to `ui.py`: copy it next to that file when a tool wants a
bar with a shape of its own, or a spinner whose frames say what the tool is
doing. It is pure: no Rich, no terminal access, no I/O. It returns text and a
brightness level per piece, and `ui.py` decides the colours.

Public surface:
    BARS            -> dict   name -> shape function, 24 loading states
    SOBER, PLAYFUL  -> tuple  the two tiers of BARS, see motion.md
    STATES          -> dict   name -> State(verb, interval_ms, frames, ascii)
    bar_cells()               one frame of a bar as [(text, level), ...]
    bar_text()                the same frame as a plain string
    state_frames()            frames of a state spinner, ASCII when asked
    to_ascii()                transliterate a frame for a non UTF-8 terminal

Through the template:
    with ui.progress(style="water") as prog: ...
    with ui.status("Searching the index", state="searching"): ...

The shapes and the frames are adapted from cli-kit by Ben Gordon
(https://github.com/benjilx/cli-kit), MIT License, Copyright (c) 2026 Ben
Gordon. The full notice is in LICENSE-cli-kit.txt and travels with this file.
Changes from the original: three renames (hearts to diamonds with geometric
glyphs, pacman to chomp, pong to rally), snake case state names, the `done`
spinner dropped because the template owns the completion glyph, a fixed cell
count per frame, and an ASCII transliteration.
"""
from __future__ import annotations

import math
from typing import Callable, NamedTuple, Sequence, Union

__all__ = ["ALERT", "BARS", "BRIGHT", "DIM", "PLAYFUL", "SOBER", "STATES", "State",
           "bar_cells", "bar_text", "state_frames", "to_ascii"]

# Brightness levels of a piece. The caller maps them to styles: BRIGHT takes
# the gradient, DIM the border role, ALERT the error role.
BRIGHT, DIM, ALERT = 1, 0, "alert"

Level = Union[int, str]
Cells = list[tuple[str, Level]]
# (progress 0 to 1, width in cells, tick at 30 per second, 0 to 1 after completion)
Shape = Callable[[float, int, int, float], Cells]

BARS: dict[str, Shape] = {}

MIN_WIDTH = 10
DEFAULT_WIDTH = 26

_FULL = "\u2588"
_LEFT = " \u258f\u258e\u258d\u258c\u258b\u258a\u2589"            # eighths of a cell, left aligned
_UP = "\u2581\u2582\u2583\u2584\u2585\u2586\u2587\u2588"         # eighths of a cell, from the bottom
_NOISE = "#%&$?!/<>*+="
_MID, _BULLET, _HLINE = "\u00b7", "\u2022", "\u2500"
_ON, _OFF = "\u25cf", "\u25cb"


def _bar(name: str) -> Callable[[Shape], Shape]:
    def register(fn: Shape) -> Shape:
        BARS[name] = fn
        return fn
    return register


def _round(x: float) -> int:
    return math.floor(x + 0.5)


def _hash(a: float, b: float = 0) -> float:
    # The same input always gives the same number in 0 to 1, so nothing flickers.
    s = math.sin(a * 127.1 + b * 311.7) * 43758.5453
    return s - math.floor(s)


# --- sober: a filled region that grows, nothing to read ---------------------


@_bar("smooth")
def _smooth(p: float, w: int, f: int, h: float) -> Cells:
    n = _round(p * w * 8)
    full, part = n >> 3, n & 7
    return [(_FULL * full + (_LEFT[part] if part else ""), BRIGHT),
            (_MID * (w - full - (1 if part else 0)), DIM)]


@_bar("fade")
def _fade(p: float, w: int, f: int, h: float) -> Cells:
    x, s = p * (w + 3), ""
    for i in range(w):
        d = x - i
        if d >= 4 or p >= 1:
            s += "\u2588"
        elif d >= 3:
            s += "\u2593"
        elif d >= 2:
            s += "\u2592"
        elif d >= 1:
            s += "\u2591"
        else:
            break
    return [(s, BRIGHT), (_MID * (w - len(s)), DIM)]


@_bar("water")
def _water(p: float, w: int, f: int, h: float) -> Cells:
    a, s = 1.7 * min(1, p * 5) * min(1, (1 - p) * 4), ""
    for i in range(w):
        v = (p * 7 + 1 + a * math.sin(i * 0.62 - f * math.pi * 2 / 40)
             + a * 0.5 * math.sin(i * 0.29 + f * math.pi * 2 / 60))
        s += _UP[max(0, min(7, _round(v) - 1))]
    return [(s, BRIGHT)]


@_bar("bricks")
def _bricks(p: float, w: int, f: int, h: float) -> Cells:
    n = w // 2
    q = p * n
    k = min(n, math.floor(q))
    r, start = q - k, 2 * n - 2
    at = _round(start + (2 * k - start) * min(1, r * 1.25) ** 2)
    brick = "\u2588\u258c"
    return [((brick * k + (" " * (at - 2 * k) + brick if k < n else ""))[:w].ljust(w), BRIGHT)]


@_bar("zip")
def _zip(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * w)
    return [("\u256a" * x + ("\u25c6" if x < w else ""), BRIGHT), (":" * (w - x - 1), DIM)]


@_bar("lights")
def _lights(p: float, w: int, f: int, h: float) -> Cells:
    n: int = w // 2
    out: Cells = []
    on = math.floor(p * n + 1e-9)
    for i in range(n):
        out.append((_HLINE, DIM))
        if i < on:
            out.append((_OFF if h > 0 and (i + (f >> 2)) % 3 == 0 else _ON, BRIGHT))
        else:
            out.append((_OFF, DIM))
    return out + [(" " * (w % 2), DIM)]


@_bar("classic")
def _classic(p: float, w: int, f: int, h: float) -> Cells:
    x = _round(p * (w - 2))
    return [("[" + "#" * x, BRIGHT), ("-" * (w - 2 - x), DIM), ("]", BRIGHT)]


@_bar("diamonds")
def _diamonds(p: float, w: int, f: int, h: float) -> Cells:
    n = math.floor(p * (w // 2) + 1e-6)
    return [("\u25c6 " * n, BRIGHT), ("\u25c7 " * (w // 2 - n) + " " * (w % 2), DIM)]


@_bar("barcode")
def _barcode(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * w)
    at = math.floor((h - 0.1) / 0.65 * w) if 0.1 < h < 0.75 else -1
    code = ("\u258c\u258f\u2588\u258c\u258e\u258c\u258f\u2588\u2588\u258c\u258f\u258e\u2588"
            "\u258c\u258c\u258f\u2588\u258e\u258c\u2588\u2588\u258f\u258c\u258e\u2588\u258c")
    return [("\u2502", ALERT) if i == at else (code[i % 26], BRIGHT) if i < x else (_MID, DIM)
            for i in range(w)]


@_bar("battery")
def _battery(p: float, w: int, f: int, h: float) -> Cells:
    cells = (w - 2) // 3
    n = math.floor(p * cells + 1e-6)
    out: Cells = [("[", BRIGHT)]
    for i in range(cells):
        on = i < n or (i == n and (f >> 3) % 2)
        out.append(("\u2588\u2588", BRIGHT) if on else ("\u2591\u2591", DIM))
        if i < cells - 1:
            out.append((" ", DIM))
    return out + [("]\u25aa", BRIGHT), (" " * (w - cells * 3 - 2), DIM)]


@_bar("disco")
def _disco(p: float, w: int, f: int, h: float) -> Cells:
    x, s = _round(p * w), ""
    for i in range(x):
        v = (math.sin(f * math.pi * 2 / 20 + i * 1.9) + math.sin(f * math.pi * 2 / 30 + i * 0.8) + 2) / 4
        s += _UP[min(7, math.floor(v * 8))]
    return [(s, BRIGHT), ("\u2581" * (w - x), DIM)]


@_bar("volume")
def _volume(p: float, w: int, f: int, h: float) -> Cells:
    x = _round(p * w)
    s = "".join(_UP[min(7, math.floor(i / w * 8))] for i in range(w))
    return [(s[:x], BRIGHT), (s[x:], DIM)]


# --- playful: a character, a scene or a sentence ----------------------------


@_bar("snake")
def _snake(p: float, w: int, f: int, h: float) -> Cells:
    x = min(w - 1, math.floor(p * w))
    body = "".join("~" if (i + f // 9) % 2 else "-" for i in range(x))
    return [(body + "@", BRIGHT),
            ("".join(_BULLET if i % 3 == 2 else " " for i in range(x + 1, w)), DIM)]


@_bar("train")
def _train(p: float, w: int, f: int, h: float) -> Cells:
    x = _round(p * w)
    car = "[oo]-" if f // 9 % 2 else "[" + _BULLET * 2 + "]-"
    t = car * (w // 5 + 2) + "[##>"
    return [(t[len(t) - x:], BRIGHT), (_HLINE * (w - x), DIM)]


@_bar("domino")
def _domino(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * (w + 2))
    down = max(0, x - 2)
    lean = min(w, x) - down
    return [("\u2581" * down + "/" * lean, BRIGHT), ("|" * (w - down - lean), DIM)]


@_bar("mow")
def _mow(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * w)
    body = "\\o=o"[max(0, 4 - x):]
    n = x - len(body)
    clip = ("'" if p < 1 and (f >> 2) % 2 else ".") if n > 0 else ""
    return [("." * max(0, n - 1) + clip + ("...." if p >= 1 else body), BRIGHT), ('"' * (w - x), DIM)]


@_bar("fuse")
def _fuse(p: float, w: int, f: int, h: float) -> Cells:
    if p >= 1:
        m = ("*" if h < 0.18 else "* *" if h < 0.34
             else "*  " + _MID + "  *" if h < 0.5 else "*  " + _MID + " boom " + _MID + "  *")
        a = (w - len(m)) // 2
        return [(" " * a + m + " " * (w - a - len(m)), BRIGHT)]
    x = math.floor(p * (w - 1))
    return [(" " * x, BRIGHT), ("*+x+"[(f >> 1) % 4], BRIGHT), (_HLINE * (w - x - 2), DIM), (_ON, BRIGHT)]


@_bar("almost")
def _almost(p: float, w: int, f: int, h: float) -> Cells:
    x = _round(p * w)
    s = "i said i was almost there.".ljust(w)[:x]
    return [(s + _FULL, BRIGHT), (_MID * (w - x - 1), DIM)] if x < w else [(s, BRIGHT)]


@_bar("chomp")
def _chomp(p: float, w: int, f: int, h: float) -> Cells:
    if p >= 1:
        return [("-" * (w - 1), DIM), ("C", BRIGHT)]
    x = min(w - 1, math.floor(p * w))
    return [("-" * x, DIM), ("C" if (f >> 2) % 2 else "c", BRIGHT),
            ("".join(_BULLET if i % 3 == 1 else " " for i in range(x + 1, w)), BRIGHT)]


@_bar("rally")
def _rally(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * (w - 1))
    room = w - 1 - x
    if room < 1:
        return [(_FULL * (w - 1) + "|", BRIGHT)]
    span = max(1, room - 1)
    q = (f * 0.55) % (2 * span)
    b = min(room - 1, _round(q if q < span else 2 * span - q))
    return [(_FULL * x + " " * b + "o" + " " * (room - 1 - b) + "|", BRIGHT)]


@_bar("decode")
def _decode(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * w)
    noise = "".join(_NOISE[math.floor(_hash(i, f >> 1) * 12)] for i in range(x, w))
    return [("worth every second of it..".ljust(w, ".")[:x], BRIGHT), (noise, DIM)]


@_bar("fish")
def _fish(p: float, w: int, f: int, h: float) -> Cells:
    x = _round(p * w)
    body = ("><(((\u00ba>" if (f >> 3) % 2 else ">-(((\u00ba>")[max(0, 7 - x):]
    sea = "".join("~" if (i + (f >> 2)) % 6 < 3 else "-" for i in range(w))
    return [(sea[:x - len(body)], DIM), (body, BRIGHT), (sea[x:], DIM)]


@_bar("bowling")
def _bowling(p: float, w: int, f: int, h: float) -> Cells:
    lane = w - 5
    if p >= 1:
        if h < 0.45:
            return [("_" * lane, DIM),
                    ("\\/i\\/" if h < 0.15 else "_\\_/_" if h < 0.3 else "_____", BRIGHT)]
        a = (w - 9) // 2
        return [("_" * a, DIM), (" strike! ", BRIGHT), ("_" * (w - 9 - a), DIM)]
    x = min(lane - 1, math.floor(p * lane))
    return [("_" * x, DIM), (_ON, BRIGHT), ("_" * (lane - x - 1), DIM), ("iiiii", BRIGHT)]


@_bar("popcorn")
def _popcorn(p: float, w: int, f: int, h: float) -> Cells:
    n = math.floor(p * w + 1e-6)
    rank = {i: r for r, i in enumerate(sorted(range(w), key=lambda i: _hash(i, 4)))}
    return [(".", DIM) if rank[i] >= n
            else ("*" if p < 1 and rank[i] == n - 1 else "O" if _hash(i, 9) > 0.5 else "o", BRIGHT)
            for i in range(w)]


SOBER = ("smooth", "fade", "water", "bricks", "zip", "lights", "classic", "diamonds",
         "barcode", "battery", "disco", "volume")
PLAYFUL = ("snake", "train", "domino", "mow", "fuse", "almost", "chomp", "rally",
           "decode", "fish", "bowling", "popcorn")


# --- state spinners ---------------------------------------------------------


class State(NamedTuple):
    verb: str                 # what the tool says it is doing
    interval: int             # milliseconds per frame
    frames: tuple[str, ...]   # every frame has the same cell count
    ascii: tuple[str, ...] = ()  # explicit fallback; empty means transliterate


def _s(verb: str, interval: int, frames: Sequence[str], ascii: Sequence[str] = ()) -> State:
    return State(verb, interval, tuple(frames), tuple(ascii))


STATES: dict[str, State] = {
    "thinking": _s("Thinking", 200, ["◌", "○", "◎", "◉", "◉", "◎", "○", "◌"]),
    "thinking_deeper": _s("Thinking deeper", 400, ["◐", "◓", "◑", "◒"]),
    "planning": _s("Planning", 100, ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"],
                   ascii=["-", "\\", "|", "/"]),
    "searching": _s("Searching", 100, ["●···", "·●··", "··●·", "···●", "···●", "··●·", "·●··", "●···"]),
    "reading": _s("Reading", 200, ["▬╍╍╍", "╍▬╍╍", "╍╍▬╍", "╍╍╍▬", "╍╍╍╍"]),
    "writing": _s("Writing", 100, ["█   ", "█   ", "▪█  ", "▪█  ", "▪▪█ ", "▪▪█ ", "▪▪▪█", "▪▪▪█",
                                   "▪▪▪ ", "▪▪▪ ", "▪▪▪ ", "▪▪▪ ", "▪▪▪█", "▪▪▪█", "▪▪▪█", "▪▪▪█"]),
    "streaming": _s("Streaming", 100, ["▁▃▅▇", "▃▅▇█", "▅▇█▇", "▇█▇▅", "█▇▅▃", "▇▅▃▁", "▅▃▁▃", "▃▁▃▅"]),
    "reviewing": _s("Reviewing", 200, ["····", "✔···", "✔✔··", "✔✔✘·", "✔✔✘✔", "✔✔✘✔", "✔✔✘✔",
                                       "✔✔✘✔", "✔✔✘✔", "····"]),
    "finding_the_bug": _s("Finding the bug", 100, ["████"] * 3 + ["██··"] * 3 + ["·█··"] * 3 + ["·▐··"] * 11),
    "running_tests": _s("Running tests", 200, ["○○○○", "○○○○", "○●○○", "○●○●", "●●○●", "●●●●", "●●●●", "●●●●"]),
    "compiling": _s("Compiling", 100, ["▌  ▐", "▌  ▐", "▌  ▐", "▐  ▌", " ▌▐ ", " ▐▌ ", " ▐▌ ", " ▐▌ "]),
    "installing": _s("Installing", 100, ["▁▁▁▁", "▔▁▁▁", "▀▁▁▁", "▄▁▁▁", "▄▔▁▁", "▄▀▁▁", "▄▄▁▁", "▄▄▔▁",
                                         "▄▄▀▁", "▄▄▄▁", "▄▄▄▔", "▄▄▄▀", "▄▄▄▄", "▄▄▄▄", "▄▄▄▄", "▄▄▄▄"]),
    "deploying": _s("Deploying", 100, ["▁▁▁", "▁▁▁", "▂▁▁", "▃▁▁", "▄▁▁", "▅▂▁", "▆▃▁", "▇▄▁", "█▅▂", "▀▆▃",
                                       "▔▇▄", " █▅", "▁▀▆", "▁▔▇", "▁ █", "▁▁▀", "▁▁▔", "▁▁ ", "▁▁▁", "▁▁▁"]),
    "spinning_up": _s("Spinning up", 100, ["|", "/", "-", "\\"]),
    "connecting": _s("Connecting", 100, ["●──○", "○•─○", "○─•○", "○──●", "○──●", "○─•○", "○•─○", "●──○"]),
    "retrying": _s("Retrying", 100, ["●··▕"] * 6 + ["·●·▕", "··●▕", "··●▐", "··●▐"] + ["··●▕"] * 6),
    "rate_limited": _s("Rate limited", 500, ["◷", "◶", "◵", "◴"]),
    "waiting_for_you": _s("Waiting for you", 500, ["◉", "○"]),
    "handing_off": _s("Handing off", 100, ["◉···", "◉···", "◉···", "◉›··", "◉·›·", "◉··›", "◉··●", "◉›·●",
                                           "◉·›●", "◉·●●", "◉›●●"] + ["◉●●●"] * 9),
    "compacting": _s("Compacting", 100, ["░░░░"] * 5 + ["▒░░ ", "▒░░ ", "▒▒  ", "▒▒  ", "▓░  ", "▓░  "]
                     + ["█   "] * 9),
    "undoing": _s("Undoing", 100, ["···◀", "··◀◀", "·◀◀·", "◀◀··", "◀···"]),
    "random_selection": _s("Random selection", 100, (
        ["○○○●", "○○●○", "○●○○", "○○●○", "○○○●", "○○●○", "●○○○", "○●○○", "○○○●", "○○○●", "○●○○", "○●○○",
         "○○○●", "○○○●", "○○●○", "○○●○", "●○○○", "●○○○", "●○○○", "○●○○", "○●○○", "○●○○"]
        + ["○○●○"] * 6 + ["··●·"] * 12
        + ["●○○○", "○○●○", "○○○●", "○○●○", "○●○○", "●○○○", "○○○●", "○●○○", "○○●○", "○○●○", "○●○○", "○●○○",
           "●○○○", "●○○○", "○●○○", "○●○○", "●○○○", "●○○○", "●○○○", "○○●○", "○○●○", "○○●○"]
        + ["●○○○"] * 6 + ["●···"] * 12)),
}


# --- ASCII fallback ---------------------------------------------------------

_ASCII = {
    # blocks and shades
    "█": "#", "▓": "#", "▒": "=", "░": "-",
    "▏": "|", "▎": "|", "▍": "|", "▌": "|", "▐": "|", "▕": "|", "▋": "#", "▊": "#", "▉": "#",
    "▁": "_", "▂": "_", "▃": ".", "▄": "-", "▅": "=", "▆": "=", "▇": "#",
    "▔": "'", "▀": '"', "▪": "=", "▬": "=", "╍": "-",
    # dots and circles
    "·": ".", "•": ".", "●": "O", "○": "o", "◉": "O", "◎": "o", "◌": ".",
    "◐": "(", "◓": "^", "◑": ")", "◒": "v", "◷": "/", "◶": "-", "◵": "\\", "◴": "|",
    # lines, pointers, marks
    "─": "-", "│": "|", "╪": "+", "◆": "*", "◇": ".", "◀": "<", "›": ">", "✔": "+", "✘": "x", "º": "o",
}


def to_ascii(text: str) -> str:
    """Transliterate one frame, one cell for one cell, for a non UTF-8 terminal."""
    return "".join(ch if ord(ch) < 128 else _ASCII.get(ch, "?") for ch in text)


def state_frames(name: str, unicode: bool = True) -> tuple[str, ...]:
    """Frames of a state spinner; the ASCII set when `unicode` is false."""
    state = _lookup(name, STATES, "state spinner")
    if unicode:
        return state.frames
    return state.ascii or tuple(to_ascii(frame) for frame in state.frames)


# --- rendering a bar --------------------------------------------------------


def _lookup(name: str, table: dict, what: str):
    try:
        return table[name]
    except KeyError:
        raise ValueError(f"no {what} named {name!r}; valid names: {', '.join(table)}") from None


def _fit(cells: Cells, width: int) -> Cells:
    """Force a frame to exactly `width` cells, so the columns after it never move."""
    out: Cells = []
    room = width
    for text, level in cells:
        if room <= 0:
            break
        text = text[:room]
        if text:
            out.append((text, level))
            room -= len(text)
    if room > 0:
        out.append((" " * room, DIM))
    return out


def bar_cells(name: str, progress: float, width: int = DEFAULT_WIDTH, tick: int = 0,
              after: float = 0.0, unicode: bool = True) -> Cells:
    """One frame of a bar as [(text, level), ...], exactly `width` cells wide.

    `progress` is 0 to 1. `tick` advances 30 times a second and drives the
    motion inside a frame; pass a constant for a still. `after` runs 0 to 1
    once the work is done, for the shapes that have an ending (lights, fuse,
    barcode, bowling). Width is raised to MIN_WIDTH; the two sentence bars
    (`almost`, `decode`) read best at 26.
    """
    shape = _lookup(name, BARS, "bar style")
    width = max(MIN_WIDTH, int(width))
    progress = max(0.0, min(1.0, float(progress)))
    after = max(0.0, min(1.0, float(after)))
    cells = _fit(shape(progress, width, int(tick), after), width)
    if not unicode:
        cells = [(to_ascii(text), level) for text, level in cells]
    return cells


def bar_text(name: str, progress: float, width: int = DEFAULT_WIDTH, tick: int = 0,
             after: float = 0.0, unicode: bool = True) -> str:
    """The same frame as a plain string, for a log line or a test."""
    return "".join(text for text, _ in bar_cells(name, progress, width, tick, after, unicode))
