# perpetua — reproducible, hermetic build. Pure stdlib core; no network at runtime.
FROM python:3.12-slim

WORKDIR /app
COPY . /app

# Editable install with dev extras (pytest). Core has zero runtime dependencies.
RUN python -m pip install --upgrade pip \
 && python -m pip install -e ".[dev]"

# Run the test suite at build time so a green image means a green suite.
RUN python -m pytest -q

# Default: the 60-second demo tour.
CMD ["python", "examples/demo.py"]
