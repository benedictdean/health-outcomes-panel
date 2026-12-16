
.PHONY: data test lint all

data:
	python src/hop/ingest.py

test:
	python -m pytest

lint:
	ruff check .

all: lint test
