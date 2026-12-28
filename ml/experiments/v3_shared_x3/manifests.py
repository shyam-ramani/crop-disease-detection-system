"""The only door to the photo lists for X3 training. It checks the hashes, and it opens the test lists only after the choice is written down."""

import hashlib
import json
import os

from ml.experiments.v3_shared_x3.audit_files import HERE
from ml.v3_candidate import data_sources as ds

TRAINING, TESTS = "train_val_manifest.csv", "locked_test_manifest.csv"


class Refused(RuntimeError):
    pass


def _rows(name):
    path = os.path.join(HERE, "data", name)
    with open(os.path.join(HERE, "data", "manifest_hashes.json"), encoding="utf-8") as f:
        wanted = json.load(f)[name]
    with open(path, "rb") as f:
        if hashlib.sha256(f.read()).hexdigest() != wanted:
            raise Refused(f"{name} was changed after it was locked")
    return ds.rows(path)


def plan():
    with open(os.path.join(HERE, "configs", "plan.json"), encoding="utf-8") as f:
        return json.load(f)


def training_rows(fold="full", settings=None):
    """(train, val, dev_test) for "full", "D1" or "D2". Refuses until the Project Lead has approved the plan."""
    if (settings or plan())["status"] != "APPROVED":
        raise Refused("the training plan is not approved")
    rows, column = _rows(TRAINING), "role" if fold == "full" else fold
    if {r["role"] for r in rows} - {"train", "val"}:
        raise Refused("a test photo is in the training list")
    return tuple([r for r in rows if r[column] == k] for k in ("train", "val", "dev_test"))


def locked_rows(choice_file):
    """The locked photos. Needs the file with the final choice, so that no test result can influence that choice."""
    if not os.path.exists(choice_file):
        raise Refused("no final choice is written down, so the test photos stay closed")
    with open(choice_file, encoding="utf-8") as f:
        choice = json.load(f)
    if not {"experiment", "checkpoint_sha256", "reason"} <= set(choice):
        raise Refused("the choice must name the experiment, the checkpoint hash and the reason")
    return _rows(TESTS)
