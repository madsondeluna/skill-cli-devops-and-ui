"""Tests for the cards module. Copy next to cards.py and run with `pytest` or
`python -m unittest`. They hold what the module promises: a box keeps its
width whatever goes inside, a role is one of the documented ones, the ASCII
fallback is ASCII, and a picture is the same every time for the same state.
"""
from __future__ import annotations

import os
import subprocess
import sys
import unittest

import cards

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = {cards.FG, cards.STRONG, cards.MUTED, cards.BORDER, cards.ACCENT, cards.ACCENT2,
         cards.OK, cards.WARN, cards.ERR, cards.GRADIENT}
BRANCHES = ["main", "dark-mode", "fix/login-redirect", "fix/typo-in-readme", "feature/billing",
            "feature/search", "release/2.0", "experiment/new-nav"]
STEPS = [{"name": "npm install", "state": "done", "seconds": 2.4},
         {"name": "npm test", "state": "run", "seconds": 0.8}, {"name": "npm run build"}]
SESSION = ["> fix the login bug", "\u25cf Read auth.js", "\u25cf Read session.js",
           "  The token expires an hour early.", "\u25cf Edit auth.js", "\u25cf Run npm test"]


def every_picture(unicode: bool = True) -> dict[str, list]:
    return {
        "pick": cards.pick_rows(BRANCHES, at=2, query="f", title="Which branch", unicode=unicode),
        "steps": cards.steps_rows(STEPS, tick=3, unicode=unicode),
        "allow": cards.allow_rows("agent", "run a command", "git push origin main", at=1, unicode=unicode),
        "ask": cards.ask_rows("Which sign-in should I add?", ["Email and password", "Google"], at=2,
                              text="magic link", unicode=unicode),
        "meter": cards.meter_rows(percent=54, resets=8036, seconds=6, unicode=unicode,
                                  steps=[{"name": "Read auth.js", "percent": 2, "done": True},
                                         {"name": "Edit auth.js", "percent": 5}]),
        "cost": cards.meter_rows(cost=1.37, tokens=68200, seconds=41, unicode=unicode),
        "compact": cards.compact_rows(SESSION, "Login fixed, 12 tests pass", 0.5, unicode=unicode),
        "waves": cards.waves_rows(0.45, tick=40, width=40, height=8, unicode=unicode),
        "border": cards.border_rows(0.4, width=40, height=7, lines=["npm install"], unicode=unicode),
    }


def width(row: list) -> int:
    return sum(len(text) for text, _ in row)


class Pictures(unittest.TestCase):
    def test_roles_are_the_documented_ones_and_no_piece_is_empty(self) -> None:
        for name, rows in every_picture().items():
            for row in rows:
                for text, role in row:
                    self.assertIn(role, ROLES, name)
                    self.assertTrue(text, name)

    def test_ascii_fallback_is_ascii_at_the_same_width(self) -> None:
        full, fallback = every_picture(), every_picture(unicode=False)
        for name in full:
            self.assertEqual([width(r) for r in full[name]], [width(r) for r in fallback[name]], name)
            for line in cards.plain(fallback[name]):
                self.assertTrue(line.isascii(), (name, line))
            # No glyph is left without a transliteration.
            before = "".join(text for row in full[name] for text, _ in row)
            after = "".join(text for row in fallback[name] for text, _ in row)
            for a, b in zip(before, after):
                self.assertFalse(b == "?" and a != "?", (name, a))

    def test_a_picture_is_deterministic(self) -> None:
        self.assertEqual(every_picture(), every_picture())

    def test_a_box_keeps_its_width_whatever_goes_inside(self) -> None:
        long = "x" * 200
        for rows in (cards.allow_rows(long, long, long), cards.ask_rows(long + " " + long, [long], text=long, at=1),
                     cards.meter_rows(percent=100, resets=long, title=long, steps=[{"name": long}]),
                     cards.meter_rows(cost=123456.78, tokens=9e9), cards.border_rows(0.5, lines=[long])):
            boxed = [width(r) for r in rows if r and r[0][0][:1] in "\u256d\u2502\u2570\u250f\u2503\u2517"]
            self.assertEqual(len(set(boxed)), 1, cards.plain(rows))


