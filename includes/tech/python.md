**Python + uv**
- Type hints on every function. Add packages with `uv add`, never `pip install`.
- Notebooks and scripts stay thin; reusable logic lives in the package.
- Tests: `uv run pytest`. One test: `uv run pytest path/to/test_file.py::test_name`.
- Lint: `uv run ruff check .` and `uv run ruff format .`.
