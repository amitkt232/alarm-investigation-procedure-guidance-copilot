.PHONY: install run test lint ingest
install:
	pip install -e '.[dev]'
run:
	docker compose up --build
test:
	pytest -q
lint:
	ruff check .
ingest:
	python -m rag.ingestion.build_index
