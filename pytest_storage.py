"""Keeps the temporary files of the Python tests on drive D: on Windows. A full run writes several GB.

Each conftest.py names its own folder. Pytest makes a new numbered folder in it for every run and keeps the last
three, so runs at the same time never share files. Only the test process and the programs it starts are affected.

Another place: set SMART_CROP_TEST_TEMP to a folder. Other systems than Windows keep their normal temporary folder.
"""

import os
import tempfile

import pytest

VARIABLE = "SMART_CROP_TEST_TEMP"
DEFAULT = r"D:\SmartCropHealth_TestTemp"
_suites = set()


def use(suite):
    """Call from pytest_configure. Two suites in one run share the folder "pytest-shared"."""
    base = os.environ.get(VARIABLE) or (DEFAULT if os.name == "nt" else None)
    if base is None:
        return
    _suites.add(suite)
    folder = os.path.join(os.path.abspath(base), suite if len(_suites) == 1 else "pytest-shared")
    try:
        os.makedirs(folder, exist_ok=True)
        with tempfile.TemporaryFile(dir=folder) as f:
            f.write(b"test")
    except OSError as error:
        raise pytest.UsageError(
            f"The tests cannot write their temporary files to {folder} ({error}). Connect the drive, or set {VARIABLE} "
            "to a folder on a drive with at least 10 GB free. The normal temporary folder is not used instead, because "
            "the tests could fill drive C:."
        ) from error
    os.environ.update(TEMP=folder, TMP=folder, TMPDIR=folder)
    tempfile.tempdir = folder
