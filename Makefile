# perpetua — convenience targets. Pure stdlib core; matplotlib only for plots.
PYTHON ?= python

.PHONY: help install install-plots test demo bench bench-plots docker clean

help:
	@echo "perpetua make targets:"
	@echo "  make install       editable install with dev extras (pytest)"
	@echo "  make install-plots editable install with dev + matplotlib (plots)"
	@echo "  make test          run the test suite"
	@echo "  make demo          run the 60-second demo tour"
	@echo "  make bench         regenerate benchmarks/results.csv (no plots)"
	@echo "  make bench-plots   regenerate results.csv + PNG plots (needs matplotlib)"
	@echo "  make docker        build the hermetic Docker image (runs tests)"
	@echo "  make clean         remove caches and build artifacts"

install:
	$(PYTHON) -m pip install -e ".[dev]"

install-plots:
	$(PYTHON) -m pip install -e ".[dev,plots]"

test:
	$(PYTHON) -m pytest -q

demo:
	$(PYTHON) examples/demo.py

bench:
	$(PYTHON) -m perpetua.report --seed 7 --sessions 15 30 60 120 --turns 40

bench-plots:
	$(PYTHON) -m perpetua.report --seed 7 --sessions 15 30 60 120 --turns 40 --plots

docker:
	docker build -t perpetua .

clean:
	rm -rf build dist *.egg-info .pytest_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
