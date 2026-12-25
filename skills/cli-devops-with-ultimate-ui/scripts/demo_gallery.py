#!/usr/bin/env python3
"""Render every component of the Python template so the identity can be seen.

Usage:
  python scripts/demo_gallery.py            # full gallery, animated on a TTY
  python scripts/demo_gallery.py --json     # data path only (what a pipe gets)
  python scripts/demo_gallery.py --fast     # no sleeps (for check_cli.py)
  python scripts/demo_gallery.py --loaders  # catalogue of bar styles and state spinners
  python scripts/demo_gallery.py --palettes # the ten palettes, side by side
  python scripts/demo_gallery.py --cards    # lists, checklists, agent cards, meters
  python scripts/demo_gallery.py --palette cobalt   # any of the above in another palette
  python scripts/demo_gallery.py --version

Also serves as the reference implementation of a "script" archetype CLI:
banner on stderr, progress on stderr, result table on stdout, --json.
"""
from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "assets", "templates", "python"))
os.environ.setdefault("CLI_TOOL_NAME", "gallery")

import ui  # noqa: E402
from rich.table import Table  # noqa: E402
from rich.tree import Tree  # noqa: E402

EXAMPLES = """examples:
  gallery                 render the full gallery
  gallery --json          machine readable summary
  gallery --fast | cat    what a pipe receives (no ANSI)
  gallery --loaders       every bar style and state spinner, moving
  gallery --palettes      the ten palettes, side by side
  gallery --cards         lists, checklists, agent cards and meters
  gallery --palette dusk  the gallery in another palette
"""

CATALOGUE_SECONDS = 12.0


def _catalogue_frame(loaders, elapsed: float | None):
    """Every bar style and state spinner as one renderable.

    `elapsed` drives a looping run of each bar; None gives the still that is
    left in the scrollback, every bar at the same fraction so they compare.
    """
    from rich.console import Group
    from rich.text import Text

    still = elapsed is None
    cycle = 0.62 if still else (elapsed / 6.0) % 1.2
    fraction, done = min(1.0, cycle), cycle >= 1.0
    grid = Table.grid(padding=(0, 2))
    for _ in range(5):
        grid.add_column(no_wrap=True)
    states = list(loaders.STATES)
    tiers = (("sober", loaders.SOBER), ("ramps", loaders.RAMPS), ("playful", loaders.PLAYFUL), ("zoo", loaders.ZOO))
    rows = [(tier, name) for tier, names in tiers for name in names]
    firsts = {names[0] for _, names in tiers}
    for i, (tier, name) in enumerate(rows):
        label = Text(tier if name in firsts else "", style="muted")
        cells = [label, Text(name, style="fg"),
                 ui.bar_frame(name, fraction, 26, done=done, still=still)]
        if i < len(states):
            cells += [ui.state_frame(states[i], still=still), Text(states[i], style="fg")]
        else:
            cells += [Text(""), Text("")]
        grid.add_row(*cells)
    head = Table.grid(padding=(0, 2))
    head.add_row(Text("bar styles  ui.progress(style=...)", style="accent2"),
                 Text("state spinners  ui.status(msg, state=...)", style="accent2"))
    toys = Table.grid(padding=(0, 3))
    for start in (0, 5):
        toys.add_row(*[Group(ui.toy_frame(name, fraction, done=done, still=still), Text(name, style="muted"))
                       for name in list(loaders.TOYS)[start:start + 5]])
    return Group(head, Text(""), grid, Text(""),
                 Text("two-line states  ui.toy_frame(name, fraction)", style="accent2"), Text(""), toys)


def palettes_frame(elapsed: float | None):
    """Every palette on one row: gradient, a bar, a spinner, the three identity roles."""
    from rich.text import Text

    still = elapsed is None
    fraction = 0.62 if still else min(1.0, (elapsed / 6.0) % 1.2)
    grid = Table.grid(padding=(0, 2))
    for name in ui.PALETTES:
        roles = ui._roles(name)
        sample = Text()
        for role in ("accent", "accent2", "teal"):
            sample.append(role + " ", style=roles[role])
        grid.add_row(Text(name, style="fg"),
                     ui.gradient_text(ui.G["rule"] * 14, phase=0.0 if still else elapsed * 0.25, style="", palette=name),
                     ui.bar_frame("smooth", fraction, 20, still=still, palette=name),
                     ui.state_frame("searching", still=still, palette=name), sample)
    return grid


