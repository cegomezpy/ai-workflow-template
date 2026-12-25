**Django / DRF** (in `{{ backend_dir }}`)
- Type hints everywhere. Money uses `Decimal`, never `float`.
- Views stay thin. Endpoints require authentication unless they are public on purpose.
- Every model change includes its migration.
- Tests: `python -m pytest -q`. One test: `python -m pytest path/to/test_file.py::test_name`.
- Lint: `ruff check .` and `ruff format .`.
