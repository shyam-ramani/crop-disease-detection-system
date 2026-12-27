"""What the application may show for every kind of answer of the AI service.

    .\\venv\\Scripts\\python.exe tests\\contract\\display_cases.py

writes docs/integration-resolution/contracts/display-rule-cases.json for the tests of the backend and the app.
All scores are MADE UP. The rule itself is the one of the existing contract; nothing in it is new.
"""

import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contract import export_contract as contract

FILE = os.path.join(contract._SERVICE, "..", "docs", "integration-resolution", "contracts", "display-rule-cases.json")
NAME, HELD_BACK, ERROR = "SHOW_NAME", "HELD_BACK", "NO_RESULT"
RULE = {
    NAME: "Show displayable_class as a possible disease. Only for prediction_status ACCEPTED, displayable_class not null and low_confidence false.",
    HELD_BACK: "Show advisory_message, or a fixed text if it is missing. No name, no 'healthy', no percentage, no alternatives, no advice for a disease.",
    ERROR: "Show an error. Save nothing that looks like a result.",
}


def cases():
    v1, blurred = contract._v1, contract.synthetic.textured_image().filter(contract.ImageFilter.GaussianBlur(8))
    accepted = v1("cotton", "bacterial_blight", "accepted")
    out = []

    def add(name, show, why, body, status=200):
        out.append({"name": name, "show": show, "why": why, "status": status, **({"text": body} if isinstance(body, str) else {"body": body})})

    def changed(drop=(), **values):
        return {**{k: v for k, v in copy.deepcopy(accepted).items() if k not in drop}, **values}

    add("accepted", NAME, "Status ACCEPTED", accepted)
    add("accepted_healthy", NAME, "Status ACCEPTED. 'Healthy' is a class like the others", v1("cotton", "healthy", "accepted"))
    add("low_confidence", HELD_BACK, "Status LOW_CONFIDENCE", v1("cotton", "bacterial_blight", "low"))
    add("low_confidence_healthy", HELD_BACK, "An uncertain 'healthy' is as risky as an uncertain disease", v1("cotton", "healthy", "low"))
    add("two_classes_close", HELD_BACK, "Status AMBIGUOUS", v1("groundnut", "early_leaf_spot", "ambiguous"))
    add("poor_photo", HELD_BACK, "Status REVIEW_REQUIRED: blurred, although the score is high", v1("groundnut", "rust", "accepted", blurred))
    add("disputed_label", HELD_BACK, "Status REVIEW_REQUIRED: the rosette label is not verified", v1("groundnut", "rosette_virus", "accepted"))
    add("unknown_disease", HELD_BACK, "Status UNKNOWN. V1 never sends it today",
        changed(prediction_status="UNKNOWN", displayable_class=None, low_confidence=True, do_not_rely_on_prediction=True))
    add("status_missing", HELD_BACK, "An old or broken service", changed(drop=("prediction_status", "displayable_class")))
    add("status_null", HELD_BACK, "No status is not a permission", changed(prediction_status=None))
    add("status_unexpected", HELD_BACK, "A new status that the application does not know", changed(prediction_status="PROBABLY_FINE"))
    add("status_rejected", HELD_BACK, "Status REJECTED. V1 never sends it today", changed(prediction_status="REJECTED", displayable_class=None, low_confidence=True))
    add("status_error", HELD_BACK, "Status ERROR inside an answer that is otherwise complete", changed(prediction_status="ERROR"))
    add("status_other_spelling", HELD_BACK, "Only the exact word counts", changed(prediction_status="accepted"))
    add("accepted_without_displayable_class", HELD_BACK, "Both fields must agree", changed(displayable_class=None))
    add("accepted_but_low_confidence", HELD_BACK, "Contradicting fields", changed(low_confidence=True))
    add("accepted_without_low_confidence", HELD_BACK, "The field must be there and be false", changed(drop=("low_confidence",)))
    add("answer_for_another_crop", ERROR, "Asked for cotton, answered for groundnut", v1("groundnut", "rust", "accepted"))
    add("class_missing", ERROR, "Malformed", changed(drop=("predicted_class",)))
    add("not_json", ERROR, "Malformed", "<html>healthy</html>")
    for status, code, why in ((401, "UNAUTHORIZED", "Proposed code: wrong or missing key of the backend. Never the farmer's fault"),
                              (500, "INFERENCE_FAILED", "Failed"), (503, "MODEL_UNAVAILABLE", "Try later"), (504, "INFERENCE_TIMEOUT", "Try later")):
        add(f"http_{status}", ERROR, why, {"success": False, "error": "Example text.", "error_code": code}, status)
    return out


def document():
    return {"note": "MADE-UP answers of POST /predict/{crop} for tests. The request was for the crop in 'body', except in 'answer_for_another_crop'.",
            "rule": RULE, "cases": cases()}


if __name__ == "__main__":
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(document(), f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(len(cases()), "cases")
