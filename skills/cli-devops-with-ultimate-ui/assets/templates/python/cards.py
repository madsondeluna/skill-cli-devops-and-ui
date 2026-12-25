"""Pictures made of typed characters: lists, checklists, agent cards, meters.

Optional companion to `ui.py`, next to `loaders.py`. Every function here is a
picture: it takes the state and returns rows of `(text, role)` pieces. It is
pure: no Rich, no terminal access, no keyboard, no I/O. The caller owns the
loop and the keys; `ui.picture(rows)` turns the rows into one Rich renderable
in the active palette.

Public surface:
    pick_rows()      a list to choose from, with a filter line
    steps_rows()     commands as a checklist, with a time for each step
    allow_rows()     a permission card: who wants to do what, three choices
    ask_rows()       a question card: choices and a row to type in
    meter_rows()     a usage meter in big digits, percent of a plan or dollars
    compact_rows()   a session pressed into one line while the context bar drops
    waves_rows()     a download drawn as water filling a block
    border_rows()    a box whose edge is the progress bar
    plain()          the same rows as plain strings, for a log or a test

Roles a piece can carry: FG, STRONG (bold fg), MUTED, BORDER, ACCENT, ACCENT2,
OK, WARN, ERR and GRADIENT (the palette gradient, sampled by column).

    from rich.live import Live
    items = [{"name": "npm install", "state": "done", "seconds": 2.4},
             {"name": "npm test", "state": "run", "seconds": 0.8}]
    with Live(ui.picture(cards.steps_rows(items)), console=ui.err) as live: ...

The pictures are adapted from cli-kit by Ben Gordon
(https://github.com/benjilx/cli-kit), MIT License, Copyright (c) 2026 Ben
Gordon. The full notice is in LICENSE-cli-kit.txt and travels with this file.
Changes from the original: named colours replaced by roles, the glyphs of the
skill for done, failed and pointer, the selected row marked by weight, an
ASCII fallback, and the functions that read keys or run commands left out.
"""
from __future__ import annotations

import math
import re
from typing import Mapping, Optional, Sequence, Union

__all__ = ["ACCENT", "ACCENT2", "BORDER", "ERR", "FG", "GRADIENT", "MUTED", "OK", "STRONG", "WARN",
           "allow_rows", "ask_rows", "border_rows", "compact_rows", "meter_rows", "pick_rows",
           "plain", "steps_rows", "waves_rows"]

FG, STRONG, MUTED, BORDER = "fg", "strong", "muted", "border"
ACCENT, ACCENT2, OK, WARN, ERR, GRADIENT = "accent", "accent2", "ok", "warn", "err", "gradient"

Piece = tuple[str, str]
Row = list[Piece]
Rows = list[Row]

_SPIN = "\u280b\u2819\u2839\u2838\u283c\u2834\u2826\u2827\u2807\u280f"
_SPIN_ASCII = "-\\|/"
_POINTER, _DONE, _FAILED, _TODO, _DOT, _CURSOR, _CUT = "\u276f", "\u2713", "\u2717", "\u00b7", "\u25cf", "\u2588", "\u2026"
_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_BIT = ((1, 2, 4, 64), (8, 16, 32, 128))

_ASCII = {
    "\u276f": ">", "\u2713": "+", "\u2717": "x", "\u00b7": ".", "\u25cf": "*", "\u2026": "~",
    "\u256d": "+", "\u256e": "+", "\u2570": "+", "\u256f": "+", "\u2500": "-", "\u2502": "|",
    "\u250f": "#", "\u2513": "#", "\u2517": "#", "\u251b": "#", "\u2501": "=", "\u2503": "#",
    "\u2588": "#", "\u2591": "-", "\u2581": "_", "\u2594": "-", "\u2584": ".",
    "\u258f": "|", "\u258e": "|", "\u258d": "|", "\u258c": "|", "\u258b": "#", "\u258a": "#", "\u2589": "#",
}


def _ascii_cell(ch: str) -> str:
    o = ord(ch)
    if o < 128:
        return ch
    if 0x2800 <= o <= 0x28FF:
        dots = bin(o - 0x2800).count("1")
        return " " if not dots else "." if dots < 3 else ":" if dots < 6 else "#"
    return _ASCII.get(ch, "?")


