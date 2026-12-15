
.PHONY: test lint all

test:
	python3 -m pytest

lint:
	ruff check .

all: lint test
