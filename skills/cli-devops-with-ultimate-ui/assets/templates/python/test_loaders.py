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

    def test_levels_are_the_documented_ones(self) -> None:
        levels = (loaders.BRIGHT, loaders.DIM, loaders.ALERT, loaders.OK, loaders.WARN, loaders.INFO)
        for name in loaders.BARS:
            for p in STEPS:
                for _, level in loaders.bar_cells(name, p, 26, tick=3, after=0.4):
                    self.assertIn(level, levels)

    def test_only_the_animals_use_the_status_levels(self) -> None:
        # A sober bar or a ramp follows the palette alone; ALERT is the scan line of `barcode`.
        for name in loaders.SOBER + loaders.RAMPS + loaders.PLAYFUL:
            for p in STEPS:
                for _, level in loaders.bar_cells(name, p, 26, tick=3, after=0.4):
                    self.assertIn(level, (loaders.BRIGHT, loaders.DIM, loaders.ALERT), name)

    def test_a_ramp_follows_the_rule_tqdm_uses(self) -> None:
        for name, chars in loaders.RAMP_CHARS.items():
            self.assertEqual(loaders.bar_text(name, 0.0, 20), chars[0] * 20, name)
            self.assertEqual(loaders.bar_text(name, 1.0, 20), chars[-1] * 20, name)
            self.assertLessEqual(set(loaders.bar_text(name, 0.37, 20)), set(chars), name)

    def test_progress_and_width_are_clamped(self) -> None:
        self.assertEqual(loaders.bar_text("classic", -3), loaders.bar_text("classic", 0))
        self.assertEqual(loaders.bar_text("classic", 7), loaders.bar_text("classic", 1))
        self.assertEqual(len(loaders.bar_text("classic", 0.5, width=2)), loaders.MIN_WIDTH)

    def test_the_four_tiers_cover_every_bar_once(self) -> None:
        tiers = loaders.SOBER + loaders.RAMPS + loaders.PLAYFUL + loaders.ZOO
        self.assertEqual(sorted(tiers), sorted(loaders.BARS))
        self.assertEqual(len(tiers), 46)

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


class Toys(unittest.TestCase):
    def test_a_frame_is_two_rows_of_the_fixed_width(self) -> None:
        for name in loaders.TOYS:
            for p in STEPS[::5]:
                for tick, after in ((0, 0.0), (17, 0.2), (64, 1.0)):
                    for unicode in (True, False):
                        rows = loaders.toy_rows(name, p, tick, after, unicode=unicode)
                        self.assertEqual(len(rows), 2, name)
                        for row in rows:
                            text = "".join(piece for piece, _ in row)
                            self.assertEqual(len(text), loaders.TOY_WIDTH, (name, p, text))
                            self.assertTrue(unicode or text.isascii(), (name, text))

    def test_a_still_frame_is_deterministic(self) -> None:
        for name in loaders.TOYS:
            self.assertEqual(loaders.toy_rows(name, 0.4, tick=5), loaders.toy_rows(name, 0.4, tick=5))

    def test_an_unknown_name_lists_the_valid_ones(self) -> None:
        with self.assertRaises(ValueError) as caught:
            loaders.toy_rows("nope", 0.5)
        self.assertIn("slinky", str(caught.exception))


class Effects(unittest.TestCase):
    TEXT = "Index ready, 42 files"

    def line(self, name: str, seconds: float, **kw: object) -> str:
        return "".join(piece for piece, _ in loaders.effect_cells(name, self.TEXT, seconds, **kw))

    def test_every_effect_ends_on_the_plain_text(self) -> None:
        for name in loaders.EFFECTS:
            total = loaders.effect_seconds(name, self.TEXT)
            self.assertGreater(total, 0, name)
            self.assertEqual(loaders.effect_cells(name, self.TEXT, total), [(self.TEXT, loaders.BRIGHT)], name)

    def test_a_moment_is_deterministic_and_never_far_wider_than_the_text(self) -> None:
        for name in loaders.EFFECTS:
            total = loaders.effect_seconds(name, self.TEXT)
            for i in range(20):
                s = total * i / 20
                self.assertEqual(self.line(name, s), self.line(name, s), name)
                # `slide` and `squeeze` start spread out, by at most the length of the text.
                self.assertLessEqual(len(self.line(name, s)), 2 * len(self.TEXT), name)

    def test_ascii_fallback_is_ascii(self) -> None:
        for name in loaders.EFFECTS:
            for i in range(10):
                s = loaders.effect_seconds(name, self.TEXT) * i / 10
                self.assertTrue(self.line(name, s, unicode=False).isascii(), name)

    def test_tones_are_the_documented_ones(self) -> None:
        for name in loaders.EFFECTS:
            for i in range(20):
                s = loaders.effect_seconds(name, self.TEXT) * i / 20
                for _, tone in loaders.effect_cells(name, self.TEXT, s):
                    if isinstance(tone, str):
                        self.assertIn(tone, (loaders.INVERSE, loaders.ALERT, loaders.INFO), name)
                    else:
                        self.assertTrue(0 < tone <= 1, (name, tone))

    def test_empty_text_and_unknown_names(self) -> None:
        self.assertEqual(loaders.effect_cells("decode", "", 0.1), [])
        with self.assertRaises(ValueError):
            loaders.effect_seconds("nope", "x")


RENDER = r"""
import time
import ui
from rich.progress import Task

def task(done):
    t = Task(1, "x", 10, 10 if done else 4, _get_time=time.monotonic)
    if done:
        t.finished_time = 1.0
    return t

for style in ("water", "battery", "bowling", "pies", "ducks"):
    bar = ui._ShapeBar(style, width=26)
    for done in (False, True):
        text = bar.render(task(done))
        assert text.cell_len == 26, (style, done, text.plain)
spin = ui._StateSpinner("searching")
assert spin.render(task(False)).cell_len == spin.render(task(True)).cell_len == 4
toy = ui.toy_frame("slinky", 0.5, still=True)
assert [len(line) for line in toy.plain.split("\n")] == [22, 22], toy.plain
assert ui.effect_frame("Index ready", "decode", 99).plain == "Index ready"
for name in ui.PALETTES:
    ui.use_palette(name)
    assert ui.bar_frame("smooth", 0.5, 26, still=True).cell_len == 26
    assert ui.theme["ok"] == "#6EE39C", "status roles do not move with the palette"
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
                "    for _ in range(3): p.advance(t)\n"
                "ui.reveal('Index ready', effect='decode')\n"
                "ui.window_title('Scoring 40%')\n")
        env = {k: v for k, v in os.environ.items() if k not in ("FORCE_COLOR", "COLORTERM")}
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, env=env,
                             capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout, "")
        self.assertNotIn("\x1b", out.stderr)
        self.assertNotIn("\r", out.stderr)
        self.assertIn("Searching the index", out.stderr)
        self.assertEqual(out.stderr.count("Index ready"), 1)


if __name__ == "__main__":
    unittest.main()
