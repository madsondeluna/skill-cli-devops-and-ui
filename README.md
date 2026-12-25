# cli-devops-with-ultimate-ui

A Claude skill for building and reviewing command line tools and terminal user
interfaces that are robust (pipe safe, CI safe, scriptable, typed, tested) and
visually excellent (animated gradients in ten palettes, spinners, progress
bars, text effects, panels, launchers, agent cards, streaming output), in the style of Claude Code,
Gemini CLI, Crush and lazygit.

The two goals are not in tension. The same discipline that makes output pipe
safe is what lets visual polish be applied without breaking anything.

```
 ██████╗██╗     ██╗    ██████╗ ███████╗██╗   ██╗ ██████╗ ██████╗ ███████╗
██╔════╝██║     ██║    ██╔══██╗██╔════╝██║   ██║██╔═══██╗██╔══██╗██╔════╝
██║     ██║     ██║    ██║  ██║█████╗  ██║   ██║██║   ██║██████╔╝███████╗
██║     ██║     ██║    ██║  ██║██╔══╝  ╚██╗ ██╔╝██║   ██║██╔═══╝ ╚════██║
╚██████╗███████╗██║    ██████╔╝███████╗ ╚████╔╝ ╚██████╔╝██║     ███████║
 ╚═════╝╚══════╝╚═╝    ╚═════╝ ╚══════╝  ╚═══╝   ╚═════╝ ╚═╝     ╚══════╝
                   
```

## Install

The package is a folder with `SKILL.md` at its root, the Agent Skills format,
which every agent below reads. One `make` target per destination:

| Agent | Command | Where it lands |
| --- | --- | --- |
| Claude Code | `make install` | `~/.claude/skills/cli-devops-with-ultimate-ui` |
| Codex | `make install-codex` | `~/.agents/skills/cli-devops-with-ultimate-ui` |
| Gemini CLI | `make install-gemini` | linked through `gemini skills link` |
| Claude.ai | `make package`, then upload | Settings, Capabilities, Skills, Upload skill |

```
make install          # Claude Code
make verify-install   # fails when the installed copy has drifted from this tree
make install-all      # Claude Code and Codex in one go
```

A skill that lives only in this repository is not available to any of them. If
an agent names the skill and then cannot load it, the installed copy is missing
or stale, and `make install` is the fix. `make verify-install` is what tells
the two apart.

### Codex

Codex searches, by scope: `$CWD/.agents/skills`, `$CWD/../.agents/skills`,
`$REPO_ROOT/.agents/skills`, `$HOME/.agents/skills`, `/etc/codex/skills`, then
its bundled set. `make install-codex` writes the home scope. For one repository
only, copy the folder into that repository's `.agents/skills/` instead.

### Gemini CLI

```
gemini skills link $(pwd)/skills/cli-devops-with-ultimate-ui   # tracks this tree
gemini skills install https://github.com/madsondeluna/skill-cli-devops-and-ui
gemini skills list
```

`link` follows the working tree, so an edit here is live in the next session;
`install` takes a copy from the git URL. `make install-gemini` runs the link
form.

### Antigravity

Antigravity reads the same `SKILL.md` format. Its bundled skills sit in
`~/.gemini/antigravity-cli/builtin/skills/`, one folder each, with the same
`name` and `description` frontmatter this package uses. Place the folder in the
skills directory your version reads, alongside the built-in set.

### Claude.ai

```
make package        # writes dist/cli-devops-with-ultimate-ui.skill
```

Settings, Capabilities, Skills, Upload skill.

Then ask for a CLI. The skill triggers on requests to create, review or polish
any command line tool, TUI, REPL, agent console, progress bar, banner, help
text or exit code handling, and on argument parser work in argparse, click,
typer, cobra, clap, commander or oclif.

## Two modes

**Build mode**, for a new tool: everything in the skill is a default to apply.

**Audit mode**, for a tool that already exists and works: the skill is a lens,
not a rewrite. It reads and runs, reports what could improve and what is
missing, and proposes patches the user chooses to apply. Working behavior is
treated as a specification even where the skill would have chosen otherwise,
because scripts and pipelines depend on it. Findings are ranked by what they
cost the user, and what was verified correct is stated explicitly.

## What is inside

The skill carries both halves of a command line tool. Behaviour: subcommand
shape, option syntax, defaults, prompts, help, error messages and exit codes,
streams and piping, TTY and CI, configuration precedence, accessibility,
testing, and an audit checklist. Appearance: ten palettes with aurora as the
default, the vendorable `ui.py`, banner, spinners, progress, text effects,
pictures, panels, launcher, and a terminal hygiene harness. They were two skills until they were merged; a tool needs both and
splitting them meant loading half an answer.


```
skills/cli-devops-with-ultimate-ui/
  SKILL.md                          modes, shapes, stack choice, workflow, rules, identity
  references/
    principles.md                   streams, capability detection, --json, help, exit codes, errors
    palette.md                      roles, ten palettes, WCAG contrast, combinations, glyphs
    anatomy.md                      banner, status, steps, progress, table, tree, panel, diff, footer
    motion.md                       latency ladder, sweep, spinners, bar styles, two-line states, text effects
    launcher.md                     filterable select list and keybinding footer
    interactive-tui.md              terminal modes, keyboard, mouse, layout, resize, accessibility
    agent-ui.md                     transcript, tool call cards, permission prompts, token footer, pictures
    engineering.md                  complexity, streaming, concurrency, security, core tests
    mcp-workflow.md                 command tree diagrams, API verification, decision records
    review-checklist.md             audit scenarios, checklist and report format
    stack-bash.md  stack-python.md  stack-typescript.md  stack-go.md  stack-rust.md
  scripts/
    check_cli.py                    pty harness: pipe, NO_COLOR, CI, help, version, json, usage, Ctrl-C
    palette.py                      swatches, WCAG table, palettes, Rich or Ink theme export, gradient stops
    demo_gallery.py                 reference tool built on the template; --loaders, --palettes, --cards
  assets/
    theme.json                      source of truth for roles, palettes, combinations, glyphs, box sets
    spinners.json                   plain spinners and the 22 state spinners, with ASCII fallbacks
    README-template.md              README skeleton with complexity, flags and exit code tables
    templates/python/ui.py          vendorable output module (Rich)
    templates/python/test_ui.py     its unit tests
    templates/python/loaders.py     optional: 46 bar styles, 22 state spinners, 10 two-line states, 12 text effects
    templates/python/test_loaders.py   its unit tests
    templates/python/cards.py       optional: 8 pictures (list, checklist, agent cards, meter, water, border)
    templates/python/test_cards.py  its unit tests
    templates/python/font-shadow.json  ANSI Shadow glyph table, no runtime dependency
    templates/typescript/theme.ts   vendorable module for Ink
    templates/typescript/loaders.ts the same loaders, identical frames
    templates/typescript/cards.ts   the same pictures, identical rows
```