def cards_frame(tick: int):
    """One of each picture from cards.py, in the active palette."""
    import cards
    from rich.console import Group
    from rich.text import Text

    branches = ["main", "dark-mode", "fix/login-redirect", "feature/billing", "feature/search"]
    steps = [{"name": "npm install", "state": "done", "seconds": 2.4},
             {"name": "npm test", "state": "run", "seconds": 0.8}, {"name": "npm run build"}]
    session = ["> fix the login bug", "\u25cf Read auth.js", "\u25cf Edit auth.js", "\u25cf Run npm test"]
    u, phase = ui.env.unicode, tick / 30 * 0.25
    left = Table.grid()
    for title, rows in (
            ("pick_rows", cards.pick_rows(branches, at=2, title="Which branch", height=5, unicode=u)),
            ("steps_rows", cards.steps_rows(steps, tick=tick // 3, unicode=u)),
            ("compact_rows", cards.compact_rows(session, "Login fixed, 12 tests pass", 0.5, unicode=u)),
            ("border_rows", cards.border_rows(0.4, 43, 5, ["npm install"], unicode=u))):
        left.add_row(Group(Text(title, style="accent2"), ui.picture(rows, phase), Text("")))
    right = Table.grid()
    for title, rows in (
            ("allow_rows", cards.allow_rows("agent", "run a command", "git push origin main", at=1, unicode=u)),
            ("ask_rows", cards.ask_rows("Which sign-in should I add?", ["Email and password", "Google"], at=0, unicode=u)),
            ("meter_rows", cards.meter_rows(percent=54, resets=8036, seconds=6, unicode=u)),
            ("waves_rows", cards.waves_rows(0.45, tick=tick, width=41, height=6, unicode=u))):
        right.add_row(Group(Text(title, style="accent2"), ui.picture(rows, phase), Text("")))
    if ui.err.width < 92:  # two columns need 43 + 4 + 41 cells
        return Group(left, right)
    both = Table.grid(padding=(0, 4))
    both.add_row(left, right)
    return both


def play(frame, fast: bool) -> None:
    """Show a frame function on stderr: moving on a terminal, one still otherwise."""
    from rich.live import Live

    if fast or not ui.env.animate:
        ui.err.print(frame(None))
        return
    start = time.monotonic()
    with Live(frame(0.0), console=ui.err, refresh_per_second=15) as live:
        while (elapsed := time.monotonic() - start) < CATALOGUE_SECONDS:
            live.update(frame(elapsed))
            time.sleep(1 / 15)
        live.update(frame(None))


def catalogue(fast: bool) -> None:
    """Show the loaders on stderr: moving on a terminal, one still otherwise."""
    import loaders
    from rich.live import Live

    if fast or not ui.env.animate:
        ui.err.print(_catalogue_frame(loaders, None))
        return
    start = time.monotonic()
    with Live(_catalogue_frame(loaders, 0.0), console=ui.err, refresh_per_second=15) as live:
        while (elapsed := time.monotonic() - start) < CATALOGUE_SECONDS:
            live.update(_catalogue_frame(loaders, elapsed))
            time.sleep(1 / 15)
        live.update(_catalogue_frame(loaders, None))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gallery", description="cli-devops-with-ultimate-ui component gallery.",
        epilog=EXAMPLES, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true", help="emit a JSON summary on stdout")
    parser.add_argument("--color", choices=["auto", "always", "never"], default="auto",
                        help="color output (default auto: TTY and NO_COLOR decide)")
    parser.add_argument("--fast", action="store_true", help="skip sleeps and animation")
    parser.add_argument("--loaders", action="store_true",
                        help="show every bar style and state spinner, then exit")
    parser.add_argument("--palettes", action="store_true", help="show the ten palettes, then exit")
    parser.add_argument("--cards", action="store_true", help="show the eight pictures, then exit")
    parser.add_argument("--palette", choices=ui.PALETTES, default=None, metavar="NAME",
                        help="identity colours, aurora by default")
    parser.add_argument("--version", action="version", version="gallery 1.2.0")
    args = ui.parse_args(parser, argv)  # exit 2 with a hint on usage errors
    ui.apply_color_flag(args.color)
    if args.palette:
        ui.use_palette(args.palette)
    ui.install_signal_handlers()
    if args.fast:
        os.environ["GALLERY_NO_ANIMATION"] = "1"

    delay = 0.0 if args.fast else 0.05
    items = [("AMPidentifier", 1240, "ok"), ("decryptAMP", 388, "ok"),
             ("LAMELLA", 97, "warn"), ("ELROND", 0, "err")]
    data = {"tool": "gallery", "items": [dict(name=n, count=c, status=s) for n, c, s in items]}

    if args.loaders:
        import loaders
        names = {"tool": "gallery",
                 "bar_styles": {"sober": list(loaders.SOBER), "ramps": list(loaders.RAMPS),
                                "playful": list(loaders.PLAYFUL), "zoo": list(loaders.ZOO)},
                 "state_spinners": list(loaders.STATES), "two_line_states": list(loaders.TOYS),
                 "text_effects": list(loaders.EFFECTS)}
        if args.json:
            ui.emit(names, as_json=True)
            return 0
        catalogue(args.fast)
        return 0

    if args.palettes:
        if args.json:
            ui.emit({"tool": "gallery", "palettes": list(ui.PALETTES), "active": ui.PALETTE}, as_json=True)
            return 0
        play(palettes_frame, args.fast)
        return 0

    if args.cards:
        if args.json:
            ui.emit({"tool": "gallery", "pictures": ["pick", "steps", "allow", "ask", "meter", "compact",
                                                     "waves", "border"]}, as_json=True)
            return 0
        play(lambda elapsed: cards_frame(0 if elapsed is None else int(elapsed * 30)), args.fast)
        return 0

    if args.json:
        ui.emit(data, as_json=True)
        return 0

    # 1. banner: ASCII art title, animated slogan, general options
    ui.banner(
        "cli-devops",
        "terminal tools that read well and pipe cleanly",
        options=[("gallery", "render every component"),
                 ("--json", "machine readable summary"),
                 ("--color", "auto, always or never"),
                 ("--help", "usage and examples")],
        reveal_ms=0 if args.fast else 1200,
    )

    # 2. status spinner
    with ui.status("Scanning peptide libraries"):
        time.sleep(delay * 6)

    # 3. progress with gradient tinted fill
    with ui.progress() as prog:
        task = prog.add_task("Scoring sequences", total=40)
        for _ in range(40):
            time.sleep(delay)
            prog.advance(task)

    # 4. messages
    ui.ok("4 libraries processed")
    ui.warn("LAMELLA returned fewer hits than expected")
    ui.info("results cached in ~/.cache/gallery")

    # 5. data on stdout: table on a TTY, JSON when piped
    table = Table(title=None, border_style="border", header_style="accent2",
                  show_edge=False, pad_edge=False, expand=False)
    table.add_column("library", style="fg")
    table.add_column("hits", justify="right", style="fg")
    table.add_column("status")
    for name, count, st in items:
        glyph = ui.G["ok" if st == "ok" else "warn" if st == "warn" else "err"]
        table.add_row(name, str(count), f"[{st}]{glyph} {st}[/]")
    ui.emit(data, renderable=table)

    # 6. tree and panel (stderr chrome, shown only on a TTY)
    if ui.env.stdout_tty:
        tree = Tree("[accent]results/[/]", guide_style="dim")
        run = tree.add("[fg]run_2026-09-06/[/]")
        run.add("[muted]scores.tsv[/]")
        run.add("[muted]summary.json[/]")
        ui.console.print(tree)
        ui.console.print(ui.panel("Next: [accent]gallery --json | jq '.items[]'[/]",
                                  title="next step"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
