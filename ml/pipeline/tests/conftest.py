import shutil

import pytest

from ml.pipeline.orchestrator import Pipeline
from ml.pipeline.storage import LocalStorage
from ml.pipeline.tests import support


@pytest.fixture(scope="session")
def pictures(tmp_path_factory):
    """Ten classes of SYNTHETIC pictures. Tests only read this folder."""
    return support.make_folders(tmp_path_factory.mktemp("pictures") / "data")


@pytest.fixture(scope="session")
def _finished(tmp_path_factory, pictures):
    """One complete run up to 'approval pending', with an agreed test limit."""
    folder = tmp_path_factory.mktemp("finished")
    storage, _ = support.checked(folder, pictures)
    pipeline = Pipeline(storage)
    pipeline.create(support.plan(), support.gates())
    state = pipeline.run("run-1")
    assert state["status"] == "APPROVAL_PENDING", [a["error"] for s in state["stages"].values() for a in s["attempts"] if a["error"]]
    return storage.root


@pytest.fixture(scope="session")
def finished(_finished):
    """Read only."""
    return Pipeline(LocalStorage(_finished))


@pytest.fixture
def finished_copy(_finished, tmp_path):
    shutil.copytree(_finished, tmp_path / "workspace")
    storage = LocalStorage(tmp_path / "workspace")
    support.name_people(storage)
    return Pipeline(storage)


@pytest.fixture
def ready(tmp_path, pictures):
    """A validated SYNTHETIC dataset without any run."""
    storage, report = support.checked(tmp_path, pictures)
    assert report["status"] == "VALIDATED"
    return Pipeline(storage)


@pytest.fixture(autouse=True, scope="session")
def _few_threads():
    """Small pictures train faster with few threads, and two test parts can run side by side."""
    import torch
    torch.set_num_threads(2)
