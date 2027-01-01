from contextlib import contextmanager

@contextmanager
def raises(exc_type):
    try:
        yield
    except exc_type:
        return
    raise AssertionError(f"Expected {exc_type.__name__} to be raised, but no matching exception occurred.")

if __name__ == "__main__":
    raise SystemExit(
        "ERROR: src/pytest.py is a minimal offline stub shadowing real pytest. "
        "Run 'python3 scripts/run_pytest_compat.py' or 'python3 -m pytest -o pythonpath=src' instead."
    )
