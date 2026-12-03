# Check that this tag exists for the Python version in pyproject.toml.
ARG UV_TAG=python3.15-rc-trixie
FROM ghcr.io/astral-sh/uv:${UV_TAG}

# the git_* tools run git inside the container
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# dependencies first, so code changes do not reinstall everything
# (dev dependencies stay: run_lint and run_tests call ruff, mypy and pytest)
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

COPY README.md ./
COPY src ./src
RUN uv sync --locked

CMD ["uv", "run", "python", "-m", "standard_harness"]