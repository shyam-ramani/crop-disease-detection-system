"""Command line. Run from the project folder: ml/.venv/Scripts/python -m ml.pipeline --help

No command deploys a model or changes the service.
"""

import argparse
import sys
from pathlib import Path

from ml.pipeline.common import PipelineError, read_json
from ml.pipeline.storage import DEFAULT_WORKSPACE, LocalStorage


def _ask(text: str) -> str:
    """A decision needs a person at a keyboard. A script or a scheduled job is refused."""
    try:
        if sys.stdin.isatty():
            return input(text)
    except EOFError:  # Windows calls its empty device a terminal
        pass
    raise PipelineError("person_required", "This command must be used by a person in a terminal.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m ml.pipeline", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workspace", default=str(DEFAULT_WORKSPACE))
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name, text, *names, **options):
        p = commands.add_parser(name, help=text)
        for n in names:
            p.add_argument(n)
        for o, kwargs in options.items():
            p.add_argument(f"--{o.replace('_', '-')}", **kwargs)

    add("register", "register a dataset from its declaration (JSON)", "declaration")
    add("validate", "check a registered dataset", "dataset_id", "version")
    add("dataset-status", "show the history of a dataset", "dataset_id", "version")
    add("review-dataset", "a person accepts the open points of a dataset", "dataset_id", "version", "reviewer_id", accept={"nargs": "+", "required": True}, reason={"required": True})
    add("split-preview", "show a possible split without saving it", "dataset_id", "version", similarity={"type": float})
    add("run", "create a run from its plan (JSON) and start it", "plan", gates={})
    add("resume", "continue a run", "run_id", retry={"action": "store_true"})
    add("run-status", "show a run", "run_id")
    add("models", "list the models of the pipeline")
    add("model", "check and show one model", "model_id", "version")
    add("approval-form", "write an empty approval form", "model_id", "version", "file")
    add("decide", "a person approves or rejects a model", "run_id", "form")
    add("handoff", "prepare the package of an approved model", "run_id", "person_id")
    add("record-deployment", "write down that people deployed a model", "model_id", "version", "person_id", "reference")
    add("withdraw", "take a model out of use in the list", "model_id", "version", "person_id", "reason")
    add("verify-package", "check the files of a package", "folder")
    a = parser.parse_args(argv)
    try:
        print(_run(a))
        return 0
    except PipelineError as exc:
        print(f"Stopped ({exc.code}): {exc}", file=sys.stderr)
        return 1


def _run(a):
    from ml.pipeline import approval, datasets, handoff, registry, splits, validation  # torch is slow to load, so only now
    from ml.pipeline.orchestrator import Pipeline, pretty
    if a.command == "verify-package":
        bad = handoff.verify(Path(a.folder))
        if bad:
            raise PipelineError("artifact_changed", f"Missing or changed: {bad}")
        return "All files match."
    s = LocalStorage(a.workspace)
    pipeline = Pipeline(s)
    if a.command == "register":
        path = Path(a.declaration)
        out = {k: v for k, v in datasets.register(s, read_json(path), base=path.parent).items() if k != "sources"}
    elif a.command == "validate":
        out = validation.validate(s, a.dataset_id, a.version)
    elif a.command == "dataset-status":
        out = s.events(f"{datasets.key(a.dataset_id, a.version)}/events.jsonl")
    elif a.command == "review-dataset":
        out = validation.review(s, a.dataset_id, a.version, a.reviewer_id, a.accept, a.reason, _ask(f"Type '{a.dataset_id} {a.version}' to accept these points: "))
    elif a.command == "split-preview":
        out = splits.preview(s, a.dataset_id, a.version, {"visual_similarity": a.similarity})
    elif a.command == "run":
        plan = read_json(a.plan)
        pipeline.create(plan, read_json(a.gates) if a.gates else None)
        out = _summary(pipeline.run(plan["run_id"]))
    elif a.command == "resume":
        out = _summary(pipeline.run(a.run_id, retry=a.retry))
    elif a.command == "run-status":
        out = _summary(pipeline.state(a.run_id))
    elif a.command == "models":
        out = registry.overview(s)
    elif a.command == "model":
        out = {"entry": registry.entry(s, a.model_id, a.version), "history": registry.history(s, a.model_id, a.version)}
    elif a.command == "approval-form":
        with open(a.file, "x", encoding="utf-8") as f:
            f.write(pretty(approval.template(registry.entry(s, a.model_id, a.version))) + "\n")
        out = f"Written: {a.file}"
    elif a.command == "decide":
        form = read_json(a.form)
        out = pipeline.decide(a.run_id, form, _ask(f"Decision {form.get('decision')}. Type '{form.get('model_id')} {form.get('version')}' to confirm: "))
    elif a.command == "handoff":
        out = pipeline.hand_over(a.run_id, a.person_id)
    elif a.command == "record-deployment":
        out = registry.record_deployment(s, a.model_id, a.version, a.person_id, a.reference, _ask(f"Type '{a.model_id} {a.version}' to confirm: "))
    else:
        out = registry.withdraw(s, a.model_id, a.version, a.person_id, a.reason)
    return out if isinstance(out, str) else pretty(out)


def _summary(state):
    def last(stage):
        a = stage["attempts"][-1] if stage["attempts"] else {}
        return {"status": stage["status"], "attempts": len(stage["attempts"]), **({"error": a["error"]} if a.get("error") else {})}
    return {"run_id": state["run_id"], "status": state["status"], "stages": {k: last(v) for k, v in state["stages"].items()}}


if __name__ == "__main__":
    sys.exit(main())
