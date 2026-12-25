# Development tasks for the cli-devops-with-ultimate-ui skill.
SKILL := skills/cli-devops-with-ultimate-ui
PY    := python3

NAME          := cli-devops-with-ultimate-ui
CLAUDE_SKILLS := $(HOME)/.claude/skills
INSTALLED     := $(CLAUDE_SKILLS)/$(NAME)
CODEX_SKILLS  := $(HOME)/.agents/skills

.PHONY: help test audit refs style check example demo demo-loaders demo-palettes demo-cards previews palette palettes package install install-codex install-gemini install-all uninstall verify-install clean

help:
	@echo "test     run the template unit tests"
	@echo "audit    run the terminal hygiene harness against the demo tool"
	@echo "refs     check the reference package invariants"
	@echo "check    test, audit, style and refs, the way CI runs them"
	@echo "example  build examples/pseq in a temp venv, run its tests and the harness"
	@echo "demo     render the component gallery in this terminal"
	@echo "demo-loaders   show every bar style, state spinner and two-line state, moving"
	@echo "demo-palettes  show the ten palettes side by side"
	@echo "demo-cards     show the eight pictures"
	@echo "previews render the README images under docs (needs Pillow, macOS fonts)"
	@echo "palette  print the palette and its WCAG contrast table"
	@echo "palettes print the ten palettes with their contrast"
	@echo "package  build dist/cli-devops-with-ultimate-ui.skill for upload to Claude"
	@echo "install  copy the skill into ~/.claude/skills for Claude Code"
	@echo "install-codex   copy it into ~/.agents/skills for Codex"
	@echo "install-gemini  link it into Gemini CLI"
	@echo "install-all     Claude Code and Codex"
	@echo "uninstall remove it from ~/.claude/skills and ~/.agents/skills"
	@echo "verify-install  fail if the installed copy differs from this tree"
	@echo "clean    remove build artifacts and caches"

test:
	cd $(SKILL)/assets/templates/python && $(PY) -m unittest -v test_ui test_loaders test_cards

audit:
	cd $(SKILL) && $(PY) scripts/check_cli.py --timeout 30 -- $(PY) scripts/demo_gallery.py

refs:
	$(PY) .github/check_references.py

EXAMPLE := examples/pseq

# The example demonstrates the template, so a copy that has drifted from it
# demonstrates nothing. Compared before anything else runs.
example:
	@diff $(SKILL)/assets/templates/python/ui.py $(EXAMPLE)/src/pseq/ui.py >/dev/null \
		&& echo "example vendors the current ui.py" \
		|| { echo "$(EXAMPLE) vendors a stale ui.py; re-copy the template"; exit 1; }
	@# The tool needs 3.10 or newer, and the default python3 is older on macOS.
	@py=$$(for c in $(PY) python3.13 python3.12 python3.11 python3.10; do \
		command -v $$c >/dev/null 2>&1 && $$c -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' 2>/dev/null \
		&& { echo $$c; break; }; done); \
	test -n "$$py" || { echo "needs Python 3.10 or newer"; exit 1; }; \
	echo "example interpreter: $$($$py -V)"; \
	venv=$$(mktemp -d)/venv && $$py -m venv $$venv && \
	$$venv/bin/python -m pip -q install --upgrade pip && \
	$$venv/bin/pip -q install -e "$(EXAMPLE)[dev]" && \
	( cd $(EXAMPLE) && $$venv/bin/pytest -q ) && \
	$(PY) $(SKILL)/scripts/check_cli.py --timeout 30 -- \
		$$venv/bin/pseq stats $(EXAMPLE)/examples/sample.fa

style:
	$(PY) .github/check_style.py

check: test audit style refs

demo:
	cd $(SKILL) && $(PY) scripts/demo_gallery.py

demo-loaders:
	cd $(SKILL) && $(PY) scripts/demo_gallery.py --loaders

demo-palettes:
	cd $(SKILL) && $(PY) scripts/demo_gallery.py --palettes

demo-cards:
	cd $(SKILL) && $(PY) scripts/demo_gallery.py --cards

previews:
	$(PY) docs/render_previews.py

palette:
	cd $(SKILL) && $(PY) scripts/palette.py --contrast

palettes:
	cd $(SKILL) && $(PY) scripts/palette.py --palettes

package: clean
	# zip updates an existing archive instead of replacing it, so a stale entry
	# survives every rebuild until the file itself is removed.
	rm -f dist/cli-devops-with-ultimate-ui.skill
	mkdir -p dist
	# Zipped from a staging copy on the local disk, so the bundle carries the
	# skill and nothing the working tree accumulated around it.
	stage=$$(mktemp -d) && \
	cp -R $(SKILL)/. $$stage/ && \
	find $$stage \( -name '._*' -o -name '.DS_Store' \) -delete && \
	( cd $$stage && zip -qrX $(CURDIR)/dist/cli-devops-with-ultimate-ui.skill . \
		-x '*__pycache__*' '*.pyc' ) && \
	rm -rf $$stage
	@echo "built dist/cli-devops-with-ultimate-ui.skill"

install:
	mkdir -p $(CLAUDE_SKILLS)
	rm -rf $(INSTALLED)
	cp -R $(SKILL) $(INSTALLED)
	@echo "installed $(INSTALLED)"

install-codex:
	mkdir -p $(CODEX_SKILLS)
	rm -rf $(CODEX_SKILLS)/$(NAME)
	cp -R $(SKILL) $(CODEX_SKILLS)/$(NAME)
	@echo "installed $(CODEX_SKILLS)/$(NAME)"

# link, not copy: an edit in this tree is live in the next session
install-gemini:
	gemini skills link $(CURDIR)/$(SKILL)

install-all: install install-codex

uninstall:
	rm -rf $(INSTALLED) $(CODEX_SKILLS)/$(NAME)
	@echo "removed $(INSTALLED) and $(CODEX_SKILLS)/$(NAME)"

# Drift between the repository and the installed copy is silent otherwise: the
# model lists a skill by name and then cannot load it.
verify-install:
	@test -d $(INSTALLED) || { echo "not installed; run: make install"; exit 1; }
	@diff -r -x '__pycache__' -x '*.pyc' -x '._*' -x '.DS_Store' $(SKILL) $(INSTALLED) >/dev/null \
		&& echo "installed copy matches the repository" \
		|| { echo "installed copy differs; run: make install"; exit 1; }

clean:
	find . -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true
	find . -name '*.pyc' -delete
	find . -name '._*' -not -path './.git/*' -delete 2>/dev/null || true
