#!/bin/sh
uv tool run ruff check
uv tool run ty check
uv tool run ruff format
uv run pytest