## Example

`examples/pseq/` is a working tool built from this skill: a protein FASTA
analyser with seven subcommands, colour by role, a gradient banner, a spinner
and a progress bar on stderr, bars that shrink with the window, plain TSV when
piped, and 34 tests including a pseudo terminal suite. It is the answer to
"what does a tool from this skill look like", and CI runs its tests and points
the hygiene harness at it on every push.

```
make example    # installs it in a temp venv, runs its tests and the harness
```

`pseq` with no command, and `pseq stats` on the sample file:

![The pseq banner and command list](docs/pseq-banner.png)

![The stats table, with the spinner, the progress bar and the bars](docs/pseq-stats.png)

The vendored `ui.py` inside it is compared against the template on every run.
An example that has silently drifted from the thing it demonstrates is worse
than no example.

## Elements

Everything below can be combined in one tool. The shape comes from the module. The colour comes from the palette.

| Element | Count | Module | Call | Colour |
| :-- | --: | :-- | :-- | :-- |
| Banner in block letters | 1 | `ui.py` | `ui.banner(title, slogan, options)` | gradient, sweep once, then frozen |
| Gradient text and rule | 2 | `ui.py` | `ui.gradient_text(s)`, `ui.gradient_rule()` | gradient |
| Default spinner | 1 | `ui.py` | `ui.status(msg)` | gradient, one hue per frame |
| Agent wait line | 1 | `ui.py` | `ui.thinking(verbs)` | gradient spinner, `muted` counters |
| State spinners | 22 | `loaders` | `ui.status(msg, state=name)` | gradient, one hue per frame |
| Bar styles | 46 | `loaders` | `ui.progress(style=name)` | gradient on bright cells, `border` on dim cells |
| Two-line states | 10 | `loaders` | `ui.toy_frame(name, fraction)` | gradient on bright dots, `border` on dim dots |
| Text effects | 12 | `loaders` | `ui.reveal(text, effect=name)` | `fg`, `muted`, `dim`; no gradient |
| Pictures | 8 | `cards` | `ui.picture(cards.steps_rows(items))` | theme roles and gradient |
| Panel, table, tree, diff |  | `ui.py` | `ui.panel(content, title)` | `border` frame, `accent` title |
| Launcher and key bar | 2 | `ui.py` | `ui.select(items)`, `ui.keybar(pairs)` | bold `fg` chosen row, `accent` pointer |
| Status lines | 4 | `ui.py` | `ui.ok`, `ui.warn`, `ui.info`, `ui.fail` | `ok`, `warn`, `info`, `err`; same in every palette |
| Window title | 1 | `ui.py` | `ui.window_title("42% build")` | none |

```
make demo            # the component gallery
make demo-loaders    # every bar style, state spinner and two-line state, moving
make demo-palettes   # the ten palettes side by side
make demo-cards      # the eight pictures
```

## Palettes

![The ten palettes: gradient, bar, spinner and the three identity roles](docs/palettes.gif)

![Gradient stops and identity roles of every palette on dark and light backgrounds](docs/palettes.png)

| Palette | Hues | Gradient stops, dark | `accent` | `accent2` | `teal` |
| :-- | :-- | :-- | :-- | :-- | :-- |
| `aurora` | teal, blue, violet; the default | `#3DDBC7` `#38BDF8` `#5B9CFF` `#8B7BFF` `#C084FC` | `#6FA3FF` | `#B49CFF` | `#3DDBC7` |
| `cobalt` | deep blue on one hue | `#A9BCFF` `#7F9BFF` `#5C7CF5` `#4A63E0` `#6C86FA` | `#7F9BFF` | `#A9BCFF` | `#7CD0F5` |
| `glacier` | ice to sky blue | `#D5F5FB` `#A8E6F8` `#7DD0FA` `#62AEF7` `#5E8DF2` | `#7DC8FA` | `#A9B8FB` | `#C6F1F8` |
| `lagoon` | lime, emerald, cyan | `#B5E853` `#5EE08A` `#2DD4BF` `#22D3EE` `#4FB8F5` | `#34D5C0` | `#7CCBFA` | `#B5E853` |
| `moss` | sand, olive, sage | `#EAD9A0` `#C8CF7C` `#98BE6E` `#66AB80` `#55A09A` | `#9CC872` | `#E7D49A` | `#63B3A4` |
| `ember` | amber, orange, rose | `#FFD166` `#FFB259` `#FF8F5E` `#FF7285` `#F47FC0` | `#FFA869` | `#F78FB3` | `#FFD98A` |
| `dusk` | indigo, violet, pink | `#7F8CFA` `#A78BFA` `#C686FB` `#E77CF2` `#F57DB8` | `#A993FB` | `#F09BEA` | `#8FA2FF` |
| `orchid` | pastel pink, lilac, sky, mint | `#F9A8D4` `#DDB5FB` `#B4B9FC` `#9CCBFB` `#A5EFE2` | `#D3B3FC` | `#F9A8D4` | `#A5EFE2` |
| `bloom` | pink to rose | `#FFC7DF` `#FFA3CA` `#FF82B0` `#F56C95` `#E877C6` | `#FF94C0` | `#EDA6EA` | `#FFC7DF` |
| `graphite` | greys, no hue | `#F1F4F8` `#CDD5E0` `#9AA6B8` `#748196` `#9AA6B8` | `#CDD5E0` | `#9AA6B8` | `#E4E9F0` |

