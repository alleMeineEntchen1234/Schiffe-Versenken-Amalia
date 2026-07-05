#!/usr/bin/env bash

clear

if ! uv run mypy --check-untyped-defs --follow-untyped-imports main.py >/dev/null; then
	echo "mypy"
	uv run mypy --check-untyped-defs --follow-untyped-imports main.py
fi



if ! uv run deptry . 2>/dev/null; then
	echo "deptry"
	uv run deptry .
fi
if ! uvx ruff check . --fix >/dev/null; then
	echo "ruff"
	uv run ruff check . --fix
fi