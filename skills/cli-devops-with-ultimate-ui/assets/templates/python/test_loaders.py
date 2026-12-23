"""Tests for the loaders module. Copy next to loaders.py and run with `pytest`
or `python -m unittest`. They hold the three promises the module makes: a
frame is always exactly as wide as asked, a spinner never changes width between
frames, and the ASCII fallback is ASCII.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

import loaders

HERE = os.path.dirname(os.path.abspath(__file__))
WIDTHS = (10, 20, 26, 33, 40)
STEPS = [i / 50 for i in range(51)]


class Bars(unittest.TestCase):
    def test_every_frame_is_exactly_the_width_asked(self) -> None:
        for name in loaders.BARS:
            for width in WIDTHS:
                for p in STEPS:
                    for tick, after in ((0, 0.0), (17, 0.2), (64, 1.0)):
                        frame = loaders.bar_text(name, p, width, tick, after)
                        self.assertEqual(len(frame), width, (name, width, p, frame))

    def test_ascii_fallback_is_ascii_and_keeps_the_width(self) -> None:
        for name in loaders.BARS:
            for p in STEPS:
                frame = loaders.bar_text(name, p, 26, tick=9, after=0.5, unicode=False)
                self.assertTrue(frame.isascii(), (name, frame))
                self.assertEqual(len(frame), 26)

    def test_a_still_frame_is_deterministic(self) -> None:
        for name in loaders.BARS:
            self.assertEqual(loaders.bar_cells(name, 0.4, 26, tick=5), loaders.bar_cells(name, 0.4, 26, tick=5))

    def test_levels_are_the_three_documented_ones(self) -> None:
        for name in loaders.BARS:
            for p in STEPS:
                for _, level in loaders.bar_cells(name, p, 26, tick=3, after=0.4):
                    self.assertIn(level, (loaders.BRIGHT, loaders.DIM, loaders.ALERT))

    def test_progress_and_width_are_clamped(self) -> None:
        self.assertEqual(loaders.bar_text("classic", -3), loaders.bar_text("classic", 0))
        self.assertEqual(loaders.bar_text("classic", 7), loaders.bar_text("classic", 1))
        self.assertEqual(len(loaders.bar_text("classic", 0.5, width=2)), loaders.MIN_WIDTH)

    def test_the_two_tiers_cover_every_bar_once(self) -> None:
        self.assertEqual(sorted(loaders.SOBER + loaders.PLAYFUL), sorted(loaders.BARS))

    def test_an_unknown_name_lists_the_valid_ones(self) -> None:
        with self.assertRaises(ValueError) as caught:
            loaders.bar_cells("nope", 0.5)
        self.assertIn("smooth", str(caught.exception))


class States(unittest.TestCase):
    def test_frames_of_one_state_share_a_width(self) -> None:
        for name, state in loaders.STATES.items():
            for unicode in (True, False):
                frames = loaders.state_frames(name, unicode=unicode)
                self.assertEqual(len({len(f) for f in frames}), 1, name)
                self.assertEqual(len(frames[0]), len(state.frames[0]), name)

    def test_ascii_frames_are_ascii_with_no_unmapped_glyph(self) -> None:
        for name in loaders.STATES:
            for frame in loaders.state_frames(name, unicode=False):
                self.assertTrue(frame.isascii(), (name, frame))
                self.assertNotIn("?", frame, name)

    def test_every_state_has_a_verb_and_a_sane_interval(self) -> None:
        for name, state in loaders.STATES.items():
            self.assertTrue(state.verb and state.verb[0].isupper(), name)
            self.assertTrue(80 <= state.interval <= 500, name)

    def test_the_language_neutral_copy_matches(self) -> None:
        # assets/spinners.json carries the same states for the other stacks.
        # The file exists in the skill tree only; a vendored copy skips this.
        path = os.path.join(HERE, "..", "..", "spinners.json")
        if not os.path.exists(path):
            self.skipTest("spinners.json is not next to a vendored copy")
        with open(path, encoding="utf-8") as fh:
            shared = json.load(fh)["states"]
        self.assertEqual(sorted(shared), sorted(loaders.STATES))
        for name, state in loaders.STATES.items():
            self.assertEqual(shared[name]["verb"], state.verb)
            self.assertEqual(shared[name]["interval"], state.interval)
            self.assertEqual(tuple(shared[name]["frames"]), state.frames)
            self.assertEqual(tuple(shared[name]["ascii"]), loaders.state_frames(name, unicode=False))


RENDER = r"""
import time
import ui
from rich.progress import Task

def task(done):
    t = Task(1, "x", 10, 10 if done else 4, _get_time=time.monotonic)
    if done:
        t.finished_time = 1.0
    return t

for style in ("water", "battery", "bowling"):
    bar = ui._ShapeBar(style, width=26)
    for done in (False, True):
        text = bar.render(task(done))
        assert text.cell_len == 26, (style, done, text.plain)
spin = ui._StateSpinner("searching")
assert spin.render(task(False)).cell_len == spin.render(task(True)).cell_len == 4
try:
    ui._ShapeBar("nope")
except ValueError:
    print("ok")
"""


class ThroughTheTemplate(unittest.TestCase):
    def test_ui_draws_shapes_and_states_at_a_fixed_width(self) -> None:
        if not os.path.exists(os.path.join(HERE, "ui.py")):
            self.skipTest("ui.py is not next to this file")
        env = {k: v for k, v in os.environ.items() if k not in ("NO_COLOR", "CI")}
        env.update(FORCE_COLOR="3", LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8")
        out = subprocess.run([sys.executable, "-c", RENDER], cwd=HERE, env=env,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.strip(), "ok")

    def test_piped_status_and_progress_stay_plain(self) -> None:
        if not os.path.exists(os.path.join(HERE, "ui.py")):
            self.skipTest("ui.py is not next to this file")
        code = ("import ui\n"
                "with ui.status('Searching the index', state='searching'): pass\n"
                "with ui.progress(style='water') as p:\n"
                "    t = p.add_task('Scoring', total=3)\n"
                "    for _ in range(3): p.advance(t)\n")
        env = {k: v for k, v in os.environ.items() if k not in ("FORCE_COLOR", "COLORTERM")}
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, env=env,
                             capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout, "")
        self.assertNotIn("\x1b", out.stderr)
        self.assertNotIn("\r", out.stderr)
        self.assertIn("Searching the index", out.stderr)


if __name__ == "__main__":
    unittest.main()
