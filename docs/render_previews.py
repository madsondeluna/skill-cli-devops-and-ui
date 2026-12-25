#!/usr/bin/env python3
"""Render the README previews: loaders, text effects, pictures and palettes.

  docs/loaders/bars/<name>.gif      46 bar styles
  docs/loaders/states/<name>.gif    22 state spinners
  docs/loaders/toys/<name>.gif      10 two-line states
  docs/loaders/effects/<name>.gif   12 text effects
  docs/loaders/catalogue.gif        every bar style and state spinner
  docs/cards/<name>.gif             8 pictures from cards.py
  docs/palettes.gif, palettes.png   the ten palettes, moving and as swatches
  docs/combinations.gif             the ten recipes of assets/theme.json

The frames come from the same functions a tool calls (`loaders.bar_cells`,
`loaders.toy_rows`, `ui.effect_frame`, `ui.picture`) and the colours from the
template, so a preview cannot drift from what a terminal shows.

Usage:
  python docs/render_previews.py            # everything
  python docs/render_previews.py water      # only the options named
  python docs/render_previews.py bars toys  # only these groups

Needs Pillow and Rich. Block elements, braille and box drawing are drawn as
geometry so cells join without seams; every other glyph comes from Menlo, or
from a system symbol font when Menlo lacks it.
"""
from __future__ import annotations

import json
import os
import sys

for _name in ("NO_COLOR", "CI", "TOOL_THEME", "TOOL_PALETTE", "TOOL_ASCII"):
    os.environ.pop(_name, None)
os.environ.update(FORCE_COLOR="3", LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "skills", "cli-devops-with-ultimate-ui", "assets", "templates", "python")
sys.path.insert(0, TEMPLATE)

import cards  # noqa: E402
import loaders  # noqa: E402
import ui  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "loaders")
THEME_JSON = os.path.join(ROOT, "skills", "cli-devops-with-ultimate-ui", "assets", "theme.json")
FONT_PATH = "/System/Library/Fonts/Menlo.ttc"
FALLBACK_FONTS = ("/System/Library/Fonts/Apple Symbols.ttf", "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
                  "/Library/Fonts/Arial Unicode.ttf")
BG = "#0B0E14"
FG, MUTED, BORDER, ERR, OK = (ui._DARK[k] for k in ("fg", "muted", "border", "err", "ok"))
LEVELS = {0: BORDER, "alert": ERR, "ok": OK, "warn": ui._DARK["warn"], "info": ui._DARK["info"]}
STOPS = ui.GRADIENT_DARK
EFFECT_STEP_MS = 60
CARD_STEP_MS = 100
STEP_MS = 90             # GIF frame time of one bar
CATALOGUE_STEP_MS = 130  # the catalogue redraws 46 bars a frame, so it runs slower

Span = tuple  # (text, hex colour), then optionally bold and inverse

# Box drawing: the arms a character has (left, right, up, down), whether it is
# heavy, and whether its corner is rounded.
BOX = {"\u2500": ("lr", 0, 0), "\u2502": ("ud", 0, 0), "\u256d": ("rd", 0, 1), "\u256e": ("ld", 0, 1),
       "\u2570": ("ru", 0, 1), "\u256f": ("lu", 0, 1), "\u2501": ("lr", 1, 0), "\u2503": ("ud", 1, 0),
       "\u250f": ("rd", 1, 0), "\u2513": ("ld", 1, 0), "\u2517": ("ru", 1, 0), "\u251b": ("lu", 1, 0)}


def rgb(h: str) -> tuple[int, int, int]:
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def mix(colour: str, amount: float) -> tuple[int, int, int]:
    a, b = rgb(BG), rgb(colour)
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))  # type: ignore[return-value]


