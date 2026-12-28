import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
import pytest_storage  # noqa: E402


def pytest_configure():
    pytest_storage.use("pytest-shared")
