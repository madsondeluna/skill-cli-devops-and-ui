"""Tests for the ui module. Copy next to ui.py and run with `pytest` or
`python -m unittest`. They exercise the three things that break in the wild:
environment detection, the data path, and the gradient fallback.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

PROBE = (
    "import ui, json; e = ui.env; "
    "print(json.dumps(dict(color=e.color, depth=e.depth, animate=e.animate, unicode=e.unicode)))"
)


def probe(**env: str) -> dict:
    """Import ui in a subprocess (detection happens at import) and return Env."""
    clean = {k: v for k, v in os.environ.items() if k not in ("NO_COLOR", "FORCE_COLOR", "CI", "COLORTERM")}
    clean.update(env)
    out = subprocess.run([sys.executable, "-c", PROBE], cwd=HERE, env=clean,
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


class EnvDetection(unittest.TestCase):
    def test_piped_has_no_color_and_no_animation(self) -> None:
        e = probe(TERM="xterm-256color")
        self.assertFalse(e["color"])      # stdout is a pipe in subprocess.run
        self.assertFalse(e["animate"])

    def test_no_color_wins_over_colorterm(self) -> None:
        e = probe(NO_COLOR="1", COLORTERM="truecolor", FORCE_COLOR="")
        self.assertEqual(e["depth"], 0)

    def test_force_color_sets_depth(self) -> None:
        e = probe(FORCE_COLOR="3")
        self.assertEqual(e["depth"], 16_777_216)
        e = probe(FORCE_COLOR="2")
        self.assertEqual(e["depth"], 256)

    def test_ascii_escape_hatch(self) -> None:
        e = probe(TOOL_ASCII="1", LANG="C.UTF-8")
        self.assertFalse(e["unicode"])


class Palettes(unittest.TestCase):
    def run_ui(self, code: str, **env: str) -> str:
        clean = {k: v for k, v in os.environ.items() if k not in ("NO_COLOR", "FORCE_COLOR", "CI", "COLORTERM")}
        clean.update(env)
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, env=clean,
                             capture_output=True, text=True, check=True)
        return out.stdout.strip()

    def test_the_environment_picks_a_palette_and_an_unknown_name_is_ignored(self) -> None:
        code = "import ui; print(ui.PALETTE, ui.theme['accent'])"
        self.assertEqual(self.run_ui(code, FORCE_COLOR="3", TOOL_PALETTE="cobalt"), "cobalt #7F9BFF")
        self.assertEqual(self.run_ui(code, FORCE_COLOR="3", TOOL_PALETTE="nope"), "aurora #6FA3FF")

    def test_a_palette_moves_the_identity_roles_and_nothing_else(self) -> None:
        code = ("import ui, json; base = dict(ui.theme); out = {}\n"
                "for name in ui.PALETTES:\n"
                "    ui.use_palette(name)\n"
                "    out[name] = sorted(k for k in base if ui.theme[k] != base[k])\n"
                "print(json.dumps(out))")
        moved = json.loads(self.run_ui(code, FORCE_COLOR="3"))
        self.assertEqual(moved.pop("aurora"), [])
        for name, roles in moved.items():
            self.assertTrue(set(roles) <= {"accent", "accent2", "teal"}, (name, roles))
            self.assertIn("accent", roles, name)

    def test_a_palette_survives_every_color_depth(self) -> None:
        code = ("import ui\n"
                "for name in ui.PALETTES:\n"
                "    ui.use_palette(name)\n"
                "    assert ui.gradient_text('banner').plain == 'banner'\n"
                "    ui.err.print('[accent]x[/]')\n"
                "print('ok')")
        for depth in ("0", "1", "2", "3"):
            self.assertEqual(self.run_ui(code, FORCE_COLOR=depth), "ok", depth)

    def test_an_unknown_palette_lists_the_valid_ones(self) -> None:
        code = ("import ui\n"
                "try:\n    ui.use_palette('nope')\n"
                "except ValueError as e:\n    print('graphite' in str(e))")
        self.assertEqual(self.run_ui(code), "True")

    def test_the_template_and_theme_json_carry_the_same_palettes(self) -> None:
        # assets/theme.json is the source for the other stacks. The file exists
        # in the skill tree only; a vendored copy skips this.
        path = os.path.join(HERE, "..", "..", "theme.json")
        if not os.path.exists(path):
            self.skipTest("theme.json is not next to a vendored copy")
        with open(path, encoding="utf-8") as fh:
            shared = {k: v for k, v in json.load(fh)["palettes"].items() if not k.startswith("_")}
        code = "import ui, json; print(json.dumps({k: list(map(list, v)) for k, v in ui._PALETTE_ROWS.items()}))"
        rows = json.loads(self.run_ui(code))
        self.assertEqual(list(shared), list(rows))
        for name, row in rows.items():
            p = shared[name]
            self.assertEqual([p["gradient_dark"], p["gradient_light"], [int(n) for n in p["gradient_256"]]], row[:3], name)
            for mode, values in zip(("dark", "light", "c256", "c16"), row[3:]):
                self.assertEqual([str(v) for v in p[mode].values()], [str(v) for v in values], (name, mode))
                self.assertEqual(list(p[mode]), ["accent", "accent2", "teal"])

    def test_every_recipe_names_things_that_exist(self) -> None:
        path = os.path.join(HERE, "..", "..", "theme.json")
        if not os.path.exists(path) or not os.path.exists(os.path.join(HERE, "loaders.py")):
            self.skipTest("theme.json or loaders.py is not next to a vendored copy")
        import loaders
        with open(path, encoding="utf-8") as fh:
            combos = json.load(fh)["combinations"]
        names = json.loads(self.run_ui("import ui, json; print(json.dumps(list(ui.PALETTES)))"))
        self.assertEqual(sorted(r["palette"] for r in combos["recipes"]), sorted(names))
        for r in combos["recipes"]:
            self.assertIn(r["bar"], loaders.SOBER + loaders.RAMPS, r["name"])
            self.assertIn(r["state"], loaders.STATES, r["name"])
            self.assertIn(r["effect"], loaders.EFFECTS, r["name"])
        for name, others in combos["pairs"].items():
            if not name.startswith("_"):
                self.assertTrue({name, *others} <= set(names), name)
                self.assertNotIn(name, others)


class DataPath(unittest.TestCase):
    def test_emit_json_is_compact_and_sorted(self) -> None:
        code = "import ui; ui.emit({'b': 1, 'a': [1, 2]}, as_json=True)"
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout, '{"a":[1,2],"b":1}\n')
        self.assertEqual(out.stderr, "")

    def test_gradient_falls_back_to_plain_when_no_color(self) -> None:
        code = ("import ui; t = ui.gradient_text('banner'); "
                "print(len(t.plain), sum(1 for s in t.spans if s.style))")
        clean = {k: v for k, v in os.environ.items() if k != "FORCE_COLOR"}
        clean["NO_COLOR"] = "1"
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, env=clean, capture_output=True, text=True, check=True)
        length, spans = out.stdout.split()
        self.assertEqual(length, "6")
        self.assertLessEqual(int(spans), 1)  # one style for the whole word, no per char spans


class Suggestions(unittest.TestCase):
    def test_near_miss_is_suggested(self) -> None:
        code = ("import ui; print(ui.did_you_mean('--colour', "
                "['--color', '--json', '--help']))")
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True,
                             text=True, check=True)
        self.assertEqual(out.stdout.strip(), "--color")

    def test_far_miss_returns_none(self) -> None:
        code = "import ui; print(ui.did_you_mean('--zzzz', ['--color', '--json']))"
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True,
                             text=True, check=True)
        self.assertEqual(out.stdout.strip(), "None")


class ThinkingIndicator(unittest.TestCase):
    def test_line_has_all_five_parts(self) -> None:
        code = ("import ui; l = ui._ThinkingLine(counter=lambda: '7k tokens'); "
                "print(l.render().plain)")
        clean = {k: v for k, v in os.environ.items() if k != "NO_COLOR"}
        clean["FORCE_COLOR"] = "3"
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, env=clean,
                             capture_output=True, text=True, check=True)
        line = out.stdout.strip()
        self.assertIn("Thinking", line)          # verb
        self.assertIn("0s", line)                # elapsed
        self.assertIn("7k tokens", line)         # counter
        self.assertIn("esc to interrupt", line)  # way out

    def test_non_animated_path_prints_two_lines(self) -> None:
        code = ("import ui\n"
                "with ui.thinking(done='finished'):\n"
                "    pass\n")
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True,
                             text=True, check=True)
        self.assertEqual(len(out.stderr.strip().splitlines()), 2)
        self.assertEqual(out.stdout, "")  # chrome never touches stdout


class BannerArt(unittest.TestCase):
    def test_shadow_font_is_used_when_it_fits(self) -> None:
        code = "import ui; a = ui.ascii_art('cli'); print(len(a), max(len(r) for r in a))"
        clean = dict(os.environ, LANG="C.UTF-8", COLUMNS="120", FORCE_COLOR="3")
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, env=clean,
                             capture_output=True, text=True, check=True)
        rows, width = out.stdout.split()
        self.assertEqual(rows, "6")      # shadow font height
        self.assertGreater(int(width), 12)

    def test_degrades_to_one_line_on_narrow_terminal(self) -> None:
        code = "import ui; print(ui.ascii_art('averylongtoolname'))"
        clean = dict(os.environ, LANG="C.UTF-8", COLUMNS="40", FORCE_COLOR="3")
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, env=clean,
                             capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout.strip(), "['AVERYLONGTOOLNAME']")

    def test_sweep_has_a_soft_peak_that_wraps(self) -> None:
        code = ("import ui; print(round(ui._shimmer_at(0.5, 0.5), 3), "
                "round(ui._shimmer_at(0.0, 0.99), 3), round(ui._shimmer_at(0.0, 0.5), 3))")
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True,
                             text=True, check=True)
        peak, wrapped, far = (float(v) for v in out.stdout.split())
        self.assertEqual(peak, 1.0)          # centre is full intensity
        self.assertGreater(wrapped, 0.9)     # wraps across the seam
        self.assertLess(far, 0.01)           # falls off to nothing


if __name__ == "__main__":
    unittest.main()