| Selection | Python | TypeScript |
| :-- | :-- | :-- |
| At startup, in code | `ui.use_palette("cobalt")` | `usePalette("cobalt")` |
| From the environment | `TOOL_PALETTE=cobalt` (prefix is the tool name in capitals) | the same variable |
| One element in another palette | `palette="glacier"` on `gradient_text`, `bar_frame`, `state_frame`, `toy_frame`, `picture` | `theme("glacier")`, `gradientStops("glacier")` |
| Names | `ui.PALETTES`, `ui.PALETTE` | `PALETTES`, `palette()` |
| Other stacks | `palettes` block of `assets/theme.json` | |

| Set by the palette | Fixed in every palette |
| :-- | :-- |
| gradient stops for dark, light and 256 colours | `fg`, `muted`, `dim`, `border`, `bg_panel` |
| `accent`, `accent2`, `teal` for dark, light, 256 and 16 colours | `ok` `#6EE39C`, `warn` `#F2C46D`, `err` `#FF7A85`, `info` `#7CC7FF` |

Contrast is the WCAG ratio against the panel background, lowest value of the set. Roles are text and need 4.5. Gradient stops are decoration and need 3. Recompute with `make palettes`.

| Palette | Roles, dark | Roles, light | Stops, dark | Stops, light |
| :-- | --: | --: | --: | --: |
| `aurora` | 6.9 | 4.8 | 5.3 | 3.8 |
| `cobalt` | 6.6 | 5.2 | 3.4 | 5.9 |
| `glacier` | 9.0 | 5.2 | 5.4 | 3.6 |
| `lagoon` | 9.4 | 5.2 | 7.9 | 3.6 |
| `moss` | 7.0 | 5.2 | 5.7 | 3.6 |
| `ember` | 7.9 | 5.2 | 6.6 | 3.6 |
| `dusk` | 6.8 | 5.2 | 5.8 | 3.6 |
| `orchid` | 9.6 | 5.3 | 9.3 | 3.6 |
| `bloom` | 8.5 | 5.3 | 6.2 | 3.6 |
| `graphite` | 7.0 | 5.2 | 4.4 | 3.1 |

The gradient is interpolated in OKLCH and animated by hue phase at 15 fps. One surface moves at a time: the banner sweeps and freezes before a spinner or bar starts. Status colours are always paired with a glyph or a word.

## Combinations

![Ten recipes: each palette with its bar style, state spinner and text effect](docs/combinations.gif)

| Recipe | Palette | Bar style | State spinner | Text effect | Use |
| :-- | :-- | :-- | :-- | :-- | :-- |
| default | `aurora` | `smooth` | `planning` | `typewriter` | any tool |
| infra | `cobalt` | `eighths` | `connecting` | `slide` | deploy, cloud and network tools |
| data | `glacier` | `water` | `streaming` | `fade` | downloads, ETL and backups |
| build | `lagoon` | `bricks` | `compiling` | `unfold` | compilers, bundlers and test runners |
| science | `moss` | `shade` | `reading` | `fade` | analysis pipelines and lab tools |
| release | `ember` | `fade` | `deploying` | `highlight` | release and publishing tools |
| agent | `dusk` | `dots` | `thinking` | `decode` | agent front ends and chat tools |
| notes | `orchid` | `tiles` | `writing` | `typewriter` | writing, notes and personal tools |
| media | `bloom` | `pies` | `searching` | `wave` | music, media and catalogue tools |
| ops | `graphite` | `classic` | `spinning_up` | `slide` | CI helpers, servers and tools read in logs |

```python
ui.use_palette("glacier")
with ui.progress("Downloading", style="water") as bar:
    ...
with ui.status("Reading the stream", state="streaming"):
    ...
ui.reveal("Done in 2.4 s", effect="fade")
```

A second palette may tint one separate element, such as a banner or a meter, through `palette=`.

| Main palette | Second palette |
| :-- | :-- |
| `aurora` | `cobalt`, `glacier`, `dusk` |
| `cobalt` | `glacier`, `aurora`, `graphite` |
| `glacier` | `cobalt`, `lagoon`, `aurora` |
| `lagoon` | `moss`, `glacier` |
| `moss` | `lagoon`, `ember` |
| `ember` | `bloom`, `moss` |
| `dusk` | `orchid`, `bloom`, `aurora` |
| `orchid` | `dusk`, `bloom`, `glacier` |
| `bloom` | `ember`, `orchid`, `dusk` |
| `graphite` | `aurora`, `cobalt`, `glacier`, `lagoon`, `moss`, `ember`, `dusk`, `orchid`, `bloom` |

| Rule | Value |
| :-- | :-- |
| Palettes per tool | 1, plus at most 1 second palette on a separate element |
| Bar styles per tool | 1 for every progress bar |
| State spinners | 1 per kind of wait: `searching` for search, `compiling` for a build |
| Text effects | 1 per run, on the headline or the result line |
| Moving surfaces at once | 1 |
| `sober` and `ramps` tiers | any tool |
| `playful` and `zoo` tiers, two-line states | only when the user asks for one by name |
| `ember` and `moss` | `accent` or `accent2` sits near `warn`: keep the glyph on every warning |
| `lagoon` and `moss` | `accent` or `teal` sits near `ok`: keep the glyph on every success line |
| `bloom` and `ember` | the gradient sits near `err`: keep the glyph and the word `error` |
| Animal bars and `candycane`, `reindeer` | draw cells in `ok`, `warn`, `err` or `info`; avoid next to real status lines |
| Wide bars | `width=26` by default; `almost`, `decode`, `fuse` and `bowling` print words and need 26 or more |