class Grid:
    """A fixed cell canvas: every character lands on its own cell."""

    def __init__(self, size: int, leading: float = 0.0) -> None:
        self.font = ImageFont.truetype(FONT_PATH, size)
        self.bold = ImageFont.truetype(FONT_PATH, size, index=1)
        self.others = [ImageFont.truetype(f, size) for f in FALLBACK_FONTS if os.path.exists(f)]
        self.missing = bytes(self.font.getmask("\uffff"))
        self.picked: dict[str, ImageFont.FreeTypeFont] = {}
        self.cw = round(self.font.getlength("M"))
        self.ch = round(size * 1.36)
        self.base = round(size * 0.22)
        self.pad = round(size * 0.6)
        # Extra space between rows. A terminal has none, and stacked block
        # bars then read as one mass; the catalogue separates them.
        self.pitch = self.ch + round(self.ch * leading)

    def image(self, cols: int, rows: int) -> Image.Image:
        height = (rows - 1) * self.pitch + self.ch + 2 * self.pad
        return Image.new("RGB", (cols * self.cw + 2 * self.pad, height), BG)

    def put(self, draw: ImageDraw.ImageDraw, col: int, row: int, spans: list[Span]) -> int:
        for text, colour, *flags in spans:
            bold, inverse = (list(flags) + [False, False])[:2]
            for ch in text:
                x, y = self.pad + col * self.cw, self.pad + row * self.pitch
                if inverse:
                    draw.rectangle([x, y, x + self.cw - 1, y + self.ch - 1], fill=colour)
                self._cell(draw, x, y, ch, BG if inverse else colour, bold)
                col += 1
        return col

    def _font(self, ch: str, bold: bool) -> ImageFont.FreeTypeFont:
        """Menlo, or the first system font that has the glyph."""
        if ch not in self.picked:
            fonts = [self.font] + self.others
            self.picked[ch] = next((f for f in fonts if bytes(f.getmask(ch)) != bytes(f.getmask("\uffff"))), self.font)
        font = self.picked[ch]
        return self.bold if bold and font is self.font else font

    def _box(self, d: ImageDraw.ImageDraw, x: int, y: int, ch: str, colour: str) -> None:
        arms, heavy, rounded = BOX[ch]
        w, h = self.cw, self.ch
        t = max(2, h // 18) * (2 if heavy else 1)
        cx, cy = x + w // 2 - t // 2, y + h // 2 - t // 2
        if rounded:
            r = w // 2
            ax = cx + (r if "r" in arms else -r)   # centre of the quarter circle
            ay = cy + (r if "d" in arms else -r)
            start = {"rd": 180, "ld": 270, "lu": 0, "ru": 90}[arms]
            d.arc([ax - r, ay - r, ax + r + t - 1, ay + r + t - 1], start, start + 90, fill=colour, width=t)
            if "d" in arms:
                d.rectangle([cx, cy + r, cx + t - 1, y + h - 1], fill=colour)
            else:
                d.rectangle([cx, y, cx + t - 1, cy - r + t - 1], fill=colour)
            return
        if "l" in arms:
            d.rectangle([x, cy, cx + t - 1, cy + t - 1], fill=colour)
        if "r" in arms:
            d.rectangle([cx, cy, x + w - 1, cy + t - 1], fill=colour)
        if "u" in arms:
            d.rectangle([cx, y, cx + t - 1, cy + t - 1], fill=colour)
        if "d" in arms:
            d.rectangle([cx, cy, cx + t - 1, y + h - 1], fill=colour)

    def _cell(self, d: ImageDraw.ImageDraw, x: int, y: int, ch: str, colour: str, bold: bool = False) -> None:
        w, h, o = self.cw, self.ch, ord(ch)
        if ch == " ":
            return
        if ch in BOX:
            self._box(d, x, y, ch, colour)
            return
        if 0x2581 <= o <= 0x2588:      # lower one eighth to full block
            top = y + h - round(h * (o - 0x2580) / 8)
            d.rectangle([x, top, x + w - 1, y + h - 1], fill=colour)
        elif 0x2589 <= o <= 0x258F:    # left seven eighths to one eighth
            d.rectangle([x, y, x + max(1, round(w * (0x2590 - o) / 8)) - 1, y + h - 1], fill=colour)
        elif o == 0x2580:              # upper half
            d.rectangle([x, y, x + w - 1, y + h // 2 - 1], fill=colour)
        elif o == 0x2590:              # right half
            d.rectangle([x + w // 2, y, x + w - 1, y + h - 1], fill=colour)
        elif o == 0x2594:              # upper one eighth
            d.rectangle([x, y, x + w - 1, y + max(1, h // 8) - 1], fill=colour)
        elif o == 0x2595:              # right one eighth
            d.rectangle([x + w - max(1, w // 8), y, x + w - 1, y + h - 1], fill=colour)
        elif 0x2591 <= o <= 0x2593:    # light, medium, dark shade
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=mix(colour, (o - 0x2590) / 4))
        elif 0x2800 <= o <= 0x28FF:    # braille, two columns by four rows of dots
            bits, r = o - 0x2800, max(2, round(w / 5.5))
            for bit, (cx, cy) in enumerate(((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3))):
                if bits >> bit & 1:
                    px, py = x + w * (0.27 + 0.46 * cx), y + h * (0.2 + 0.2 * cy)
                    d.ellipse([px - r, py - r, px + r, py + r], fill=colour)
        else:
            font = self._font(ch, bold)
            if font in (self.font, self.bold):
                d.text((x, y + self.base), ch, font=font, fill=colour)
            else:  # a symbol font has its own metrics: centre the glyph in the cell
                d.text((x + w / 2, y + h / 2), ch, font=font, fill=colour, anchor="mm")


def gradient(x: float, phase: float, stops: list[str] = STOPS) -> str:
    return ui._sample(x * 0.6 + phase, stops)


def level_spans(cells: list, phase: float, stops: list[str], width: int) -> list[Span]:
    """Pieces of (text, level) from loaders.py as coloured cells, by the rule of ui.bar_frame."""
    spans: list[Span] = []
    x = 0
    for text, level in cells:
        for ch in text:
            spans.append((ch, gradient(x / width, phase, stops) if level == 1 else LEVELS[level]))
            x += 1
    return spans


def bar_spans(name: str, fraction: float, tick: int, after: float, phase: float, width: int = 26,
              palette: str | None = None) -> list[Span]:
    return level_spans(loaders.bar_cells(name, fraction, width, tick, after), phase, ui._stops(palette), width)


def text_rows(text) -> list[list[Span]]:
    """A Rich Text from the template as rows of cells, one style per character."""
    plain = text.plain
    styles = [""] * len(plain)
    for span in text.spans:
        for i in range(span.start, min(span.end, len(plain))):
            styles[i] = str(span.style)
    rows: list[list[Span]] = [[]]
    for ch, style in zip(plain, styles):
        if ch == "\n":
            rows.append([])
            continue
        words = style.split()
        colour = next((w for w in words if w.startswith("#")), FG)
        rows[-1].append((ch, colour, "bold" in words, "reverse" in words))
    return rows


def bar_timeline(step_ms: int = STEP_MS, run_s: float = 5.0, end_s: float = 1.3,
                 hold_s: float = 0.7) -> list[tuple[float, float, float]]:
    """(seconds, fraction, after) for one loop: the run, the ending, a hold."""
    total = run_s + end_s + hold_s
    out = []
    for i in range(round(total * 1000 / step_ms)):
        t = i * step_ms / 1000
        out.append((t, min(1.0, t / run_s), max(0.0, min(1.0, (t - run_s) / end_s))))
    return out


def save(frames: list[Image.Image], path: str, durations: int | list[int], colours: int = 96) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    quantised = [f.quantize(colors=colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    quantised[0].save(path, save_all=True, append_images=quantised[1:], duration=durations,
                      loop=0, optimize=False, disposal=1)


def render_bar(grid: Grid, name: str) -> None:
    frames = []
    for t, fraction, after in bar_timeline():
        im = grid.image(26 + 5, 1)
        d = ImageDraw.Draw(im)
        col = grid.put(d, 0, 0, bar_spans(name, fraction, int(t * 30), after, t * 0.25))
        grid.put(d, col, 0, [(f"{int(fraction * 100 + 1e-9):>4}%", MUTED)])
        frames.append(im)
    save(frames, os.path.join(OUT, "bars", name + ".gif"), STEP_MS, colours=64)


def render_toy(grid: Grid, name: str) -> None:
    frames = []
    for t, fraction, after in bar_timeline():
        im = grid.image(loaders.TOY_WIDTH + 5, 2)
        d = ImageDraw.Draw(im)
        for r, cells in enumerate(loaders.toy_rows(name, fraction, int(t * 30), after)):
            grid.put(d, 0, r, level_spans(cells, t * 0.25, STOPS, loaders.TOY_WIDTH))
        grid.put(d, loaders.TOY_WIDTH, 1, [(f"{int(fraction * 100 + 1e-9):>4}%", MUTED)])
        frames.append(im)
    save(frames, os.path.join(OUT, "toys", name + ".gif"), STEP_MS, colours=64)


EFFECT_TEXT = "Index ready, 42 files"


def render_effect(grid: Grid, name: str) -> None:
    total = loaders.effect_seconds(name, EFFECT_TEXT)
    turns = 2 if name in ("wave", "glitch") else 1  # the two that loop get a second pass
    frames = []
    for i in range(round((total * turns + 1.1) * 1000 / EFFECT_STEP_MS)):
        t = i * EFFECT_STEP_MS / 1000
        seconds = t if t >= total * turns else t % total
        im = grid.image(len(EFFECT_TEXT) + 15, 1)
        grid.put(ImageDraw.Draw(im), 0, 0, text_rows(ui.effect_frame(EFFECT_TEXT, name, seconds))[0])
        frames.append(im)
    save(frames, os.path.join(OUT, "effects", name + ".gif"), EFFECT_STEP_MS, colours=32)


def state_loop(name: str) -> tuple[list[str], int, int]:
    """Frames repeated until the loop lasts about three seconds, and how many
    whole turns of the hue fit in it, so the GIF closes without a seam."""
    state = loaders.STATES[name]
    reps = max(1, round(3000 / (len(state.frames) * state.interval)))
    frames = list(state.frames) * reps
    turns = max(1, round(len(frames) * state.interval / 1000 * 0.35))
    return frames, state.interval, turns


def render_state(grid: Grid, name: str) -> None:
    frames, interval, turns = state_loop(name)
    verb = loaders.STATES[name].verb
    out = []
    for i, frame in enumerate(frames):
        im = grid.image(4 + 2 + 16, 1)
        d = ImageDraw.Draw(im)
        grid.put(d, 0, 0, [(frame, ui._sample(i / len(frames) * turns, STOPS))])
        grid.put(d, 6, 0, [(verb, FG)])
        out.append(im)
    save(out, os.path.join(OUT, "states", name + ".gif"), interval)


def render_catalogue(grid: Grid) -> None:
    """The picture `demo_gallery.py --loaders` draws, as one loop: two columns of bars, one of states."""
    left = [("sober", n) for n in loaders.SOBER] + [("ramps", n) for n in loaders.RAMPS]
    right = [("playful", n) for n in loaders.PLAYFUL] + [("zoo", n) for n in loaders.ZOO]
    firsts = {loaders.SOBER[0], loaders.RAMPS[0], loaders.PLAYFUL[0], loaders.ZOO[0]}
    states = list(loaders.STATES)
    block = 9 + 10 + 26 + 5
    frames = []
    for t, fraction, after in bar_timeline(CATALOGUE_STEP_MS):
        im = grid.image(2 * (block + 3) + 4 + 2 + 16, len(left))
        d = ImageDraw.Draw(im)
        for at, rows in ((0, left), (block + 3, right)):
            for r, (tier, name) in enumerate(rows):
                if name in firsts:
                    grid.put(d, at, r, [(tier, MUTED)])
                grid.put(d, at + 9, r, [(name, FG)])
                col = grid.put(d, at + 19, r, bar_spans(name, fraction, int(t * 30), after, t * 0.25))
                grid.put(d, col, r, [(f"{int(fraction * 100 + 1e-9):>4}%", MUTED)])
        for r, key in enumerate(states):
            state = loaders.STATES[key]
            frame = state.frames[int(t * 1000 / state.interval) % len(state.frames)]
            grid.put(d, 2 * (block + 3), r, [(frame, ui._sample(t * 0.35, STOPS))])
            grid.put(d, 2 * (block + 3) + 6, r, [(state.verb, FG)])
        frames.append(im)
    save(frames, os.path.join(OUT, "catalogue.gif"), CATALOGUE_STEP_MS, colours=128)


# --- pictures from cards.py ---

BRANCHES = ["main", "dark-mode", "fix/login-redirect", "fix/typo-in-readme", "feature/billing", "feature/search",
            "release/2.0"]
SESSION = ["> fix the login bug", "\u25cf Read auth.js", "\u25cf Read session.js", "  The token expires an hour early.",
           "\u25cf Edit auth.js", "\u25cf Run npm test", "  2 failed", "\u25cf Edit session.js"]
STEPS = (("npm install", 2.4), ("npm test", 1.6), ("npm run build", 2.0))


def clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def steps_at(t: float) -> list[dict]:
    items, start = [], 0.0
    for name, lasts in STEPS:
        state = "done" if t >= start + lasts else "run" if t >= start else "todo"
        items.append({"name": name, "state": state, "seconds": min(lasts, max(0.0, t - start))})
        start += lasts
    return items


def card_rows(name: str, t: float) -> list:
    """The rows of one picture at `t` seconds into its loop."""
    tick = int(t * 30)
    if name == "pick":
        moves = [(0, ""), (1, ""), (2, ""), (3, ""), (4, ""), (0, "f"), (0, "fi"), (0, "fix"), (1, "fix"), (1, "fix")]
        at, query = moves[int(t / 0.6) % len(moves)]
        return cards.pick_rows(BRANCHES, at, query, "Which branch", height=5)
    if name == "steps":
        return cards.steps_rows(steps_at(t), tick // 3)
    if name == "allow":
        return cards.allow_rows("agent", "run a command", "git push origin main", int(t / 1.0) % 3)
    if name == "ask":
        typed = "magic link"
        at = min(2, int(t / 0.9))
        text = typed[:max(0, int((t - 2.7) / 0.14))] if at == 2 else ""
        return cards.ask_rows("Which sign-in should I add?", ["Email and password", "Google"], at, text)
    if name == "meter":
        used = 31 + 55 * clamp(t / 5.0)
        steps = [{"name": "Read auth.js", "percent": 2, "done": True},
                 {"name": "Edit auth.js", "percent": 5, "done": t > 2.0},
                 {"name": "Run npm test", "percent": used - 38, "done": t > 5.0}]
        return cards.meter_rows(percent=used, resets=8036 - t * 60, seconds=t, steps=steps, tick=tick // 3)
    if name == "compact":
        return cards.compact_rows(SESSION, "Login fixed, 12 tests pass", clamp((t - 0.8) / 3.2))
    if name == "waves":
        return cards.waves_rows(clamp(t / 5.0), tick, clamp((t - 5.0) / 1.3), width=43, height=8)
    if name == "border":
        lines = ["npm install", "", f"{int(clamp(t / 5.0) * 100 + 1e-9)}% of 412 packages"]
        return cards.border_rows(clamp(t / 5.0), 40, 7, lines)
    raise KeyError(name)


CARDS = {"pick": (43, 6.0), "steps": (43, 7.2), "allow": (41, 3.0), "ask": (41, 5.4), "meter": (31, 7.0),
         "compact": (43, 5.6), "waves": (43, 7.0), "border": (40, 7.0)}


def render_card(grid: Grid, name: str, palette: str | None = None, path: str | None = None) -> None:
    cols, seconds = CARDS[name]
    shots = [card_rows(name, i * CARD_STEP_MS / 1000) for i in range(round(seconds * 1000 / CARD_STEP_MS))]
    tall = max(len(rows) for rows in shots)
    frames = []
    for i, rows in enumerate(shots):
        im = grid.image(cols, tall)
        d = ImageDraw.Draw(im)
        for r, row in enumerate(text_rows(ui.picture(rows, phase=i * CARD_STEP_MS / 1000 * 0.25, palette=palette))):
            grid.put(d, 0, r, row)
        frames.append(im)
    save(frames, path or os.path.join(DOCS, "cards", name + ".gif"), CARD_STEP_MS, colours=64)


# --- palettes and combinations ---

def render_palettes(grid: Grid) -> None:
    """Every palette on one row: its gradient, a bar, a spinner and the three identity roles."""
    state = loaders.STATES["searching"]
    frames = []
    for t, fraction, after in bar_timeline(CATALOGUE_STEP_MS):
        im = grid.image(10 + 16 + 2 + 31 + 2 + 6 + 21, len(ui.PALETTES))
        d = ImageDraw.Draw(im)
        for r, name in enumerate(ui.PALETTES):
            stops = ui._stops(name)
            grid.put(d, 0, r, [(name, FG)])
            grid.put(d, 10, r, [("\u2588", gradient(x / 16, t * 0.25, stops)) for x in range(16)])
            col = grid.put(d, 28, r, bar_spans("smooth", fraction, int(t * 30), after, t * 0.25, palette=name))
            grid.put(d, col, r, [(f"{int(fraction * 100 + 1e-9):>4}%", MUTED)])
            frame = state.frames[int(t * 1000 / state.interval) % len(state.frames)]
            grid.put(d, 61, r, [(frame, ui._sample(t * 0.35, stops))])
            col = 67
            for role in ("accent", "accent2", "teal"):
                col = grid.put(d, col, r, [(role, ui._role(role, name))]) + 1
        frames.append(im)
    save(frames, os.path.join(DOCS, "palettes.gif"), CATALOGUE_STEP_MS, colours=255)


def render_swatches(grid: Grid) -> None:
    """The stops and identity roles of every palette, on the dark and on the light background."""
    global BG
    names = list(ui.PALETTES)
    cols = 10 + 5 * 3 + 2 + 21
    dark_bg, light_bg, gap = BG, "#F4F6FA", grid.pad
    sheets = []
    for mode, bg, fg, muted in (("dark", dark_bg, FG, MUTED), ("light", light_bg, "#161A26", "#5B6478")):
        BG = bg
        im = grid.image(cols, len(names) + 2)
        d = ImageDraw.Draw(im)
        grid.put(d, 0, 0, [(mode, muted)])
        grid.put(d, 10, 0, [("gradient", muted)])
        grid.put(d, 27, 0, [("identity roles", muted)])
        for r, name in enumerate(names, start=2):
            row = ui._PALETTE_ROWS[name]
            stops, roles = (row[0], row[3]) if mode == "dark" else (row[1], row[4])
            grid.put(d, 0, r, [(name, fg)])
            for i, stop in enumerate(stops):
                grid.put(d, 10 + 3 * i, r, [("\u2588\u2588", stop)])
            col = 27
            for role, colour in zip(("accent", "accent2", "teal"), roles):
                col = grid.put(d, col, r, [(role, colour)]) + 1
        sheets.append(im)
    BG = dark_bg
    out = Image.new("RGBA", (sheets[0].width + sheets[1].width + gap, sheets[0].height), (0, 0, 0, 0))
    out.paste(sheets[0], (0, 0))
    out.paste(sheets[1], (gap + sheets[0].width, 0))
    out.save(os.path.join(DOCS, "palettes.png"), optimize=True)


def render_combinations(grid: Grid) -> None:
    """The recipes of theme.json: each row is one palette with its bar, state spinner and text effect."""
    with open(THEME_JSON, encoding="utf-8") as fh:
        recipes = json.load(fh)["combinations"]["recipes"]
    line = "Done in 2.4 s"
    frames = []
    for t, fraction, after in bar_timeline(CATALOGUE_STEP_MS):
        im = grid.image(9 + 10 + 31 + 2 + 6 + 15 + len(line) + 15, len(recipes))
        d = ImageDraw.Draw(im)
        for r, recipe in enumerate(recipes):
            palette, stops = recipe["palette"], ui._stops(recipe["palette"])
            grid.put(d, 0, r, [(recipe["name"], MUTED)])
            grid.put(d, 9, r, [(palette, ui._role("accent", palette))])
            col = grid.put(d, 19, r, bar_spans(recipe["bar"], fraction, int(t * 30), after, t * 0.25, palette=palette))
            grid.put(d, col, r, [(f"{int(fraction * 100 + 1e-9):>4}%", MUTED)])
            state = loaders.STATES[recipe["state"]]
            frame = state.frames[int(t * 1000 / state.interval) % len(state.frames)]
            grid.put(d, 52, r, [(frame, ui._sample(t * 0.35, stops))])
            grid.put(d, 58, r, [(state.verb, FG)])
            if fraction >= 1:  # the result line arrives with the effect of the recipe
                grid.put(d, 73, r, text_rows(ui.effect_frame(line, recipe["effect"], t - 5.0))[0])
        frames.append(im)
    save(frames, os.path.join(DOCS, "combinations.gif"), CATALOGUE_STEP_MS, colours=255)


SHEETS = ("catalogue", "palettes", "swatches", "combinations")
GROUPS = ("bars", "states", "toys", "effects", "cards")


def main(argv: list[str]) -> int:
    wanted = set(argv)
    known = set(loaders.BARS) | set(loaders.STATES) | set(loaders.TOYS) | set(loaders.EFFECTS) | set(CARDS)
    unknown = wanted - known - set(SHEETS) - set(GROUPS)
    if unknown:
        print(f"error: no option named {', '.join(sorted(unknown))}", file=sys.stderr)
        return 2

    def on(group: str, name: str) -> bool:
        return not wanted or group in wanted or name in wanted

    grid, small, card = Grid(30), Grid(18, leading=0.3), Grid(22)
    # A name can live in two groups (`fade` and `decode` are a bar and an
    # effect): naming it renders both.
    for name in loaders.BARS:
        if on("bars", name):
            render_bar(grid, name)
    for name in loaders.STATES:
        if on("states", name):
            render_state(grid, name)
    for name in loaders.TOYS:
        if on("toys", name):
            render_toy(grid, name)
    for name in loaders.EFFECTS:
        if on("effects", name):
            render_effect(grid, name)
    for name in CARDS:
        if on("cards", name):
            render_card(card, name)
    if on("", "catalogue"):
        render_catalogue(small)
    if on("", "palettes"):
        render_palettes(Grid(20, leading=0.3))
    if on("", "swatches"):
        render_swatches(Grid(20, leading=0.3))
    if on("", "combinations"):
        render_combinations(Grid(18, leading=0.3))
    print(f"wrote previews under {os.path.relpath(DOCS, ROOT)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
