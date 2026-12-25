"""Loading states and state spinners made only of typed characters.

Optional companion to `ui.py`: copy it next to that file when a tool wants a
bar with a shape of its own, or a spinner whose frames say what the tool is
doing. It is pure: no Rich, no terminal access, no I/O. It returns text and a
brightness level per piece, and `ui.py` decides the colours.

Public surface:
    BARS            -> dict   name -> shape function, 46 loading states
    SOBER, RAMPS, PLAYFUL, ZOO -> tuple  the four tiers of BARS, see motion.md
    RAMP_CHARS      -> dict   name -> the string tqdm takes as `ascii=`
    STATES          -> dict   name -> State(verb, interval_ms, frames, ascii)
    TOYS            -> dict   name -> two-line loading state, 22 cells by 2
    EFFECTS         -> tuple  the 12 ways to print one line
    bar_cells()               one frame of a bar as [(text, level), ...]
    bar_text()                the same frame as a plain string
    state_frames()            frames of a state spinner, ASCII when asked
    toy_rows()                one frame of a two-line state as two rows of cells
    effect_cells()            one line at a moment of its effect, as cells
    effect_seconds()          how long an effect takes on a text
    to_ascii()                transliterate a frame for a non UTF-8 terminal

Through the template:
    with ui.progress(style="water") as prog: ...
    with ui.status("Searching the index", state="searching"): ...
    ui.reveal("Index ready", effect="decode")

The shapes and the frames are adapted from cli-kit by Ben Gordon
(https://github.com/benjilx/cli-kit), MIT License, Copyright (c) 2026 Ben
Gordon. The full notice is in LICENSE-cli-kit.txt and travels with this file.
Changes from the original: four renames (hearts to diamonds with geometric
glyphs, pacman to chomp, pong to rally, the stars ramp to sparks with four
pointed marks), snake case state names, the `done` spinner dropped because the
template owns the completion glyph, a fixed cell count per frame, named colours
replaced by status levels, and an ASCII transliteration.
"""
from __future__ import annotations

import math
from typing import Callable, NamedTuple, Sequence, Union

__all__ = ["ALERT", "BARS", "BRIGHT", "DIM", "EFFECTS", "INFO", "INVERSE", "OK", "PLAYFUL",
           "RAMPS", "RAMP_CHARS", "SOBER", "STATES", "State", "TOYS", "TOY_WIDTH", "WARN", "ZOO",
           "bar_cells", "bar_text", "effect_cells", "effect_seconds", "state_frames", "to_ascii",
           "toy_rows"]

# Levels of a piece. The caller maps them to styles: BRIGHT takes the
# gradient, DIM the border role, and the four named ones the status roles
# (ALERT is `err`). A shape never names a colour, so it follows the palette.
BRIGHT, DIM, ALERT = 1, 0, "alert"
OK, WARN, INFO = "ok", "warn", "info"
INVERSE = "inverse"  # text effects only: the terminal's own reverse video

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


# --- ramps: plain strings, the rule tqdm uses for `ascii=` --------------------

# The first character is empty, the last one is full, and the ones between are
# the steps of the leading edge. Each string can be handed to tqdm as it is:
# tqdm(items, ascii=RAMP_CHARS["pies"]).
RAMP_CHARS: dict[str, str] = {
    "eighths": " \u258f\u258e\u258d\u258c\u258b\u258a\u2589\u2588",
    "arrow": " >=",
    "pies": "\u25cb\u25d4\u25d1\u25d5\u25cf",
    "shade": " \u2591\u2592\u2593\u2588",
    "tiles": "\u25b1\u25b0",
    "bubbles": " .oO@",
    "braille": " \u2801\u2803\u2807\u2847\u28c7\u28e7\u28f7\u28ff",
    "lines": "-=\u2261",
    "sparks": "\u2727\u2726",
    "rise": " \u2581\u2582\u2583\u2584\u2585\u2586\u2587\u2588",
    "dots": "\u00b7\u2022\u25cf",
    "sticks": "_/|",
}


