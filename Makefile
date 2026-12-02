# Developer shortcuts. `make test` = unit + local integration.
VENV ?= .venv
PY := $(VENV)/bin/python

.PHONY: test unit integration sanity venv build hooks docs-lint changelog-lint docs

test: unit integration

venv: $(PY)
$(PY):
	python3 -m venv $(VENV)
	$(PY) -m pip install -q pytest 'ansible-core>=2.16'

unit: $(PY)
	$(PY) -m pytest -q tests/unit

integration:
	tests/integration/run-local.sh

# ansible-test needs the checkout at .../ansible_collections/isf/wowconfig.
sanity:
	tests/sanity/run.sh

build:
	ansible-galaxy collection build --force

# Docs and changelog lint (pip install antsibull-docs antsibull-changelog).
docs-lint:
	tests/docs/lint.sh

changelog-lint:
	antsibull-changelog lint

# HTML docs site into $(DEST)/html, outside the repo (make docs DEST=/some/dir).
docs:
	@test -n "$(DEST)" || { echo "usage: make docs DEST=<dir>"; exit 2; }
	scripts/build-docs.sh "$(DEST)"

# Refuse direct pushes to main (override: ALLOW_PUSH_MAIN=1 git push ...).
hooks:
	ln -sf ../../scripts/pre-push .git/hooks/pre-push
	@echo "pre-push hook installed"