def _finish(rows: Rows, unicode: bool) -> Rows:
    """Drop empty pieces, and transliterate one cell for one cell when asked."""
    out: Rows = []
    for row in rows:
        kept = [(text, role) for text, role in row if text]
        if not unicode:
            kept = [("".join(_ascii_cell(ch) for ch in text), role) for text, role in kept]
        out.append(kept)
    return out


def plain(rows: Rows) -> list[str]:
    """The rows as plain strings, trailing spaces removed."""
    return ["".join(text for text, _ in row).rstrip() for row in rows]


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def _round(x: float) -> int:
    return math.floor(x + 0.5)


def _ease(x: float) -> float:
    x = _clamp(x)
    return x * x * (3 - 2 * x)


def _cut(s: object, n: int) -> str:
    s = _ANSI.sub("", str(s)).replace("\t", "  ")
    return s[:max(0, n - 1)] + _CUT if len(s) > n else s


def _spin(tick: int, unicode: bool) -> str:
    frames = _SPIN if unicode else _SPIN_ASCII
    return frames[tick % len(frames)]


def _level(share: float) -> str:
    """Green up to half, amber past it, red past four fifths."""
    return ERR if share > 0.8 else WARN if share > 0.5 else OK


def _box_top(title: str, inner: int) -> Row:
    return [("\u256d\u2500 ", BORDER), (title, STRONG), (" " + "\u2500" * (inner - 3 - len(title)) + "\u256e", BORDER)]


def _box_line(parts: Row, inner: int) -> Row:
    used = sum(len(text) for text, _ in parts)
    return [("\u2502 ", BORDER)] + parts + [(" " * max(0, inner - 1 - used) + "\u2502", BORDER)]


def _box_bottom(inner: int) -> Row:
    return [("\u2570" + "\u2500" * inner + "\u256f", BORDER)]


# --- pick: one from a list ----------------------------------------------------


def pick_match(items: Sequence[object], query: str) -> list[str]:
    q = str(query or "").lower()
    return [s for s in (str(x) for x in items) if q in s.lower()]


