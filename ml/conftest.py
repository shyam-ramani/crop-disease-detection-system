import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pytest  # noqa: E402

import pytest_storage  # noqa: E402


def pytest_configure():
    pytest_storage.use("pytest-ml")


_ACROSS_DRIVES = ("test_deduplication_and_quarantine", "test_damaged_and_tiny_images_are_excluded")


@pytest.fixture(autouse=True)
def _paths_across_drives(request, monkeypatch):
    """Two older scripts write paths relative to the project. Windows has no such path from C: to the test folder on D:, so these two tests get the full path."""
    if request.node.name in _ACROSS_DRIVES:
        real = os.path.relpath

        def relpath(path, start=os.curdir):
            try:
                return real(path, start)
            except ValueError:
                return os.path.abspath(path)
        monkeypatch.setattr(os.path, "relpath", relpath)
