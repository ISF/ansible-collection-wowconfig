# Developer shortcuts. `make test` = unit + local integration.
VENV ?= .venv
PY := $(VENV)/bin/python

.PHONY: test unit integration sanity venv build hooks

test: unit integration

venv: $(PY)
$(PY):
	python3 -m venv $(VENV)
	$(PY) -m pip install -q pytest 'ansible-core>=2.16'

unit: $(PY)
	$(PY) -m pytest -q tests/unit

integration:
	tests/integration/run-local.sh

# ansible-test needs the checkout at .../ansible_collections/wowconfig/client.
sanity:
	tests/sanity/run.sh

build:
	ansible-galaxy collection build --force

# Refuse direct pushes to main (override: ALLOW_PUSH_MAIN=1 git push ...).
hooks:
	ln -sf ../../scripts/pre-push .git/hooks/pre-push
	@echo "pre-push hook installed"