## Bar styles

![All 46 bar styles and 22 state spinners in the aurora gradient](docs/loaders/catalogue.gif)

`loaders.py` and `loaders.ts` are optional modules beside the templates. They hold 46 bar styles in four tiers, 22 state spinners, 10 two-line states and 12 text effects. The default spinner and bar of the skill need neither file.

| Tier | Names | Count |
| :-- | :-- | --: |
| `SOBER` | `smooth` `fade` `water` `bricks` `zip` `lights` `classic` `diamonds` `barcode` `battery` `disco` `volume` | 12 |
| `RAMPS` | `eighths` `arrow` `pies` `shade` `tiles` `bubbles` `braille` `lines` `sparks` `rise` `dots` `sticks` | 12 |
| `PLAYFUL` | `snake` `train` `domino` `mow` `fuse` `almost` `chomp` `rally` `decode` `fish` `bowling` `popcorn` | 12 |
| `ZOO` | `bunny` `worm` `frog` `lizard` `spider` `ducks` `snail` `bat` `mouse` `crab` | 10 |

### API

Python, through `ui.py`:

| Call | Result |
| :-- | :-- |
| `ui.progress(style="water")` | Rich `Progress` with the named bar style, counts, elapsed and ETA |
| `ui.status(msg, state="searching")` | spinner with the frames of the named state while a block runs |
| `ui.thinking(verbs=["Searching"], state="searching")` | agent wait line with the state frames, elapsed, counter and interrupt hint |
| `ui.bar_frame(style, fraction, width=26, done=False, still=False, palette=None)` | one tinted frame of a bar as Rich `Text` |
| `ui.state_frame(state, still=False, palette=None)` | the current tinted frame of a state spinner as Rich `Text` |
| `ui.toy_frame(name, fraction, done=False, still=False, palette=None)` | one tinted frame of a two-line state, two rows of 22 cells |
| `ui.effect_frame(text, effect, seconds)` | the line at `seconds` into a text effect as Rich `Text` |
| `ui.reveal(text, effect="typewriter")` | plays the effect on stderr, then leaves the plain text |
| `ui.picture(rows, phase=None, palette=None)` | rows from `cards.py` as one renderable |
| `ui.window_title(text)` | text in the terminal title; no argument restores the old title |
| `ui.use_palette(name)` | switches the identity colours |

Pure functions in `loaders.py`, no Rich and no terminal access:

| Call | Result |
| :-- | :-- |
| `bar_cells(name, progress, width=26, tick=0, after=0.0, unicode=True)` | one frame as `[(text, level), ...]`, exactly `width` cells |
| `bar_text(name, progress, width=26, tick=0, after=0.0, unicode=True)` | the same frame as a plain string |
| `state_frames(name, unicode=True)` | tuple of frames of a state spinner |
| `toy_rows(name, progress, tick=0, after=0.0, unicode=True)` | two rows of `[(text, level), ...]`, 22 cells each |
| `effect_cells(name, text, seconds, tick=None, unicode=True)` | the line as `[(text, tone), ...]`; the plain text once finished |
| `effect_seconds(name, text)` | duration of the effect on this text |
| `to_ascii(text)` | one cell for one cell transliteration |
| `BARS`, `SOBER`, `RAMPS`, `PLAYFUL`, `ZOO`, `RAMP_CHARS` | bar names, by tier, and the ramp strings |
| `STATES`, `TOYS`, `EFFECTS` | `State(verb, interval, frames, ascii)`, two-line state names, effect names |

| Argument | Values |
| :-- | :-- |
| `progress` | 0 to 1, clamped |
| `width` | cells, minimum 10, default 26 |
| `tick` | integer that advances 30 times a second; a constant gives a still frame |
| `after` | 0 to 1 once the work is done; drives the ending of `lights`, `fuse`, `barcode`, `bowling`, the animals and the two-line states |
| `unicode` | `False` returns the ASCII fallback at the same width; braille becomes ` `, `.`, `:` or `#` by dot count |
| level | `BRIGHT` (1) gradient, `DIM` (0) `border`, `ALERT` `err`, `OK` `ok`, `WARN` `warn`, `INFO` `info` |
| tone (effects) | `BRIGHT` `fg`; a number from 0 to 1 is a grey, `muted` from 0.6 and `dim` below; `INVERSE` reverse video; `ALERT`, `INFO` |

TypeScript, in `loaders.ts`: `barCells`, `barText`, `stateFrames`, `toyRows`, `effectCells`, `effectSeconds`, `toAscii`, `BARS`, `SOBER`, `RAMPS`, `PLAYFUL`, `ZOO`, `RAMP_CHARS`, `STATES`, `TOYS`, `EFFECTS`, with the same arguments in the same order. Both modules return identical frames. Other stacks read the `states` block of `assets/spinners.json`.

| Condition | Behaviour |
| :-- | :-- |
| stderr is a terminal | animated, gradient cycles while the region is live |
| finished | bar drawn once in its settled state, spinner replaced by the ok glyph, effect replaced by the plain text |
| piped, `CI`, `NO_COLOR`, `TERM=dumb` | no bar, one plain line per status, `reveal` prints the text once, no escape codes |
| locale without UTF-8 | ASCII fallback, same cell count |
| 256 or 16 colours | `accent` role in place of the gradient |

### Sober bar styles

