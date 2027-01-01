"""Write the candidate's own registry file. The registry of the service is only read, never written."""

import json
import os

from ml.pipeline.common import sha256_file
from ml.v3_candidate import data_sources as ds


def main():
    def load(*p):
        with open(os.path.join(ds.HERE, *p), encoding="utf-8") as f:
            return json.load(f)
    result, plan = load("results", "evaluation.json"), load("configs", "plan.json")
    f1 = {k: v["macro_f1_on_shared_tuning_photos"] for k, v in result["tuning"].items()}
    chosen = "X1" if f1["X2"] < f1["X1"] - 0.02 else "X2"  # the rule in plan.json
    t = load("results", f"training_{chosen}.json")
    entry = {"name": f"v3_joint_efficientnet_b0_{chosen.lower()}", "version": "3.0.0-candidate.1", "status": "REVIEW_REQUIRED", "use": "RESEARCH_ONLY",
             "used_by_the_service": False, "commercial_use": "BLOCKED_LICENCE_UNRESOLVED", "expert_review": "PENDING", "gujarat_validation": "NOT_DONE",
             "chosen_by": plan["candidate_rule"], "tuning_macro_f1": f1, "checkpoint": t["checkpoint"], "checkpoint_sha256": t["checkpoint_sha256"],
             "weights_checksum": t["weights_checksum"], "classes": t["classes"], "manifest_sha256": t["manifest_sha256"],
             "input": "upright, RGB, shorter side reduced to 256 (bilinear), JPEG quality 92, squashed to 224 x 224 (ml/v3_candidate/prepare_tests.py: v3_input)",
             "limits": result["limits"][f"V3 {chosen}"], "report": "docs/model-v3/FINAL_V3_TRAINING_REPORT.md"}
    with open(os.path.join(ds.HERE, "candidate_registry.json"), "w", encoding="utf-8") as f:
        json.dump({"note": "Research candidates. The service does not read this file.", "candidates": [entry]}, f, indent=1)
    print(entry["name"], entry["status"], f1)


if __name__ == "__main__":
    main()
