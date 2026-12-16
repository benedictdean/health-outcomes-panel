.PHONY: data db test lint all

data:
	python src/hop/ingest.py

db:
	python src/hop/db.py

test:
	python -m pytest

lint:
	ruff check .

all: lint test
