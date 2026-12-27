"""Static checks for problems that Windows hides and Linux shows. They do not replace a test run on Linux."""

import ast
import json
import os
import re
from collections import Counter

import pytest

from app.utils.artifacts import resolve_contained_path

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SERVICE = os.path.join(REPO, "ai-service", "app")
TREES = [SERVICE, os.path.join(REPO, "ai-service", "tests"), os.path.join(REPO, "ai-service", "benchmarks"),
         *(os.path.join(REPO, "ml", d) for d in ("inference", "evaluation", "experiments", "training", "knowledge_base"))]
ARTIFACTS = os.path.join(REPO, "ml", "experiments", "e5b2", "inference_artifacts")


def sources():
    for tree in TREES:
        for root, folders, names in os.walk(tree):
            folders[:] = [d for d in folders if d not in ("__pycache__", "staging_runs", "data", "outputs", "venv", ".venv")]
            yield from (os.path.join(root, n) for n in names if n.endswith(".py"))


def exists_with_this_case(path):
    """os.path.exists ignores upper and lower case on Windows, but Linux does not."""
    folder, name = os.path.split(path)
    return folder == path or (os.path.isdir(folder) and name in os.listdir(folder) and (folder == REPO or exists_with_this_case(folder)))


def test_every_source_file_is_utf8_and_python_3_12():
    files = list(sources())
    assert len(files) > 50
    for path in files:
        with open(path, encoding="utf-8") as f:
            ast.parse(f.read(), path, feature_version=(3, 12))


def test_no_two_files_differ_only_in_case():
    for tree in TREES:
        for root, _, names in os.walk(tree):
            assert max(Counter(n.lower() for n in names).values(), default=1) == 1, root


def test_the_service_uses_no_windows_only_module_or_path():
    windows = re.compile(r"\b(winreg|msvcrt|winsound|_winapi|ctypes\.windll|os\.startfile)\b|['\"][A-Za-z]:[\\/]")
    for root, _, names in os.walk(SERVICE):
        for name in (n for n in names if n.endswith(".py")):
            with open(os.path.join(root, name), encoding="utf-8") as f:
                found = [line.strip() for line in f if windows.search(line)]
            assert not found, (name, found)


def test_model_files_are_found_with_their_exact_case():
    with open(os.path.join(REPO, "ai-service", "model_registry.json"), encoding="utf-8") as f:
        entries = json.load(f)["models"].values()
    names = [os.path.join(REPO, "ml", "models", e[k]) for e in entries for k in ("checkpoint", "config")]
    if not os.path.isdir(ARTIFACTS):
        pytest.skip("the V2 files are not on this computer")
    for root, _, files in os.walk(ARTIFACTS):
        for file in (f for f in files if f.endswith(".json")):
            with open(os.path.join(root, file), encoding="utf-8") as f:
                config = json.load(f)
            # These files store Windows separators. The service splits them itself, on every system.
            names += [resolve_contained_path(ARTIFACTS, config[k]) for k in ("checkpoint_relpath", "params_npz") if config.get(k)]
    assert len(names) >= 10
    missing = [n for n in names if not os.path.exists(n)]
    if missing:
        pytest.skip(f"{len(missing)} model files are not on this computer")
    assert not [n for n in names if not exists_with_this_case(os.path.normpath(n))]