| Preview | Name | Shape | Call |
| :-- | :-- | :-- | :-- |
| <img src="docs/loaders/bars/smooth.gif" width="297" alt="smooth bar style"> | `smooth` | solid fill, eighth of a cell steps | `ui.progress(style="smooth")` |
| <img src="docs/loaders/bars/fade.gif" width="297" alt="fade bar style"> | `fade` | soft leading edge | `ui.progress(style="fade")` |
| <img src="docs/loaders/bars/water.gif" width="297" alt="water bar style"> | `water` | level rises with a wave on top | `ui.progress(style="water")` |
| <img src="docs/loaders/bars/bricks.gif" width="297" alt="bricks bar style"> | `bricks` | blocks slide in and stack | `ui.progress(style="bricks")` |
| <img src="docs/loaders/bars/zip.gif" width="297" alt="zip bar style"> | `zip` | teeth close behind a slider | `ui.progress(style="zip")` |
| <img src="docs/loaders/bars/lights.gif" width="297" alt="lights bar style"> | `lights` | a string of lamps, twinkles when done | `ui.progress(style="lights")` |
| <img src="docs/loaders/bars/classic.gif" width="297" alt="classic bar style"> | `classic` | `[###---]`, ASCII in any locale | `ui.progress(style="classic")` |
| <img src="docs/loaders/bars/diamonds.gif" width="297" alt="diamonds bar style"> | `diamonds` | filled and hollow marks | `ui.progress(style="diamonds")` |
| <img src="docs/loaders/bars/barcode.gif" width="297" alt="barcode bar style"> | `barcode` | prints, then a scan line passes | `ui.progress(style="barcode")` |
| <img src="docs/loaders/bars/battery.gif" width="297" alt="battery bar style"> | `battery` | cells fill, the charging one blinks | `ui.progress(style="battery")` |
| <img src="docs/loaders/bars/disco.gif" width="297" alt="disco bar style"> | `disco` | equaliser columns | `ui.progress(style="disco")` |
| <img src="docs/loaders/bars/volume.gif" width="297" alt="volume bar style"> | `volume` | rising ramp | `ui.progress(style="volume")` |

### Ramp bar styles

A ramp is a string: the first character is empty, the last is full, the ones between are the steps of the leading edge. `RAMP_CHARS[name]` can be passed to tqdm as `ascii=`.

| Preview | Name | Characters | Call |
| :-- | :-- | :-- | :-- |
| <img src="docs/loaders/bars/eighths.gif" width="297" alt="eighths bar style"> | `eighths` | <code>&nbsp;▏▎▍▌▋▊▉█</code> | `ui.progress(style="eighths")` |
| <img src="docs/loaders/bars/arrow.gif" width="297" alt="arrow bar style"> | `arrow` | <code>&nbsp;>=</code> | `ui.progress(style="arrow")` |
| <img src="docs/loaders/bars/pies.gif" width="297" alt="pies bar style"> | `pies` | <code>○◔◑◕●</code> | `ui.progress(style="pies")` |
| <img src="docs/loaders/bars/shade.gif" width="297" alt="shade bar style"> | `shade` | <code>&nbsp;░▒▓█</code> | `ui.progress(style="shade")` |
| <img src="docs/loaders/bars/tiles.gif" width="297" alt="tiles bar style"> | `tiles` | <code>▱▰</code> | `ui.progress(style="tiles")` |
| <img src="docs/loaders/bars/bubbles.gif" width="297" alt="bubbles bar style"> | `bubbles` | <code>&nbsp;.oO@</code> | `ui.progress(style="bubbles")` |
| <img src="docs/loaders/bars/braille.gif" width="297" alt="braille bar style"> | `braille` | <code>&nbsp;⠁⠃⠇⡇⣇⣧⣷⣿</code> | `ui.progress(style="braille")` |
| <img src="docs/loaders/bars/lines.gif" width="297" alt="lines bar style"> | `lines` | <code>-=≡</code> | `ui.progress(style="lines")` |
| <img src="docs/loaders/bars/sparks.gif" width="297" alt="sparks bar style"> | `sparks` | <code>✧✦</code> | `ui.progress(style="sparks")` |
| <img src="docs/loaders/bars/rise.gif" width="297" alt="rise bar style"> | `rise` | <code>&nbsp;▁▂▃▄▅▆▇█</code> | `ui.progress(style="rise")` |
| <img src="docs/loaders/bars/dots.gif" width="297" alt="dots bar style"> | `dots` | <code>·•●</code> | `ui.progress(style="dots")` |
| <img src="docs/loaders/bars/sticks.gif" width="297" alt="sticks bar style"> | `sticks` | <code>_/\|</code> | `ui.progress(style="sticks")` |

### Playful bar styles

`almost`, `decode`, `fuse` and `bowling` print English words.

| Preview | Name | Shape | Call |
| :-- | :-- | :-- | :-- |
| <img src="docs/loaders/bars/snake.gif" width="297" alt="snake bar style"> | `snake` | grows as it eats | `ui.progress(style="snake")` |
| <img src="docs/loaders/bars/train.gif" width="297" alt="train bar style"> | `train` | one more carriage every few percent | `ui.progress(style="train")` |
| <img src="docs/loaders/bars/domino.gif" width="297" alt="domino bar style"> | `domino` | pieces fall in sequence | `ui.progress(style="domino")` |
| <img src="docs/loaders/bars/mow.gif" width="297" alt="mow bar style"> | `mow` | a mower cuts the row | `ui.progress(style="mow")` |
| <img src="docs/loaders/bars/fuse.gif" width="297" alt="fuse bar style"> | `fuse` | burns to the end, prints a word | `ui.progress(style="fuse")` |
| <img src="docs/loaders/bars/almost.gif" width="297" alt="almost bar style"> | `almost` | types a sentence | `ui.progress(style="almost")` |
| <img src="docs/loaders/bars/chomp.gif" width="297" alt="chomp bar style"> | `chomp` | a mouth eats the dots | `ui.progress(style="chomp")` |
| <img src="docs/loaders/bars/rally.gif" width="297" alt="rally bar style"> | `rally` | a ball bounces in the space left | `ui.progress(style="rally")` |
| <img src="docs/loaders/bars/decode.gif" width="297" alt="decode bar style"> | `decode` | noise resolves into a sentence | `ui.progress(style="decode")` |
| <img src="docs/loaders/bars/fish.gif" width="297" alt="fish bar style"> | `fish` | swims across | `ui.progress(style="fish")` |
| <img src="docs/loaders/bars/bowling.gif" width="297" alt="bowling bar style"> | `bowling` | a ball rolls to the pins, prints a word | `ui.progress(style="bowling")` |
| <img src="docs/loaders/bars/popcorn.gif" width="297" alt="popcorn bar style"> | `popcorn` | cells pop in scattered order | `ui.progress(style="popcorn")` |