def _ramp(chars: str) -> Shape:
    def shape(p: float, w: int, f: int, h: float) -> Cells:
        # Bar.__format__ in tqdm/std.py, cell for cell.
        ns = len(chars) - 1
        full, part = divmod(int(p * w * ns), ns)
        if full >= w:
            return [(chars[ns] * w, BRIGHT)]
        return [(chars[ns] * full + (chars[part] if part else ""), BRIGHT),
                (chars[0] * (w - full - (1 if part else 0)), DIM)]
    return shape


for _name, _chars in RAMP_CHARS.items():
    BARS[_name] = _ramp(_chars)


# --- zoo: ten animals, one line each -----------------------------------------


def _join(cells: list[tuple[str, Level]]) -> Cells:
    """Join single characters back into pieces."""
    out: list[list] = []
    for ch, tone in cells:
        if out and out[-1][1] == tone:
            out[-1][0] += ch
        else:
            out.append([ch, tone])
    return [(text, tone) for text, tone in out]


@_bar("bunny")
def _bunny(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * (w - 5))

    def row(a: int, b: int, on: int) -> tuple[str, Level]:
        return ("".join(("." if on else "v") if i % 3 == 1 and i != x - 1 and i != x + 5 else " "
                        for i in range(a, b)), on)
    body = ("(^.^)" if h > 0.4 else "(\\_/)") if p >= 1 else "(|_|)" if x % 3 else "(\\_/)"
    return [row(0, x, BRIGHT), (body, BRIGHT), row(x + 5, w, DIM)]


