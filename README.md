# cli-devops-with-ultimate-ui

A Claude skill for building and reviewing command line tools and terminal user
interfaces that are robust (pipe safe, CI safe, scriptable, typed, tested) and
visually excellent (animated teal to blue to violet gradients, spinners,
progress, panels, launchers, streaming output), in the style of Claude Code,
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
testing, and an audit checklist. Appearance: the aurora theme, the vendorable
`ui.py`, banner, spinners, progress, panels, launcher, and a terminal hygiene
harness. They were two skills until they were merged; a tool needs both and
splitting them meant loading half an answer.


```
skills/cli-devops-with-ultimate-ui/
  SKILL.md                          modes, shapes, stack choice, workflow, rules, identity
  references/
    principles.md                   streams, capability detection, --json, help, exit codes, errors
    palette.md                      aurora identity: roles, WCAG contrast, gradient stops, glyphs
    anatomy.md                      banner, status, steps, progress, table, tree, panel, diff, footer
    motion.md                       latency ladder, sweep, spinners, state spinners, progress, bar styles
    launcher.md                     filterable select list and keybinding footer
    interactive-tui.md              terminal modes, keyboard, mouse, layout, resize, accessibility
    agent-ui.md                     transcript, tool call cards, permission prompts, token footer
    engineering.md                  complexity, streaming, concurrency, security, core tests
    mcp-workflow.md                 command tree diagrams, API verification, decision records
    review-checklist.md             audit scenarios, checklist and report format
    stack-bash.md  stack-python.md  stack-typescript.md  stack-go.md  stack-rust.md
  scripts/
    check_cli.py                    pty harness: pipe, NO_COLOR, CI, help, version, json, usage, Ctrl-C
    palette.py                      swatches, WCAG table, Rich or Ink theme export, gradient stops
    demo_gallery.py                 reference tool built on the template; --loaders shows the catalogue
  assets/
    theme.json                      source of truth for roles, gradient, glyphs, box sets
    spinners.json                   plain spinners and the 22 state spinners, with ASCII fallbacks
    README-template.md              README skeleton with complexity, flags and exit code tables
    templates/python/ui.py          vendorable output module (Rich)
    templates/python/test_ui.py     its unit tests
    templates/python/loaders.py     optional: 24 bar styles and 22 state spinners, no dependency
    templates/python/test_loaders.py   its unit tests
    templates/python/font-shadow.json  ANSI Shadow glyph table, no runtime dependency
    templates/typescript/theme.ts   vendorable module for Ink
    templates/typescript/loaders.ts the same bar styles and state spinners, identical frames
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

## Bar styles and state spinners

![All 24 bar styles and 22 state spinners in the aurora gradient](docs/loaders/catalogue.gif)

`loaders.py` and `loaders.ts` are optional modules beside the templates. They
hold 24 bar styles and 22 state spinners. The default spinner and bar of the
skill need neither file. The shape comes from the module. The colour is always
the aurora gradient on the bright cells and the `border` role on the dim ones.

```
make demo-loaders    # the catalogue above, moving in this terminal
```

### API

Python, through `ui.py`:

| Call | Result |
| :-- | :-- |
| `ui.progress(style="water")` | Rich `Progress` with the named bar style, counts, elapsed and ETA |
| `ui.status(msg, state="searching")` | spinner with the frames of the named state while a block runs |
| `ui.thinking(verbs=["Searching"], state="searching")` | agent wait line with the state frames, elapsed, counter and interrupt hint |
| `ui.bar_frame(style, fraction, width=26, done=False, still=False)` | one tinted frame of a bar as Rich `Text` |
| `ui.state_frame(state, still=False)` | the current tinted frame of a state spinner as Rich `Text` |

Pure functions in `loaders.py`, no Rich and no terminal access:

| Call | Result |
| :-- | :-- |
| `bar_cells(name, progress, width=26, tick=0, after=0.0, unicode=True)` | one frame as `[(text, level), ...]`, exactly `width` cells |
| `bar_text(name, progress, width=26, tick=0, after=0.0, unicode=True)` | the same frame as a plain string |
| `state_frames(name, unicode=True)` | tuple of frames of a state spinner |
| `to_ascii(text)` | one cell for one cell transliteration |
| `BARS`, `SOBER`, `PLAYFUL`, `STATES` | the names, by tier, and `State(verb, interval, frames, ascii)` |

| Argument | Values |
| :-- | :-- |
| `progress` | 0 to 1, clamped |
| `width` | cells, minimum 10, default 26 |
| `tick` | integer that advances 30 times a second; a constant gives a still frame |
| `after` | 0 to 1 once the work is done; drives the ending of `lights`, `fuse`, `barcode` and `bowling` |
| `unicode` | `False` returns the ASCII fallback at the same width |
| level | `BRIGHT` (1) takes the gradient, `DIM` (0) the border role, `ALERT` the error role |

TypeScript, in `loaders.ts`: `barCells`, `barText`, `stateFrames`, `toAscii`,
`BARS`, `SOBER`, `PLAYFUL`, `STATES`, with the same arguments in the same
order. Both modules return identical frames. Other stacks read the `states`
block of `assets/spinners.json`.

| Condition | Behaviour |
| :-- | :-- |
| stderr is a terminal | animated, gradient cycles while the region is live |
| finished | bar drawn once in its settled state, spinner replaced by the ok glyph |
| piped, `CI`, `NO_COLOR`, `TERM=dumb` | no bar, one plain line per status, no escape codes |
| locale without UTF-8 | ASCII fallback, same cell count |
| 256 or 16 colours | `accent` role in place of the gradient |

### Sober bar styles

For any tool. One style per tool.

| Preview | Style | Shape | Python |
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

### Playful bar styles

Used only when asked for by name. `almost`, `decode`, `fuse` and `bowling`
print words.

| Preview | Style | Shape | Python |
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

### State spinners

The frames say what the tool is doing. Each state has its own frame interval.
The verb is the default label; the message passed to `ui.status` is the
caller's.

| Preview | State | Default verb | ms per frame | Python |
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

The previews are rendered by `docs/render_previews.py` from the same functions
a tool calls. The shapes and the frames are adapted from
[cli-kit](https://github.com/benjilx/cli-kit) by Ben Gordon, MIT License; the
notice is in `LICENSE-cli-kit.txt` next to each module. Changes from the
original: `hearts` is `diamonds` with geometric glyphs, `pacman` is `chomp`,
`pong` is `rally`, state names are in snake case, and `done` is left out
because the template owns the completion glyph.

## Identity

Theme `aurora`: teal `#3DDBC7` into blue `#5B9CFF` into violet `#C084FC`,
interpolated in OKLCH so the midpoints do not go grey. Every text role clears
WCAG 4.5 to 1 on both dark and light backgrounds; the numbers are in
`references/palette.md` and recomputable with `make palette`.

The gradient is animated by hue phase at 15 fps and confined to one moving
surface at a time: the banner animates and freezes before any spinner or bar
begins cycling. Nothing static ever shimmers. Status colours keep conventional
hues and are always paired with a glyph or a word, so colour is never the only
channel.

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
make package   # build dist/cli-devops-with-ultimate-ui.skill
```

CI runs the tests, the harness and the house style check on Python 3.10 and
3.12. See CONTRIBUTING.md.

## License

MIT. The ANSI Shadow glyph table in `font-shadow.json` was generated from the
figlet font of the same name. The bar shapes and state spinner frames in
the `loaders` modules are adapted from cli-kit, MIT License, Copyright (c) 2026
Ben Gordon.
