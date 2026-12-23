#!/usr/bin/env python3
"""Render the README previews of every bar style and state spinner.

One GIF per option under docs/loaders/, plus the catalogue. The frames come
from the same functions a tool calls (`loaders.bar_cells`,
`loaders.state_frames`) and the colours from the template (`ui._sample` over
the dark gradient stops), so a preview cannot drift from what a terminal shows.

Usage:
  python docs/render_previews.py            # everything
  python docs/render_previews.py water      # only the options named

Needs Pillow and Rich. Block elements, braille and straight rules are drawn as
geometry so cells join without seams; every other glyph comes from Menlo.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "skills", "cli-devops-with-ultimate-ui", "assets", "templates", "python")
sys.path.insert(0, TEMPLATE)

import loaders  # noqa: E402
import ui  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

OUT = os.path.join(ROOT, "docs", "loaders")
FONT_PATH = "/System/Library/Fonts/Menlo.ttc"
BG = "#0B0E14"
FG, MUTED, BORDER, ERR, OK = (ui._DARK[k] for k in ("fg", "muted", "border", "err", "ok"))
STOPS = ui.GRADIENT_DARK
STEP_MS = 90             # GIF frame time of one bar
CATALOGUE_STEP_MS = 100  # the catalogue redraws 24 bars a frame, so it runs slower

Span = tuple[str, str]  # (text, hex colour)


def rgb(h: str) -> tuple[int, int, int]:
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def mix(colour: str, amount: float) -> tuple[int, int, int]:
    a, b = rgb(BG), rgb(colour)
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))  # type: ignore[return-value]


class Grid:
    """A fixed cell canvas: every character lands on its own cell."""

    def __init__(self, size: int, leading: float = 0.0) -> None:
        self.font = ImageFont.truetype(FONT_PATH, size)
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
        for text, colour in spans:
            for ch in text:
                self._cell(draw, self.pad + col * self.cw, self.pad + row * self.pitch, ch, colour)
                col += 1
        return col

    def _cell(self, d: ImageDraw.ImageDraw, x: int, y: int, ch: str, colour: str) -> None:
        w, h, o = self.cw, self.ch, ord(ch)
        if ch == " ":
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
        elif o == 0x2500:              # horizontal rule
            t = max(2, h // 18)
            d.rectangle([x, y + h // 2 - t // 2, x + w - 1, y + h // 2 - t // 2 + t - 1], fill=colour)
        elif o == 0x2502:              # vertical rule
            t = max(2, h // 18)
            d.rectangle([x + w // 2 - t // 2, y, x + w // 2 - t // 2 + t - 1, y + h - 1], fill=colour)
        elif 0x2800 <= o <= 0x28FF:    # braille, two columns by four rows of dots
            bits, r = o - 0x2800, max(2, round(w / 5.5))
            for bit, (cx, cy) in enumerate(((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3))):
                if bits >> bit & 1:
                    px, py = x + w * (0.27 + 0.46 * cx), y + h * (0.2 + 0.2 * cy)
                    d.ellipse([px - r, py - r, px + r, py + r], fill=colour)
        else:
            d.text((x, y + self.base), ch, font=self.font, fill=colour)


def gradient(x: float, phase: float) -> str:
    return ui._sample(x * 0.6 + phase, STOPS)


def bar_spans(name: str, fraction: float, tick: int, after: float, phase: float, width: int = 26) -> list[Span]:
    spans: list[Span] = []
    x = 0
    for text, level in loaders.bar_cells(name, fraction, width, tick, after):
        for ch in text:
            spans.append((ch, gradient(x / width, phase) if level == 1 else ERR if level else BORDER))
            x += 1
    return spans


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
    """The picture `demo_gallery.py --loaders` draws, as one loop."""
    rows = [("sober", n) for n in loaders.SOBER] + [("playful", n) for n in loaders.PLAYFUL]
    states = list(loaders.STATES)
    cols = 9 + 10 + 26 + 6 + 3 + 6 + 16
    frames = []
    for t, fraction, after in bar_timeline(CATALOGUE_STEP_MS):
        im = grid.image(cols, len(rows))
        d = ImageDraw.Draw(im)
        for r, (tier, name) in enumerate(rows):
            if name in (loaders.SOBER[0], loaders.PLAYFUL[0]):
                grid.put(d, 0, r, [(tier, MUTED)])
            grid.put(d, 9, r, [(name, FG)])
            col = grid.put(d, 19, r, bar_spans(name, fraction, int(t * 30), after, t * 0.25))
            grid.put(d, col, r, [(f"{int(fraction * 100 + 1e-9):>4}%", MUTED)])
            if r < len(states):
                state = loaders.STATES[states[r]]
                frame = state.frames[int(t * 1000 / state.interval) % len(state.frames)]
                grid.put(d, 54, r, [(frame, ui._sample(t * 0.35, STOPS))])
                grid.put(d, 60, r, [(state.verb, FG)])
        frames.append(im)
    save(frames, os.path.join(OUT, "catalogue.gif"), CATALOGUE_STEP_MS, colours=64)


def main(argv: list[str]) -> int:
    wanted = set(argv)
    unknown = wanted - set(loaders.BARS) - set(loaders.STATES) - {"catalogue"}
    if unknown:
        print(f"error: no option named {', '.join(sorted(unknown))}", file=sys.stderr)
        return 2
    grid, small = Grid(30), Grid(20, leading=0.3)
    for name in loaders.BARS:
        if not wanted or name in wanted:
            render_bar(grid, name)
    for name in loaders.STATES:
        if not wanted or name in wanted:
            render_state(grid, name)
    if not wanted or "catalogue" in wanted:
        render_catalogue(small)
    print(f"wrote previews under {os.path.relpath(OUT, ROOT)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