class Pick(unittest.TestCase):
    def test_the_filter_and_the_pointer(self) -> None:
        lines = cards.plain(cards.pick_rows(BRANCHES, at=1, query="fix"))
        self.assertEqual(lines[0], "/ fix")
        self.assertEqual(lines[2], "\u276f fix/typo-in-readme")
        self.assertEqual(lines[-1], "2 of 2")
        self.assertEqual(cards.plain(cards.pick_rows(BRANCHES, query="zzz"))[-1], "nothing matches")

    def test_the_window_follows_the_choice_and_stays_in_range(self) -> None:
        rows = cards.pick_rows(BRANCHES, at=99, height=3)
        self.assertEqual(len(rows), 1 + 3 + 1)
        self.assertEqual(cards.plain(rows)[-2], "\u276f experiment/new-nav")


class Steps(unittest.TestCase):
    def test_the_last_row_counts_or_says_where_it_stopped(self) -> None:
        self.assertEqual(cards.plain(cards.steps_rows(STEPS))[-1], "1 of 3 steps")
        done = [dict(s, state="done", seconds=1.0) for s in STEPS]
        self.assertEqual(cards.plain(cards.steps_rows(done))[-1], "3 steps in 3.0s")
        failed = [STEPS[0], dict(STEPS[1], state="fail"), STEPS[2]]
        rows = cards.steps_rows(failed)
        self.assertEqual(cards.plain(rows)[-1], "Stopped at step 2 of 3")
        self.assertEqual(rows[1][0], ("\u2717 ", cards.ERR))


class Meter(unittest.TestCase):
    def test_the_level_follows_the_share_of_the_plan(self) -> None:
        for percent, role in ((10, cards.OK), (50, cards.OK), (51, cards.WARN), (80, cards.WARN), (81, cards.ERR)):
            digits = cards.meter_rows(percent=percent)[2]
            self.assertEqual(digits[1][1], role, percent)

    def test_money_and_time(self) -> None:
        self.assertIn("resets in 2 h 13 m", "\n".join(cards.plain(cards.meter_rows(percent=5, resets=8036))))
        self.assertIn("68.2k tokens", "\n".join(cards.plain(cards.meter_rows(cost=1, tokens=68200))))


class Compact(unittest.TestCase):
    def test_the_height_is_fixed_and_it_ends_on_the_summary(self) -> None:
        for i in range(11):
            self.assertEqual(len(cards.compact_rows(SESSION, "Login fixed", i / 10)), len(SESSION) + 3)
        lines = cards.plain(cards.compact_rows(SESSION, "Login fixed", 1.0))
        self.assertTrue(lines[0].startswith("Compacted"))
        self.assertEqual(lines[2], "\u25cf Login fixed")
        self.assertTrue(lines[0].endswith("8%"))


class Blocks(unittest.TestCase):
    def test_waves_and_border_are_exactly_the_size_asked(self) -> None:
        for p in (0.0, 0.3, 1.0):
            for w, h in ((20, 5), (43, 8), (60, 12)):
                for rows in (cards.waves_rows(p, tick=11, width=w, height=h), cards.border_rows(p, w, h)):
                    self.assertEqual(len(rows), h)
                    self.assertEqual({width(r) for r in rows}, {w})

    def test_the_border_bar_grows_clockwise_and_turns_to_the_error_role(self) -> None:
        self.assertNotIn(cards.GRADIENT, {role for row in cards.border_rows(0.0) for _, role in row})
        self.assertNotIn(cards.BORDER, {role for row in cards.border_rows(1.0) for _, role in row})
        self.assertEqual(cards.border_rows(0.2)[0][0][1], cards.GRADIENT)
        self.assertIn(cards.ERR, {role for row in cards.border_rows(0.5, failed=True) for _, role in row})

    def test_the_percent_is_written_in_the_water(self) -> None:
        self.assertIn("45%", "\n".join(cards.plain(cards.waves_rows(0.45))))


class ThroughTheTemplate(unittest.TestCase):
    def test_ui_turns_rows_into_one_renderable(self) -> None:
        if not os.path.exists(os.path.join(HERE, "ui.py")):
            self.skipTest("ui.py is not next to this file")
        code = ("import ui, cards\n"
                "rows = cards.allow_rows('agent', 'run a command', 'git push origin main')\n"
                "text = ui.picture(rows, phase=0.0)\n"
                "assert text.plain.split('\\n') == [''.join(t for t, _ in r) for r in rows]\n"
                "ui.err.print(text)\n")
        env = {k: v for k, v in os.environ.items() if k not in ("FORCE_COLOR", "COLORTERM")}
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, env=env, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertNotIn("\x1b", out.stderr)
        self.assertIn("Always allow", out.stderr)


if __name__ == "__main__":
    unittest.main()
