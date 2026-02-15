# Tests

Pytest suite for DNA analysis. Run from **project root**: `pytest` or `pytest tests/ -v`.

- **Sample data** in `sample_data/` is minimal Ancestry-format `.txt`; tests do not require real DNA files or network.
- **When you add a new function or module:** add or extend tests in the appropriate `test_*.py` file (or create one) and run `pytest` before committing.