@_bar("worm")
def _worm(p: float, w: int, f: int, h: float) -> Cells:
    k = math.floor(p * 2 * ((w - 5) // 2) + 1e-9)
    x = w - 5 if p >= 1 else 2 * (k >> 1)
    if k & 1:
        return [("_" * (x + 2), BRIGHT), ("/\\o", OK), (_MID * (w - x - 5), DIM)]
    return [("_" * x, BRIGHT), ("----o", OK), (_MID * (w - x - 5), DIM)]


@_bar("frog")
def _frog(p: float, w: int, f: int, h: float) -> Cells:
    n = (w - 2) // 6
    s = p * n
    k = min(n, math.floor(s + 1e-9))
    q = s - k if k < n else 0
    air = 1 + min(4, math.floor((q - 0.6) / 0.4 * 5)) if q > 0.6 else 0
    arc = "." + _MID + "'" + _MID + "."
    cells: list[tuple[str, Level]] = []
    for i in range(w):
        j = (i - 1) // 6
        d = i - 1 - 6 * j
        if i < 1 or j > n or (j == n and d):
            cells.append((" ", DIM))
        elif not d:
            cells.append(("@", OK) if j == k and not air else ("o", BRIGHT if j <= k else DIM))
        elif j < k:
            cells.append((arc[d - 1], BRIGHT))
        elif j == k and air:
            cells.append(("@", OK) if d == air else (arc[d - 1], BRIGHT) if d < air else (" ", DIM))
        else:
            cells.append((" ", DIM))
    return _join(cells)


@_bar("lizard")
def _lizard(p: float, w: int, f: int, h: float) -> Cells:
    reach = w - 6
    n = math.floor(p * reach) if p < 1 else math.floor(reach * (1 - h) + 1e-9)
    body: tuple[str, Level] = ("@=(o>", INFO if p < 1 / 3 else WARN if p < 2 / 3 else OK)
    if p >= 1 and h >= 1:
        return [body, (" " * (w - 5), DIM)]
    if p < 1:
        return [body, (_HLINE * n, ALERT), (" " * (reach - n), DIM), ("*" if (f >> 2) % 2 else "+", BRIGHT)]
    return [body, (_HLINE * n + "*", ALERT), (" " * (reach - n), DIM)]


@_bar("spider")
def _spider(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * (w - 1))
    return [(_HLINE * x, BRIGHT), ("\u0416" if p < 1 and (f >> 3) % 2 else "\u0436", BRIGHT),
            (_MID * (w - 1 - x), DIM)]


@_bar("ducks")
def _ducks(p: float, w: int, f: int, h: float) -> Cells:
    s = p * 5
    n = min(5, math.floor(s + 1e-9))
    cells: list[tuple[str, Level]] = [("~" if (i + (f >> 3)) % 4 < 2 else "-", DIM) for i in range(w)]

    def put(at: int, text: str, tone: Level) -> None:
        for i, ch in enumerate(text):
            if 0 <= at + i < w:
                cells[at + i] = (ch, tone)
    put(w - 5, "_(o)>", BRIGHT)
    for k in range(5):
        slot = w - 5 - 4 * (k + 1)
        if k < n:
            put(slot, "_o>", WARN)
        elif k == n:
            put(math.floor((s - n) * (slot + 3)) - 3, "_o>", WARN)
    return _join(cells)


@_bar("snail")
def _snail(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * (w - 3))
    body = "_@ " if p >= 1 and h > 0.5 else '_@"' if (f >> 4) % 4 else "_@'"
    return [("_" * x, BRIGHT), (body, BRIGHT), ("_" * (w - 3 - x), DIM)]


@_bar("bat")
def _bat(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * (w - 9))

    def sky(a: int, b: int, tone: int) -> tuple[str, Level]:
        return ("".join(("*" if tone else ".") if _hash(i, 3) > 0.62 else " " for i in range(a, b)), tone)
    body = "\\/^-.-^\\/" if p >= 1 and h > 0.4 else "\\/^._.^\\/" if (f >> 2) % 2 else "/\\^._.^/\\"
    return [sky(0, x, BRIGHT), (body, BRIGHT), sky(x + 9, w, DIM)]


@_bar("mouse")
def _mouse(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * (w - 10))
    bite = 0 if p < 1 else min(4, math.floor(h * 5 + 1e-9))
    crumbs = "".join("." if i % 2 else " " for i in range(x + 6, w - 4))
    return [(" " * (x + bite), DIM), ("~(_)\u00b0>", BRIGHT), (crumbs, DIM), ("[o\u00b0]"[bite:], WARN)]


@_bar("crab")
def _crab(p: float, w: int, f: int, h: float) -> Cells:
    x = math.floor(p * (w - 7))
    if p >= 1:
        body = "\\(;,;)/" if (f >> 2) % 2 and h < 1 else "V(;,;)V"
    else:
        body = "v(;,;)v" if (f >> 3) % 2 else "V(;,;)V"
    return [("." * x, BRIGHT), (body, ALERT), ("." * (w - 7 - x), DIM)]


SOBER = ("smooth", "fade", "water", "bricks", "zip", "lights", "classic", "diamonds",
         "barcode", "battery", "disco", "volume")
PLAYFUL = ("snake", "train", "domino", "mow", "fuse", "almost", "chomp", "rally",
           "decode", "fish", "bowling", "popcorn")
RAMPS = tuple(RAMP_CHARS)
ZOO = ("bunny", "worm", "frog", "lizard", "spider", "ducks", "snail", "bat", "mouse", "crab")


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
    # ramps and animals
    "◔": "o", "◕": "O", "▱": "-", "▰": "#", "≡": "#", "✧": ".", "✦": "*", "Ж": "X", "ж": "x", "°": "o",
}


def _ascii_cell(ch: str) -> str:
    o = ord(ch)
    if o < 128:
        return ch
    if 0x2800 <= o <= 0x28FF:  # braille: by how many of its eight dots are set
        dots = bin(o - 0x2800).count("1")
        return " " if not dots else "." if dots < 3 else ":" if dots < 6 else "#"
    return _ASCII.get(ch, "?")


def to_ascii(text: str) -> str:
    """Transliterate one frame, one cell for one cell, for a non UTF-8 terminal."""
    return "".join(_ascii_cell(ch) for ch in text)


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


# --- toys: ten loading states that are two lines tall -------------------------

# Every toy sets dots on a strip 44 dots wide and 8 tall, which is 22 cells by
# 2 rows of braille. A dot has a level, and a cell shows one level, as in a
# real terminal: the status levels win over bright, and bright over dim.
TOYS: dict[str, Callable[["_Strip", float, int, float], None]] = {}
TOY_WIDTH = 22

_TONES: tuple[Level, ...] = (BRIGHT, DIM, ALERT, WARN, OK, INFO)
_T_BRIGHT, _T_DIM, _T_ALERT, _T_WARN, _T_OK, _T_INFO = range(6)
_BIT = ((1, 2, 4, 64), (8, 16, 32, 128))
_TAU = math.pi * 2
_FIVE = (6, 14, 22, 30, 38)
_DEER = (".....#.#.", "......#..", "......##.", "#.....#..", ".######..", ".######..")
_LEGS = ((".#....#..", ".#....#.."), (".#....#..", "#......#."), (".#....#..", "..#..#..."))
_SLEIGH = ("##...........", ".##..........", ".##.......##.", ".###.....##..", ".##########..",
           "..########...", "...#....#...#", ".###########.")
_TRAIN = ("...........................####....#.", "...........................####....#.",
          "...........................####....#.", "#######..#######..#######..####.#####",
          "#######..#######..#######..##########", "#####################################",
          "##...##..##...##..##...##...##.##.##.")
# The candy cane, one cell at a time from the straight end to the tip of the hook: (cell, dots).
_CANE = tuple((at, 246) for at in range(23, 42)) + ((42, 126), (43, 15), (21, 198), (20, 183), (19, 126), (18, 240))


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def _ease(x: float) -> float:
    x = _clamp(x)
    return x * x * (3 - 2 * x)


class _Strip:
    def __init__(self) -> None:
        self.b = [[0] * 44 for _ in range(6)]

    def set(self, tone: int, x: float, y: float) -> None:
        x, y = _round(x), _round(y)
        if 0 <= x < 44 and 0 <= y < 8:
            self.b[tone][(y >> 2) * 22 + (x >> 1)] |= _BIT[x & 1][y & 3]

    def line(self, tone: int, x0: float, y0: float, x1: float, y1: float) -> None:
        n = max(1, math.ceil(max(abs(x1 - x0), abs(y1 - y0))))
        for i in range(n + 1):
            self.set(tone, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)

    def fill(self, tone: int, cx: float, cy: float, r: float) -> None:
        for y in range(math.floor(cy - r), math.ceil(cy + r) + 1):
            for x in range(math.floor(cx - r), math.ceil(cx + r) + 1):
                if (x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r + 0.3:
                    self.set(tone, x, y)

    def art(self, tone: int, x: int, rows: Sequence[str]) -> None:
        for y, s in enumerate(rows):
            for i, ch in enumerate(s):
                if ch == "#":
                    self.set(tone, x + i, y)


def _toy(name: str) -> Callable:
    def register(fn: Callable) -> Callable:
        TOYS[name] = fn
        return fn
    return register


@_toy("jinglebells")
def _jinglebells(c: _Strip, p: float, f: int, h: float) -> None:
    th = 0.7 * (1 - _ease(h)) * math.sin(f / 30 * _TAU / 1.2)
    c.line(_T_DIM, 10, 0, 34, 0)
    for i, x in enumerate((14, 18, 22, 26, 30)):
        a = th if (i == 0 and th < 0) or (i == 4 and th > 0) else 0
        bx, by = x + 5.5 * math.sin(a), 5.5 * math.cos(a)
        c.line(_T_DIM, x, 1, bx, by - 2)
        c.fill(_T_BRIGHT, bx, by, 1.5)


@_toy("sleigh")
def _sleigh(c: _Strip, p: float, f: int, h: float) -> None:
    x = _round(31 * _ease(p))
    for i in range(0, x, 2):
        c.set(_T_DIM, i, 7)
    c.art(_T_BRIGHT, x, _SLEIGH)


@_toy("toytrain")
def _toytrain(c: _Strip, p: float, f: int, h: float) -> None:
    x = _round(-27 + 34 * p)
    for i in range(0, 44, 2):
        if i < x - 1 or i > x + 37:
            c.set(_T_DIM, i, 7)
    c.art(_T_BRIGHT, x, _TRAIN)
    for k in range(3):
        px = x + 24 - 7 * k - int(f // 5) % 7
        if k >= 3 * h and px >= 0:
            c.set(_T_BRIGHT, px, 0)
            if k < 2:
                c.set(_T_BRIGHT, px + 1, 0)


@_toy("trees")
def _trees(c: _Strip, p: float, f: int, h: float) -> None:
    for k, cx in enumerate(_FIVE):
        q = _clamp(p * 5 - k)
        if not q:
            for dx in (-3, -1, 1, 3):
                c.set(_T_DIM, cx + dx, 7)
            continue
        n = max(1, _round(q * 7))
        for j, w in enumerate((1, 3, 5, 3, 5, 7, 1)):
            if j >= 7 - n:
                for x in range(w):
                    c.set(_T_BRIGHT, cx - (w >> 1) + x, j + 1)
        if q >= 1:
            c.set(_T_BRIGHT, cx, 0)


@_toy("candycane")
def _candycane(c: _Strip, p: float, f: int, h: float) -> None:
    n, turn = _round(p * len(_CANE)), f // 10 if p < 1 else 0
    for i, (at, dots) in enumerate(_CANE):
        c.b[_T_DIM if i >= n else _T_ALERT if (i + turn) % 2 else _T_BRIGHT][at] |= dots


@_toy("snowfall")
def _snowfall(c: _Strip, p: float, f: int, h: float) -> None:
    t, w = f / 30, _round(p * 44)

    def top(x: int) -> int:
        return 8 - min(_round(3.6 + 1.3 * math.sin(x * 0.45) + 0.5 * math.sin(x * 1.3 + 1)), w - x)

    for x in range(w):
        for y in range(top(x), 8):
            c.set(_T_BRIGHT, x, y)
    for i in range(16):
        x = (i * 7 + 3) % 44 + _round(math.sin(t * 1.3 + i))
        y = math.floor((t * (3 + i % 3) + i * 2.7) % 10) - 1
        if y < 9 * h - 1 or x < 0 or x > 43 or (x < w and y >= top(x) - 1):
            continue
        c.set(_T_BRIGHT, x, y)


@_toy("slinky")
def _slinky(c: _Strip, p: float, f: int, h: float) -> None:
    r = 1 - _ease(h)
    for i in range(601):
        s = i / 600
        c.set(_T_BRIGHT, 1.5 + s * 41 + 2.4 * r * math.sin(_TAU * (s * 2.5 - f / 30 / 1.2)) * math.sin(math.pi * s),
              3.5 + 3.4 * math.sin(_TAU * 10 * s))


@_toy("reindeer")
def _reindeer(c: _Strip, p: float, f: int, h: float) -> None:
    for k in range(4):
        back = max(0, (k + 1) / 4 - p) * 136
        x = _round(34 - 11 * k - back)
        if x < -8:
            continue
        c.art(_T_BRIGHT, x, _DEER + _LEGS[1 + (math.floor(back / 3) & 1) if back > 0 else 0])
        c.set(_T_ALERT if k == 0 and back <= 0 else _T_BRIGHT, x + 8, 2)


@_toy("fidget")
def _fidget(c: _Strip, p: float, f: int, h: float) -> None:
    a0 = -math.pi / 2 - 40.5 + (81 * (p - p * p / 2) if p < 1 else 40.5)
    for i, cx in enumerate(_FIVE):
        for k in range(3):
            a = (-1 if i % 2 else 1) * a0 + k * _TAU / 3
            c.fill(_T_BRIGHT, cx + 2.9 * math.cos(a), 3.5 + 2.9 * math.sin(a), 0.8)
        c.set(_T_BRIGHT, cx, 3)
        c.set(_T_BRIGHT, cx, 4)


@_toy("presents")
def _presents(c: _Strip, p: float, f: int, h: float) -> None:
    for k, cx in enumerate(_FIVE):
        q = _clamp(p * 5 - k)
        if not q:
            for dx in (-3, -1, 1, 3):
                c.set(_T_DIM, cx + dx, 7)
            continue
        off = -_round(max(0, 1 - q / 0.7) * 5)
        for x in range(-3, 4):
            c.set(_T_BRIGHT, cx + x, 3 + off)
            if x:
                for y in range(4, 8):
                    c.set(_T_BRIGHT, cx + x, y + off)
        if q >= 1:
            c.set(_T_BRIGHT, cx - 1, 1)
            c.set(_T_BRIGHT, cx + 1, 1)
            c.set(_T_BRIGHT, cx, 2)


def toy_rows(name: str, progress: float, tick: int = 0, after: float = 0.0,
             unicode: bool = True) -> list[Cells]:
    """One frame of a two-line loading state: two rows, each TOY_WIDTH cells.

    Same arguments as `bar_cells`, with a fixed width of 22. Print the two
    rows, then move the cursor up one line before the next frame, or hand
    them to a live region. The ASCII fallback keeps the outline only.
    """
    draw = _lookup(name, TOYS, "two-line loading state")
    strip = _Strip()
    draw(strip, _clamp(float(progress)), int(tick), _clamp(float(after)))
    rows: list[Cells] = []
    for row in (0, 1):
        cells: list[tuple[str, Level]] = []
        for i in range(TOY_WIDTH):
            at, dots, tone = row * TOY_WIDTH + i, 0, BRIGHT
            for layer in (_T_ALERT, _T_WARN, _T_OK, _T_INFO):
                if not dots and strip.b[layer][at]:
                    dots, tone = strip.b[layer][at], _TONES[layer]
            if not dots:
                dots = strip.b[_T_BRIGHT][at] | strip.b[_T_DIM][at]
                tone = BRIGHT if strip.b[_T_BRIGHT][at] or not dots else DIM
            ch = chr(0x2800 + dots) if dots else " "
            cells.append((ch if unicode else _ascii_cell(ch), tone))
        rows.append(_join(cells))
    return rows


# --- text effects: twelve ways to print one line ------------------------------

# Every effect uses whole characters in whole cells. A tone is BRIGHT for the
# plain text, a number between 0 and 1 for a grey that far from the background,
# INVERSE for reverse video, or ALERT and INFO for the two colours of `glitch`.
Tone = Union[float, str]
_DROPS = ("'", _MID, ".", "_")
_ABC = "abcdefghijklmnopqrstuvwxyz"


def _flap(ch: str, left: int) -> str:
    """A split-flap board: the letter this cell shows with `left` flips to go."""
    low = ch.lower()
    a = _ABC.find(low) if len(low) == 1 else -1
    if a >= 0:
        c = _ABC[(a - left) % 26]
        return c if ch == low else c.upper()
    n = "0123456789".find(ch)
    return "0123456789"[(n - left) % 10] if n >= 0 else ch


_EFFECT_SECONDS: dict[str, Callable[[int], float]] = {
    "typewriter": lambda n: n * 0.125, "flip": lambda n: 0.5 + n * 0.08, "decode": lambda n: 0.3 + n * 0.1,
    "slide": lambda n: 0.9, "unfold": lambda n: 0.9, "squeeze": lambda n: 1.1, "wave": lambda n: 1.5,
    "fade": lambda n: 0.6 + n * 0.07, "highlight": lambda n: 1.25, "shuffle": lambda n: 0.25 + n * 0.08,
    "glitch": lambda n: 1.3, "rain": lambda n: 1.25,
}
EFFECTS = tuple(_EFFECT_SECONDS)


def effect_seconds(name: str, text: str) -> float:
    """How long the effect takes on this text, in seconds."""
    return _lookup(name, _EFFECT_SECONDS, "text effect")(len(text))


def effect_cells(name: str, text: str, seconds: float, tick: int | None = None,
                 unicode: bool = True) -> list[tuple[str, Tone]]:
    """The line at `seconds` into the effect, as [(text, tone), ...].

    Once the effect has finished the result is the plain text in one piece.
    `tick` advances 30 times a second and drives the noise; it follows
    `seconds` when left out, so the same moment always gives the same line.
    """
    total = effect_seconds(name, text)
    m = list(text)
    if seconds >= total or not m:
        return [(text, BRIGHT)] if text else []
    s, n_all = max(0.0, float(seconds)), len(m)
    f = math.floor(s * 30 + 1e-6) if tick is None else int(tick)
    out: dict[int, tuple[str, Tone]] = {}

    def put(c: int, chars: Sequence[str], tone: Tone = BRIGHT) -> None:
        for i, ch in enumerate(chars):
            if c + i >= 0:
                out[c + i] = (ch, tone)

    if name == "typewriter":
        n = min(n_all, math.floor(s / (n_all * 0.125) * (n_all + 1)))
        put(0, m[:n])
        if n < n_all or (f >> 4) % 2 == 0:
            put(n, [_FULL])
    elif name == "flip":
        for i, ch in enumerate(m):
            if ch == " ":
                continue
            left = math.ceil((0.5 + i * 0.08 - s) * 15)
            out[i] = (ch, BRIGHT) if left <= 0 else (_flap(ch, left), 0.6)
    elif name == "decode":
        for i, ch in enumerate(m):
            if s > 0.25 + i * 0.1:
                out[i] = (ch, BRIGHT)
            elif ch != " ":
                out[i] = (_NOISE[math.floor(_hash(i, f >> 1) * 12)], 0.5)
    elif name == "slide":
        u = 1 - _clamp(s / 0.9)
        x = _round(14 * u * u * u)
        put(x, m)
        if x:
            put(0, [_MID] * x, 0.3)
    elif name == "unfold":
        half = n_all / 2
        n = min(math.ceil(half), math.ceil(_clamp(s / 0.9) * half))
        mid = math.floor(half)
        a, b = max(0, mid - n), min(n_all, mid + n)
        put(a, m[a:b])
        if a >= 1:
            put(a - 1, ["["], 0.55)
        if b < n_all:
            put(b, ["]"], 0.55)
    elif name == "squeeze":
        g = 1 - _ease(s / 1.1)
        for i, ch in enumerate(m):
            put(i + _round(i * g), [ch])
    elif name == "wave":
        x = -2 + (s % 1.5) * (n_all + 1)
        for i, ch in enumerate(m):
            out[i] = (ch.upper(), BRIGHT) if abs(i - x) < 1.6 else (ch, 0.72)
    elif name == "fade":
        for i, ch in enumerate(m):
            v = _clamp((s - i * 0.07) / 0.6)
            if v > 0.04:
                out[i] = (ch, BRIGHT if v > 0.8 else math.ceil(v * 5) / 5)
    elif name == "highlight":
        n, a = math.floor(_clamp(s / 0.5) * n_all), math.floor(_clamp((s - 0.75) / 0.5) * n_all)
        put(0, m[:a])
        if n > a:
            put(a, m[a:n], INVERSE)
    elif name == "shuffle":
        # The letters start in a mixed-up order that is the same every time, then go home one by one.
        now = sorted(range(n_all), key=lambda i: _hash(i, 7))
        n = min(n_all, max(0, math.floor((s - 0.2) / 0.08)))
        for k in range(n):
            j = now.index(k)
            now[j], now[k] = now[k], k
        for i, src in enumerate(now):
            if m[src] != " ":
                out[i] = (m[src], BRIGHT if i < n else 0.6)
    elif name == "glitch":
        for i, ch in enumerate(m):
            v = _hash(i, f >> 1)
            if ch != " " and v > 0.72:
                out[i] = (_NOISE[math.floor(_hash(i + 40, f >> 1) * 12)], ALERT if v > 0.86 else INFO)
            else:
                out[i] = (ch, BRIGHT)
    elif name == "rain":
        for i, ch in enumerate(m):
            if ch == " ":
                continue
            k = math.floor((s - _hash(i, 5) * 0.8) / 0.1)
            if k >= 0:
                out[i] = (_DROPS[k], 0.7) if k < 4 else (ch, BRIGHT)
    if not out:
        return []
    cells = [out.get(i, (" ", BRIGHT)) for i in range(max(out) + 1)]
    while cells and cells[-1][0] == " ":
        cells.pop()
    if not unicode:
        cells = [(_ascii_cell(ch), tone) for ch, tone in cells]
    return _join(cells)  # type: ignore[arg-type, return-value]
