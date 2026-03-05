.DEFAULT_GOAL := help

.RECIPEPREFIX := >

PYTHON := python3
VENV := .venv
VENV_PY := $(VENV)/bin/python
PYTHONPATH := src

.PHONY: help
help:
> @printf "%s\n" "Targets:" \
> 	"  setup  - create local venv (no network)" \
> 	"  demo   - validate examples and generate artifacts/report.md" \
> 	"  test   - run unit tests" \
> 	"  lint   - compile + validate (stdlib-only lint)" \
> 	"  clean  - remove build/demo artifacts"

.PHONY: setup
setup:
> @test -x "$(VENV_PY)" || $(PYTHON) -m venv "$(VENV)"
> @$(VENV_PY) -c "import sys; assert sys.version_info >= (3,11), sys.version"

.PHONY: demo
demo: setup
> @mkdir -p artifacts
> @PYTHONPATH="$(PYTHONPATH)" $(VENV_PY) -m portfolio_proof validate --examples examples
> @PYTHONPATH="$(PYTHONPATH)" $(VENV_PY) -m portfolio_proof report --examples examples --out artifacts/report.md
> @printf "%s\n" "Wrote artifacts/report.md"

.PHONY: test
test: setup
> @PYTHONPATH="$(PYTHONPATH)" $(VENV_PY) -m unittest discover -s tests -p "test_*.py" -v

.PHONY: lint
lint: setup
> @$(VENV_PY) -m compileall -q src tests
> @PYTHONPATH="$(PYTHONPATH)" $(VENV_PY) -m portfolio_proof validate --examples examples

.PHONY: clean
clean:
> @rm -rf artifacts