### Zoo bar styles

| Preview | Name | Shape | Colour besides gradient | Call |
| :-- | :-- | :-- | :-- | :-- |
| <img src="docs/loaders/bars/bunny.gif" width="297" alt="bunny bar style"> | `bunny` | hops across, changes face at the end | none | `ui.progress(style="bunny")` |
| <img src="docs/loaders/bars/worm.gif" width="297" alt="worm bar style"> | `worm` | inches along, arching every other step | `ok` | `ui.progress(style="worm")` |
| <img src="docs/loaders/bars/frog.gif" width="297" alt="frog bar style"> | `frog` | jumps from pad to pad | `ok` | `ui.progress(style="frog")` |
| <img src="docs/loaders/bars/lizard.gif" width="297" alt="lizard bar style"> | `lizard` | shoots its tongue at a fly, then reels it in | `info`, `warn`, `ok` by thirds, `err` tongue | `ui.progress(style="lizard")` |
| <img src="docs/loaders/bars/spider.gif" width="297" alt="spider bar style"> | `spider` | walks along its thread | none | `ui.progress(style="spider")` |
| <img src="docs/loaders/bars/ducks.gif" width="297" alt="ducks bar style"> | `ducks` | five ducklings line up behind the mother | `warn` | `ui.progress(style="ducks")` |
| <img src="docs/loaders/bars/snail.gif" width="297" alt="snail bar style"> | `snail` | leaves a trail | none | `ui.progress(style="snail")` |
| <img src="docs/loaders/bars/bat.gif" width="297" alt="bat bar style"> | `bat` | flies under the stars | none | `ui.progress(style="bat")` |
| <img src="docs/loaders/bars/mouse.gif" width="297" alt="mouse bar style"> | `mouse` | runs to the cheese and eats it | `warn` cheese | `ui.progress(style="mouse")` |
| <img src="docs/loaders/bars/crab.gif" width="297" alt="crab bar style"> | `crab` | walks sideways, waves when done | `err` | `ui.progress(style="crab")` |

## State spinners

| Preview | Name | Verb | Interval (ms) | Call |
| :-- | :-- | :-- | --: | :-- |
| <img src="docs/loaders/states/thinking.gif" width="216" alt="thinking state spinner"> | `thinking` | Thinking | 200 | `ui.status(msg, state="thinking")` |
| <img src="docs/loaders/states/thinking_deeper.gif" width="216" alt="thinking_deeper state spinner"> | `thinking_deeper` | Thinking deeper | 400 | `ui.status(msg, state="thinking_deeper")` |
| <img src="docs/loaders/states/planning.gif" width="216" alt="planning state spinner"> | `planning` | Planning | 100 | `ui.status(msg, state="planning")` |
| <img src="docs/loaders/states/searching.gif" width="216" alt="searching state spinner"> | `searching` | Searching | 100 | `ui.status(msg, state="searching")` |
| <img src="docs/loaders/states/reading.gif" width="216" alt="reading state spinner"> | `reading` | Reading | 200 | `ui.status(msg, state="reading")` |
| <img src="docs/loaders/states/writing.gif" width="216" alt="writing state spinner"> | `writing` | Writing | 100 | `ui.status(msg, state="writing")` |
| <img src="docs/loaders/states/streaming.gif" width="216" alt="streaming state spinner"> | `streaming` | Streaming | 100 | `ui.status(msg, state="streaming")` |
| <img src="docs/loaders/states/reviewing.gif" width="216" alt="reviewing state spinner"> | `reviewing` | Reviewing | 200 | `ui.status(msg, state="reviewing")` |
| <img src="docs/loaders/states/finding_the_bug.gif" width="216" alt="finding_the_bug state spinner"> | `finding_the_bug` | Finding the bug | 100 | `ui.status(msg, state="finding_the_bug")` |
| <img src="docs/loaders/states/running_tests.gif" width="216" alt="running_tests state spinner"> | `running_tests` | Running tests | 200 | `ui.status(msg, state="running_tests")` |
| <img src="docs/loaders/states/compiling.gif" width="216" alt="compiling state spinner"> | `compiling` | Compiling | 100 | `ui.status(msg, state="compiling")` |
| <img src="docs/loaders/states/installing.gif" width="216" alt="installing state spinner"> | `installing` | Installing | 100 | `ui.status(msg, state="installing")` |
| <img src="docs/loaders/states/deploying.gif" width="216" alt="deploying state spinner"> | `deploying` | Deploying | 100 | `ui.status(msg, state="deploying")` |
| <img src="docs/loaders/states/spinning_up.gif" width="216" alt="spinning_up state spinner"> | `spinning_up` | Spinning up | 100 | `ui.status(msg, state="spinning_up")` |
| <img src="docs/loaders/states/connecting.gif" width="216" alt="connecting state spinner"> | `connecting` | Connecting | 100 | `ui.status(msg, state="connecting")` |
| <img src="docs/loaders/states/retrying.gif" width="216" alt="retrying state spinner"> | `retrying` | Retrying | 100 | `ui.status(msg, state="retrying")` |
| <img src="docs/loaders/states/rate_limited.gif" width="216" alt="rate_limited state spinner"> | `rate_limited` | Rate limited | 500 | `ui.status(msg, state="rate_limited")` |
| <img src="docs/loaders/states/waiting_for_you.gif" width="216" alt="waiting_for_you state spinner"> | `waiting_for_you` | Waiting for you | 500 | `ui.status(msg, state="waiting_for_you")` |
| <img src="docs/loaders/states/handing_off.gif" width="216" alt="handing_off state spinner"> | `handing_off` | Handing off | 100 | `ui.status(msg, state="handing_off")` |
| <img src="docs/loaders/states/compacting.gif" width="216" alt="compacting state spinner"> | `compacting` | Compacting | 100 | `ui.status(msg, state="compacting")` |
| <img src="docs/loaders/states/undoing.gif" width="216" alt="undoing state spinner"> | `undoing` | Undoing | 100 | `ui.status(msg, state="undoing")` |
| <img src="docs/loaders/states/random_selection.gif" width="216" alt="random_selection state spinner"> | `random_selection` | Random selection | 100 | `ui.status(msg, state="random_selection")` |

