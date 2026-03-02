# Contributing

Contributions are welcome. To keep the project maintainable:

1. **Run tests before submitting.** From the project root:
   ```bash
   pip install -r requirements-dev.txt
   pytest
   ```
2. **Add tests** for new behavior. Place tests in `tests/test_*.py` and use sample data in `tests/sample_data/` when needed.
3. **Open an issue** for bugs or feature ideas so we can discuss before larger changes.
4. **Submit a pull request** with a clear description of the change. Ensure CI (if enabled) and `pytest` pass.

This project uses test-driven development: the test suite runs on sample data and mocks, with no real DNA files or network required for unit tests.
