# MSA 302 -- Lab 4: REST Redesign (from RPC to REST)
# Usage: make install | run | run-frozen | replay | test | test-m1 | test-m2 | test-m3 |
#        test-legacy | test-hidden | lint | clean
PY ?= python3
PYTEST = $(PY) -m pytest -q --tb=short

.PHONY: install run run-frozen replay test test-m1 test-m2 test-m3 test-legacy test-hidden lint clean

install:
	$(PY) -m pip install -r requirements.txt

run:
	$(PY) -m rest_api

run-frozen:
	$(PY) -m rest_api --frozen

replay:
	$(PY) -m legacy_rpc.replay data/tablet_log.json

test:
	$(PYTEST) tests

test-m1:
	$(PYTEST) -m m1 tests

test-m2:
	$(PYTEST) -m m2 tests

test-m3:
	$(PYTEST) -m m3 tests

test-legacy:
	$(PYTEST) legacy_rpc/tests

test-hidden:
	@if [ -d tests_hidden ]; then $(PYTEST) tests_hidden; \
	else echo "tests_hidden/ is kept by the lecturer (12 code marks are measured with it)"; fi

lint:
	$(PY) -m compileall -q .
	@if $(PY) -c "import pyflakes" 2>/dev/null; then $(PY) -m pyflakes .; \
	else echo "pyflakes not installed (optional)"; fi

clean:
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
	find . -name '*.pyc' -delete
	rm -rf .pytest_cache .hypothesis build dist *.egg-info *.db