## Two-line states

Two rows of 22 cells in braille. A Rich `Progress` row is one line tall, so these go in a live region through `ui.toy_frame`.

| Preview | Name | Shape | Call |
| :-- | :-- | :-- | :-- |
| <img src="docs/loaders/toys/jinglebells.gif" width="261" alt="jinglebells two-line state"> | `jinglebells` | five bells hang from a rail, the outer ones swing | `ui.toy_frame("jinglebells", fraction)` |
| <img src="docs/loaders/toys/sleigh.gif" width="261" alt="sleigh two-line state"> | `sleigh` | a sleigh crosses, leaving a dotted track | `ui.toy_frame("sleigh", fraction)` |
| <img src="docs/loaders/toys/toytrain.gif" width="261" alt="toytrain two-line state"> | `toytrain` | an engine pulls three wagons and puffs smoke | `ui.toy_frame("toytrain", fraction)` |
| <img src="docs/loaders/toys/trees.gif" width="261" alt="trees two-line state"> | `trees` | five trees grow one after another | `ui.toy_frame("trees", fraction)` |
| <img src="docs/loaders/toys/candycane.gif" width="261" alt="candycane two-line state"> | `candycane` | a striped cane fills, the stripes turn (`err` stripes) | `ui.toy_frame("candycane", fraction)` |
| <img src="docs/loaders/toys/snowfall.gif" width="261" alt="snowfall two-line state"> | `snowfall` | snow falls and piles up from the left | `ui.toy_frame("snowfall", fraction)` |
| <img src="docs/loaders/toys/slinky.gif" width="261" alt="slinky two-line state"> | `slinky` | a spring carries a wave, then rests | `ui.toy_frame("slinky", fraction)` |
| <img src="docs/loaders/toys/reindeer.gif" width="261" alt="reindeer two-line state"> | `reindeer` | four reindeer walk in, the lead has an `err` nose | `ui.toy_frame("reindeer", fraction)` |
| <img src="docs/loaders/toys/fidget.gif" width="261" alt="fidget two-line state"> | `fidget` | five spinners slow down to a stop | `ui.toy_frame("fidget", fraction)` |
| <img src="docs/loaders/toys/presents.gif" width="261" alt="presents two-line state"> | `presents` | five boxes drop in, the bows come last | `ui.toy_frame("presents", fraction)` |

## Text effects

Duration is for the 21 characters of the preview.

| Preview | Name | Motion | Duration (s) | Call |
| :-- | :-- | :-- | --: | :-- |
| <img src="docs/loaders/effects/typewriter.gif" width="342" alt="typewriter text effect"> | `typewriter` | types with a block cursor | 2.62 | `ui.reveal(text, effect="typewriter")` |
| <img src="docs/loaders/effects/flip.gif" width="342" alt="flip text effect"> | `flip` | split flap letters settle from the left | 2.18 | `ui.reveal(text, effect="flip")` |
| <img src="docs/loaders/effects/decode.gif" width="342" alt="decode text effect"> | `decode` | noise resolves from the left | 2.40 | `ui.reveal(text, effect="decode")` |
| <img src="docs/loaders/effects/slide.gif" width="342" alt="slide text effect"> | `slide` | slides in from the right | 0.90 | `ui.reveal(text, effect="slide")` |
| <img src="docs/loaders/effects/unfold.gif" width="342" alt="unfold text effect"> | `unfold` | opens from the centre between brackets | 0.90 | `ui.reveal(text, effect="unfold")` |
| <img src="docs/loaders/effects/squeeze.gif" width="342" alt="squeeze text effect"> | `squeeze` | spaced letters close up | 1.10 | `ui.reveal(text, effect="squeeze")` |
| <img src="docs/loaders/effects/wave.gif" width="342" alt="wave text effect"> | `wave` | a capital travels along the line | 1.50 per pass | `ui.reveal(text, effect="wave")` |
| <img src="docs/loaders/effects/fade.gif" width="342" alt="fade text effect"> | `fade` | letters brighten from the left | 2.07 | `ui.reveal(text, effect="fade")` |
| <img src="docs/loaders/effects/highlight.gif" width="342" alt="highlight text effect"> | `highlight` | reverse video sweeps in, then clears | 1.25 | `ui.reveal(text, effect="highlight")` |
| <img src="docs/loaders/effects/shuffle.gif" width="342" alt="shuffle text effect"> | `shuffle` | letters swap back into order | 1.93 | `ui.reveal(text, effect="shuffle")` |
| <img src="docs/loaders/effects/glitch.gif" width="342" alt="glitch text effect"> | `glitch` | stray characters flicker in `err` and `info` | 1.30 per pass | `ui.reveal(text, effect="glitch")` |
| <img src="docs/loaders/effects/rain.gif" width="342" alt="rain text effect"> | `rain` | characters fall into place | 1.25 | `ui.reveal(text, effect="rain")` |

