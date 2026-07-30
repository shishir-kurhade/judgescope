.PHONY: install check demo
install:
	python -m pip install -e '.[dev]'
check:
	ruff format --check .
	ruff check .
	mypy
	pytest
demo:
	llm-eval validate datasets/exampletel/cases.jsonl