def pick_rows(items: Sequence[object] = (), at: int = 0, query: str = "", title: str = "",
              height: int = 7, width: int = 43, unicode: bool = True) -> Rows:
    """A list with the chosen row marked. `at` is the row among the matches,
    `query` is what was typed to filter. `height` rows of the list are shown."""
    wide, tall, found = max(20, int(width)), max(1, int(height)), pick_match(items, query)
    n = len(found)
    sel = max(0, min(n - 1, int(at))) if n else 0
    rows: Rows = []
    if title:
        rows.append([("? ", ACCENT), (_cut(title, wide - 2), STRONG)])
    rows.append([("/ ", MUTED), (_cut(query, wide - 2), FG)] if query else [("/ type to filter", MUTED)])
    top = max(0, min(sel - tall // 2, n - tall))
    for i in range(top, top + tall):
        if i >= n:
            rows.append([])
        elif i == sel:
            rows.append([(_POINTER + " ", ACCENT), (_cut(found[i], wide - 2), STRONG)])
        else:
            rows.append([("  " + _cut(found[i], wide - 2), MUTED)])
    rows.append([(f"{sel + 1} of {n}" if n else "nothing matches", MUTED)])
    return _finish(rows, unicode)


# --- steps: commands as a checklist ------------------------------------------


def _took(seconds: float) -> str:
    return "{:.1f}s".format(math.floor(max(0.0, seconds) * 10 + 1e-6) / 10)


def steps_rows(items: Sequence[Mapping[str, object]] = (), tick: int = 0, width: int = 43,
               unicode: bool = True) -> Rows:
    """A checklist. Each item is {"name", "state", "seconds"}; a state is
    "todo", "run", "done" or "fail". The last row is the count or where it stopped."""
    wide = max(24, int(width))
    room = wide - 9
    longest = min(room, max([0] + [len(str(s["name"])) for s in items]))
    rows: Rows = []
    total, done, failed = 0.0, 0, False
    for s in items:
        name, state = _cut(s["name"], room), s.get("state", "todo")
        secs = float(s.get("seconds") or 0)  # type: ignore[arg-type]
        pad, took = " " * (longest - len(name)), "" if state == "todo" else _took(secs)
        tail = (" " * (7 - len(took)) + took, MUTED)
        if state == "done":
            done, total = done + 1, total + secs
            rows.append([(_DONE + " ", OK), (name + pad, FG), tail])
        elif state == "fail":
            failed, total = True, total + secs
            rows.append([(_FAILED + " ", ERR), (name + pad, FG), tail])
        elif state == "run":
            rows.append([(_spin(tick, unicode) + " ", GRADIENT), (name + pad, STRONG), tail])
        else:
            rows.append([(_TODO + " " + name, MUTED)])
    n = len(items)
    word = " step" if n == 1 else " steps"
    if failed:
        rows.append([(f"Stopped at step {done + 1} of {n}", ERR)])
    elif done == n and n:
        rows.append([(f"{n}{word} in {_took(total)}", MUTED)])
    else:
        rows.append([(f"{done} of {n}{word}", MUTED)])
    return _finish(rows, unicode)


# --- allow: a permission card -------------------------------------------------

ALLOW_CHOICES = (("once", "Allow once"), ("always", "Always allow"), ("no", "No"))


def allow_rows(who: str = "agent", what: str = "run a command", detail: str = "", at: int = 0,
               width: int = 41, choices: Sequence[tuple[str, str]] = ALLOW_CHOICES,
               unicode: bool = True) -> Rows:
    """Who wants to do what, the thing itself, and the choices. `at` is the chosen row."""
    inner = max(30, int(width)) - 2
    sel = max(0, min(len(choices) - 1, int(at)))
    rows: Rows = [_box_top("Permission", inner),
                  _box_line([(_cut(who + " wants to " + what, inner - 2), FG)], inner),
                  _box_line([], inner),
                  _box_line([("  " + _cut(detail, inner - 4), ACCENT2)], inner),
                  _box_line([], inner)]
    for i, (_, label) in enumerate(choices):
        rows.append(_box_line([(_POINTER + " ", ACCENT), (label, STRONG)] if i == sel
                              else [("  " + label, MUTED)], inner))
    rows.append(_box_bottom(inner))
    return _finish(rows, unicode)


# --- ask: a question card -----------------------------------------------------


def _wrap(s: str, n: int) -> list[str]:
    out, line = [], ""
    for w in (x for x in str(s).split(" ") if x):
        word = w[:n]
        if line and len(line) + 1 + len(word) > n:
            out.append(line)
            line = word
        else:
            line = line + " " + word if line else word
    if line or not out:
        out.append(line)
    return out


def ask_rows(question: str = "", options: Sequence[object] = (), at: int = 0, text: str = "",
             width: int = 41, unicode: bool = True) -> Rows:
    """The question, its choices, and a last row to type in. `at` is the chosen
    row, and `text` is what was typed on the last one."""
    inner, opts = max(30, int(width)) - 2, [str(o) for o in options]
    n = len(opts)
    sel = max(0, min(n, int(at)))
    rows: Rows = [_box_top("Question", inner)]
    for line in _wrap(question, inner - 2):
        rows.append(_box_line([(line, FG)], inner))
    rows.append(_box_line([], inner))
    for i, o in enumerate(opts):
        rows.append(_box_line([(_POINTER + " ", ACCENT), (_cut(o, inner - 4), STRONG)] if i == sel
                              else [("  " + _cut(o, inner - 4), MUTED)], inner))
    typed = str(text)[-(inner - 5):]
    if sel != n:
        last: Row = [("  Something else", MUTED)]
    elif typed:
        last = [(_POINTER + " ", ACCENT), (typed, STRONG), (_CURSOR, ACCENT)]
    else:
        last = [(_POINTER + " ", ACCENT), (_CURSOR, ACCENT), ("Type your answer", MUTED)]
    rows.append(_box_line(last, inner))
    rows.append(_box_bottom(inner))
    return _finish(rows, unicode)


# --- meter: usage in big digits ------------------------------------------------

_FONT = {
    "0": ("###", "# #", "# #", "# #", "###"), "1": (" # ", "## ", " # ", " # ", "###"),
    "2": ("###", "  #", "###", "#  ", "###"), "3": ("###", "  #", "###", "  #", "###"),
    "4": ("# #", "# #", "###", "  #", "  #"), "5": ("###", "#  ", "###", "  #", "###"),
    "6": ("###", "#  ", "###", "# #", "###"), "7": ("###", "  #", "  #", "  #", "  #"),
    "8": ("###", "# #", "###", "# #", "###"), "9": ("###", "# #", "###", "  #", "###"),
    "%": ("##  #", "## # ", "  #  ", " # ##", "#  ##"),
}


def _money(cost: float) -> str:
    cents = int(math.floor(max(0.0, cost) * 100 + 0.5))
    return "{}.{:02d}".format(cents // 100, cents % 100)


def _tokens(n: float) -> str:
    n = max(0, int(math.floor(n)))
    if n < 1000:
        return f"{n} tokens"
    return "{:.1f}k tokens".format(n // 100 / 10) if n < 1e6 else "{:.1f}M tokens".format(n // 100000 / 10)


def _share(p: float) -> str:
    v = math.floor(max(0.0, p) * 10 + 0.5) / 10
    return "+" + (str(int(v)) if v % 1 == 0 else "{:.1f}".format(v)) + "%"


def _until(s: float) -> str:
    s = max(0, int(math.floor(s)))
    if s >= 3600:
        return "resets in {} h {} m".format(s // 3600, s % 3600 // 60)
    return "resets in " + ("{} m".format(s // 60) if s >= 60 else "{} s".format(s))


def _big(text: str, dollars: bool) -> list[str]:
    rows = ["", "", "", "", ""]
    for i, ch in enumerate(text):
        dot = ch == "."
        gap = "" if i == 0 else " " if dot or text[i - 1] == "." else "  "
        for r in range(5):
            rows[r] += gap + (("\u2584" if r == 4 else " ") if dot else _FONT[ch][r].replace("#", "\u2588"))
    return [("$ " if r == 2 else "  ") + s for r, s in enumerate(rows)] if dollars else rows


def meter_rows(percent: Optional[float] = None, resets: Union[float, str, None] = None, cost: float = 0.0,
               tokens: float = 0, seconds: float = 0, steps: Sequence[Mapping[str, object]] = (),
               title: str = "USAGE METER", tick: int = 0, unicode: bool = True) -> Rows:
    """Usage in big digits. With `percent` it shows the share of a plan used
    (0 to 100, 100 is the whole plan): ok up to 50, warn past 50, err past 80,
    and `resets` is the seconds until the plan resets. Without it, `cost` in
    dollars and `tokens`. `steps` is a list of {"name", "percent" or "cost",
    "done"}; a step that is not done gets a spinner. The numbers are the
    caller's: this only draws them."""
    plan = percent is not None
    used = int(math.floor(max(0.0, percent or 0.0) + 1e-9)) if plan else 0
    tone = _level(used / 100) if plan else ACCENT
    digits = _big(str(used) + "%", False) if plan else _big(_money(cost), True)
    name = _cut(title, 30)
    inner = max(25, len(digits[0]) + 4, len(name) + 6)
    if plan and resets is not None:
        info = _until(resets) if isinstance(resets, (int, float)) else _cut(resets, inner - 8)
    else:
        info = _tokens(tokens) if not plan else ""
    left, secs = (inner - len(digits[0])) // 2, "{} s".format(int(math.floor(max(0.0, seconds) + 1e-6)))
    edge: Piece = ("\u2502", BORDER)
    rows: Rows = [_box_top(name, inner), [("\u2502" + " " * inner + "\u2502", BORDER)]]
    for d in digits:
        rows.append([edge, (" " * left + d + " " * (inner - left - len(d)), tone), edge])
    rows.append([("\u2502" + " " * inner + "\u2502", BORDER)])
    rows.append([edge, (" " + info + " " * max(1, inner - 2 - len(info) - len(secs)) + secs + " ", MUTED), edge])
    rows.append(_box_bottom(inner))
    for s in steps:
        price = _share(float(s.get("percent") or 0)) if plan else "$" + _money(float(s.get("cost") or 0))  # type: ignore[arg-type]
        label = _cut(s.get("name") or "", inner - 3 - len(price))
        mark: Piece = (_DOT, OK) if s.get("done") else (_spin(tick, unicode), GRADIENT)
        rows.append([mark, (" " + label + " " * (inner - 1 - len(label) - len(price)), FG), (" " + price, MUTED)])
    return _finish(rows, unicode)


# --- compact: a session pressed into one line ---------------------------------

_COMPACT_BAR = 22


def _session_row(s: str, dim: bool) -> Row:
    """One line of a session: a mark in front of a tool call, plain for the user's line, muted for the rest."""
    if s[:1] == _DOT:
        return [(_DOT, MUTED if dim else OK), (s[1:], MUTED if dim else FG)]
    return [(s, MUTED if dim or s[:1] != ">" else STRONG)]


def compact_rows(lines: Sequence[object] = (), summary: str = "", progress: float = 0.0, start: float = 0.92,
                 end: float = 0.08, width: int = 43, unicode: bool = True) -> Rows:
    """len(lines) + 3 rows: the context bar, then the session being pressed.
    `progress` runs from 0 (nothing pressed) to 1 (only the summary is left).
    `start` and `end` are how full the context is, 0 to 1, where 1 is the
    whole window. The summary is the caller's: this only draws the press."""
    wide = max(40, int(width))
    rows_in = [_cut(line, wide) for line in lines]
    n, q = len(rows_in), _clamp(progress)
    ease = _ease(q)
    full = _clamp(start + (end - start) * ease)
    e = _round(full * _COMPACT_BAR * 8)
    bar = "\u2588" * (e >> 3) + ("\u258f\u258e\u258d\u258c\u258b\u258a\u2589"[(e & 7) - 1] if e & 7 else "")
    pct = str(int(full * 100 + 1e-9)) + "%"
    label = "Context" if q <= 0 else "Compacting" if q < 1 else "Compacted"
    rows: Rows = [[(label + " " * (12 - len(label)), MUTED), (bar, _level(full)),
                   ("\u2591" * (_COMPACT_BAR - len(bar)), BORDER), (" " * (6 - len(pct)) + pct, FG)]]
    if q >= 1 or n == 0:
        said = summary if summary[:1] == _DOT else _DOT + " " + summary
        rows += [[], _session_row(_cut(said, wide), False)]
    else:
        k, press = max(1, _round(n + (1 - n) * ease)), q > 0
        rows.append([("\u2581" * wide, BORDER)] if press else [])
        for j in range(k):
            rows.append(_session_row(rows_in[min(n - 1, int((j + 0.5) * n / k))], ease > 0.55))
        rows.append([("\u2594" * wide, BORDER)] if press else [])
    while len(rows) < n + 3:
        rows.append([])
    return _finish(rows, unicode)


# --- waves: a download drawn as water -----------------------------------------

# Seven bubbles: how fast each one rises, where in its trip it starts, how far across it sits, and how big it is.
_WAVE_SPEED = (16, 21, 14, 23, 18, 20, 15)
_WAVE_START = (0.1, 0.55, 0.8, 0.3, 0.65, 0.2, 0.9)
_WAVE_PLACE = (0.12, 0.31, 0.47, 0.58, 0.72, 0.86, 0.95)
_WAVE_SIZE = (1.6, 2.1, 1.4, 2.2, 1.8, 1.5, 2)


def waves_rows(progress: float, tick: int = 0, after: float = 0.0, width: int = 43, height: int = 8,
               unicode: bool = True) -> Rows:
    """`height` rows of `width` cells: the level is the progress, a stream
    pours in while it loads, and the surface settles as `after` runs 0 to 1.
    The water takes the gradient, the surface ACCENT2, and the percent rides
    one row above the water."""
    width, height = max(10, int(width)), max(3, int(height))
    p, t, dw, dy = _clamp(progress), tick / 30, width * 2, height * 4
    xs = _round(dw * 0.14)
    calm = 1 if p < 1 else 1 - _ease(after)
    lvl = dy - p * (dy - 7)
    top, body = [0] * (width * height), [0] * (width * height)

    def put(b: list[int], x: float, y: float) -> None:
        x, y = _round(x), _round(y)
        if 0 <= x < dw and 0 <= y < dy:
            b[(y >> 2) * width + (x >> 1)] |= _BIT[x & 1][y & 3]

    def surf(x: float) -> float:
        d = abs(x - xs)
        return lvl + calm * (1.5 * math.sin(x * 0.16 + t * 2.6) + math.sin(x * 0.07 - t * 1.7)
                             + 2.4 * math.exp(-d / 9) * math.sin(t * 10 - d * 0.7))

    bubbles = []
    for k in range(7):
        y = dy + 4 - ((t * _WAVE_SPEED[k] + _WAVE_START[k] * dy) % (dy + 8))
        x = 5 + _WAVE_PLACE[k] * (dw - 10) + 1.5 * math.sin(t * 3 + k)
        if y > surf(x) + 5:
            bubbles.append((x, y, _WAVE_SIZE[k]))
    hollow = set()  # the dots inside a bubble stay empty
    for bx, by, br in bubbles:
        for x in range(int(bx - br) - 2, int(bx + br) + 3):
            for y in range(int(by - br) - 2, int(by + br) + 3):
                if (x - bx) * (x - bx) + (y - by) * (y - by) <= br * br + 1:
                    hollow.add((x, y))
    for x in range(dw):
        ys = _round(surf(x))
        put(top, x, ys)
        put(top, x, ys + 1)
        bit = _BIT[x & 1]
        for y in range(max(0, ys + 3) + (x + max(0, ys + 3)) % 2, dy, 2):
            if (x, y) not in hollow:
                body[(y >> 2) * width + (x >> 1)] |= bit[y & 3]
    for x, y, r in bubbles:
        n = math.ceil(r * 8)
        for i in range(n):
            a = i / n * 2 * math.pi
            put(top, x + r * math.cos(a), y + r * math.sin(a))
    if p < 1:  # the stream that pours in while it loads
        y = 0
        while y < surf(xs):
            put(top, xs + (1 if (y + tick) % 7 == 0 else 0), y)
            put(top, xs + 1, y)
            y += 1
    label = str(int(p * 100 + 1e-9)) + "%"
    lr = max(0, math.floor((lvl - 3) / 4) - 1)
    lc = max(0, min(width - len(label), _round(width * 0.65) - 1))
    rows: Rows = []
    for r in range(height):
        out: list[list[str]] = []
        for c in range(width):
            if r == lr and lc <= c < lc + len(label):
                ch, role = label[c - lc], STRONG
            else:
                at = r * width + c
                dots = top[at] | body[at]
                ch, role = (chr(0x2800 + dots) if dots else " "), (ACCENT2 if top[at] else GRADIENT if dots else FG)
            if out and out[-1][1] == role:
                out[-1][0] += ch
            else:
                out.append([ch, role])
        rows.append([(text, role) for text, role in out])
    return _finish(rows, unicode)


# --- border: the edge of a box is the progress bar ----------------------------

_LIGHT = {"h": "\u2500", "v": "\u2502", "tl": "\u256d", "tr": "\u256e", "br": "\u256f", "bl": "\u2570"}
_HEAVY = {"h": "\u2501", "v": "\u2503", "tl": "\u250f", "tr": "\u2513", "br": "\u251b", "bl": "\u2517"}


def _edge(i: int, w: int, h: int) -> tuple[int, int, str]:
    """Where the i-th step of the bar sits: (row, column, which piece of the box)."""
    if i < w:
        return 0, i, "tl" if i == 0 else "tr" if i == w - 1 else "h"
    i -= w
    if i < h - 2:
        return i + 1, w - 1, "v"
    i -= h - 2
    if i < w:
        return h - 1, w - 1 - i, "br" if i == 0 else "bl" if i == w - 1 else "h"
    i -= w
    return h - 2 - i, 0, "v"


def border_rows(progress: float, width: int = 40, height: int = 9, lines: Sequence[object] = (),
                failed: bool = False, unicode: bool = True) -> Rows:
    """`height` rows of `width` cells. The bar runs clockwise from the top
    left: heavy and in the gradient where it is done, light in the border role
    where it is not, and in the error role when `failed`. `lines` sit inside,
    one row and two columns in."""
    w, h = max(8, int(width)), max(3, int(height))
    total = 2 * (w + h) - 4
    n = _round(_clamp(progress) * total)
    grid: list[list[Piece]] = [[(" ", FG)] * w for _ in range(h)]
    for i in range(total):
        r, c, k = _edge(i, w, h)
        grid[r][c] = (_HEAVY[k], ERR if failed else GRADIENT) if i < n else (_LIGHT[k], BORDER)
    room = w - 6
    rows: Rows = []
    for r in range(h):
        if r in (0, h - 1):
            rows.append(list(grid[r]))
            continue
        text = _ANSI.sub("", str(lines[r - 2])) if 2 <= r < h - 1 and r - 2 < len(lines) and lines[r - 2] is not None else ""
        if len(text) > room:
            text = text[:max(0, room - 1)] + (_CUT if room > 0 else "")
        rows.append([grid[r][0], ("  " + text + " " * (w - 4 - len(text)), FG), grid[r][w - 1]])
    merged: Rows = []
    for row in rows:
        out: list[list[str]] = []
        for text, role in row:
            if out and out[-1][1] == role:
                out[-1][0] += text
            else:
                out.append([text, role])
        merged.append([(text, role) for text, role in out])
    return _finish(merged, unicode)