## Pictures

`cards.py` and `cards.ts` are optional modules. Each function takes the state and returns rows of `(text, role)`. They read no key and run no command: the caller owns the loop. `ui.picture(rows)` turns the rows into one renderable. All take `unicode=False` for the ASCII fallback at the same width.

| Preview | Function | Shows | Roles |
| :-- | :-- | :-- | :-- |
| <img src="docs/cards/pick.gif" width="351" alt="pick picture"> | `pick_rows(items, at, query, title, height=7, width=43)` | list with a filter line and one chosen row | `accent` pointer, bold `fg` chosen row, `muted` rest |
| <img src="docs/cards/steps.gif" width="351" alt="steps picture"> | `steps_rows(items, tick, width=43)` | checklist of commands with time per step | `ok` done, `err` failed, gradient spinner |
| <img src="docs/cards/allow.gif" width="335" alt="allow picture"> | `allow_rows(who, what, detail, at, width=41)` | permission card with three choices | `border` box, `accent2` command, `accent` pointer |
| <img src="docs/cards/ask.gif" width="335" alt="ask picture"> | `ask_rows(question, options, at, text, width=41)` | question card with choices and a free text row | `border` box, `accent` pointer and cursor |
| <img src="docs/cards/meter.gif" width="257" alt="meter picture"> | `meter_rows(percent, resets, cost, tokens, seconds, steps, title, tick)` | usage in big digits, as share of a plan or as cost | `ok` to 50 %, `warn` above 50 %, `err` above 80 %; `accent` for cost |
| <img src="docs/cards/compact.gif" width="351" alt="compact picture"> | `compact_rows(lines, summary, progress, start=.92, end=.08, width=43)` | context bar and a session pressed into one line | same thresholds as the meter, on the share of the context window |
| <img src="docs/cards/waves.gif" width="351" alt="waves picture"> | `waves_rows(progress, tick, after, width=43, height=8)` | download drawn as rising water, in braille | gradient water, `accent2` surface, bold `fg` percent |
| <img src="docs/cards/border.gif" width="328" alt="border picture"> | `border_rows(progress, width=40, height=9, lines, failed)` | box whose edge is the progress bar, clockwise from the top left | gradient done, `border` to do, `err` when failed |

```python
import cards

steps = [{"name": "npm install", "state": "done", "seconds": 2.4},
         {"name": "npm test", "state": "run", "seconds": 0.8},
         {"name": "npm run build"}]
ui.err.print(ui.picture(cards.steps_rows(steps, tick=0)))
```

Roles a piece can carry: `fg`, `strong` (bold `fg`), `muted`, `border`, `accent`, `accent2`, `ok`, `warn`, `err`, `gradient`. TypeScript: `pickRows`, `stepsRows`, `allowRows`, `askRows`, `meterRows`, `compactRows`, `wavesRows`, `borderRows`, identical rows.

## Source of the shapes

The previews are rendered by `docs/render_previews.py` from the same functions a tool calls. The bar shapes, state spinners, two-line states, text effects and pictures are adapted from [cli-kit](https://github.com/benjilx/cli-kit) by Ben Gordon, MIT License. The notice is in `LICENSE-cli-kit.txt` next to each module.

| Change from cli-kit | Value |
| :-- | :-- |
| Renamed | `hearts` to `diamonds`, `pacman` to `chomp`, `pong` to `rally`, the `stars` ramp to `sparks` |
| Glyphs | geometric marks in `diamonds` and `sparks`; the skill glyphs for done, failed and pointer in the pictures |
| Colours | named colours replaced by levels and roles, so every shape follows the palette |
| Selected row | marked by weight and a pointer, no background fill |
| State names | snake case; `done` left out because the template owns the completion glyph |
| Fallback | ASCII transliteration at the same cell count |
| Left out | key reading and command execution of the pictures, the cat, weather, ping monitor, prompt pet, Christmas tree, 12 seasonal loaders and subway git log |

## Robustness gates

Every tool built with this skill has to clear these, and the harness checks
most of them mechanically:

- The result goes to stdout; progress, spinners, prompts and errors to stderr.
- The environment is detected once at startup: TTY per stream, `NO_COLOR`,
  `FORCE_COLOR`, `CI`, `TERM=dumb`, width, colour depth. Plus
  `--color=auto|always|never`.
- `--json` with stable sorted keys on anything a script might consume.
- Exit codes 0, 1, 2 and 130, with `BrokenPipe` handled quietly.
- Frames written in one syscall inside DEC synchronized output, so tmux and
  SSH do not flicker. The cursor is always restored.
- Unknown commands and flags suggest the nearest valid name.
- Destructive confirmations state the count and what is irreversible.
- Complexity and memory stated before the loop is written, streaming by
  default, bounded buffers and bounded fan out, no shell interpolation.

## Development

```
make test      # unit tests for the vendorable template
make audit     # terminal hygiene harness against the demo tool
make demo      # render the gallery in this terminal
make palette   # palette and WCAG contrast table
make palettes  # the ten palettes with their contrast
make previews  # render the README images (Pillow, macOS fonts)
make package   # build dist/cli-devops-with-ultimate-ui.skill
```

CI runs the tests, the harness and the house style check on Python 3.10 and
3.12. See CONTRIBUTING.md.

## License

MIT. The ANSI Shadow glyph table in `font-shadow.json` was generated from the
figlet font of the same name. The shapes and frames in the `loaders` and
`cards` modules are adapted from cli-kit, MIT License, Copyright (c) 2026 Ben
Gordon.
