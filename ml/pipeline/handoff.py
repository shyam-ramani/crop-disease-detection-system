"""Check that the present service could load a model, and prepare a package for Member 2. Nothing is installed or switched on."""

import json

import numpy as np
import torch
from PIL import Image

from ml.inference import CropDiseasePredictor
from ml.pipeline import approval, preprocessing, registry
from ml.pipeline.common import SERVICE_REGISTRY, PipelineError, production_classes, read_json, sha256_file


def service_config(crop: str, architecture: str, classes: list, temperature: float, limit: float, prep: dict) -> dict:
    """The configuration file that the V1 loader reads."""
    return {"crop": crop, "arch": architecture, "num_classes": len(classes), "class_names": classes, "temperature": temperature,
            "low_confidence_threshold": limit, "preprocessing": preprocessing.service_value(prep)}


def service_compatibility(checkpoint, config_path, prep: dict) -> dict:
    """Load the model with the service's own class and compare its photo preparation with ours."""
    cfg, reasons = read_json(config_path), []
    if cfg["arch"] != "efficientnet_b0":
        reasons.append("The service loads EfficientNet-B0 only.")
    if cfg["class_names"] != production_classes(cfg["crop"]):
        reasons.append("The class list or its order differs from the live model. This needs an approved change of the class mapping.")
    if not reasons:
        try:
            predictor = CropDiseasePredictor(checkpoint, config_path, device="cpu")
            photo = Image.fromarray(np.random.default_rng(0).integers(0, 255, (300, 420, 3), dtype=np.uint8))
            if not torch.equal(predictor.transform(photo), preprocessing.transform(prep)(photo)):
                reasons.append("The service would prepare photos differently.")
            predictor.predict(photo)
        except Exception as exc:  # the reason is for the report; the model stays blocked
            reasons.append(f"The service's loader refused the model: {type(exc).__name__}: {exc}")
    return {"compatible": not reasons, "reasons": reasons, "checked_with": "ml.inference.CropDiseasePredictor"}


def create(storage, model_id: str, version: str, person_id: str) -> dict:
    """Build the package of an approved model."""
    e = registry.entry(storage, model_id, version)
    person = approval.authorised(storage, person_id, "release_manager")
    if registry.state(storage, model_id, version) != "APPROVED":
        raise PipelineError("not_approved", "Only an approved model gets a deployment package.")
    folder, live = f"handoff/{model_id}/{version}", read_json(SERVICE_REGISTRY)["models"][e["crop"]]
    if storage.exists(f"{folder}/manifest.json"):
        raise PipelineError("already_exists", "The package exists. It is never replaced.")
    checkpoint_name, config_name = f"{model_id}-{version}.pt", f"{model_id}-{version}_config.json"
    if e["service_config"]["class_names"] != live["class_names"]:
        raise PipelineError("class_mapping_changed", "The live class list differs from the one of this model.")
    parts = {checkpoint_name: storage.put_file(f"{folder}/{checkpoint_name}", storage.local_path(e["checkpoint"]["path"])),
             config_name: storage.put_json(f"{folder}/{config_name}", e["service_config"])}
    check = service_compatibility(storage.local_path(f"{folder}/{checkpoint_name}"), storage.local_path(f"{folder}/{config_name}"), e["preprocessing"])
    if not check["compatible"] or parts[checkpoint_name] != e["checkpoint"]["sha256"]:
        raise PipelineError("not_servable", f"The package failed its check: {check['reasons']}")
    c = e["service_config"]
    parts["proposed_registry_entry.json"] = storage.put_json(f"{folder}/proposed_registry_entry.json", {e["crop"]: {
        "model_name": model_id, "model_version": version, "arch": c["arch"], "checkpoint": checkpoint_name, "checkpoint_sha256": parts[checkpoint_name],
        "config": config_name, "class_names": c["class_names"], "temperature": c["temperature"], "low_confidence_threshold": c["low_confidence_threshold"],
        "preprocessing": c["preprocessing"]}})
    parts["rollback_registry_entry.json"] = storage.put_json(f"{folder}/rollback_registry_entry.json", {e["crop"]: live})
    decision = registry.history(storage, model_id, version)[-1]
    manifest = {"model_id": model_id, "version": version, "crop": e["crop"], "deploys_anything": False, "files": parts,
                "approved_by": decision["by"], "approved_at": decision["time"], "prepared_by": person["id"],
                "class_mapping": e["class_mapping"], "preprocessing": e["preprocessing"], "dataset": e["dataset"], "run_id": e["run_id"],
                "commercial_use": e["commercial_use"], "licence_status": e["licence_status"], "service_registry_sha256_at_handoff": sha256_file(SERVICE_REGISTRY),
                "steps_for_people": ["Check every checksum in 'files'.", "Test the package in staging.",
                                     "Change ai-service/model_registry.json in a reviewed commit, using proposed_registry_entry.json.",
                                     "To go back, restore rollback_registry_entry.json and restart the service.",
                                     "Record the deployment in the pipeline registry."]}
    storage.put_json(f"{folder}/manifest.json", manifest)
    registry.mark_eligible(storage, model_id, version, by=person["id"], handoff=folder)
    return manifest


def verify(folder) -> list:
    """Names of files in a package that are missing or changed. Member 2 can run this after copying."""
    with open(folder / "manifest.json", encoding="utf-8") as f:
        files = json.load(f)["files"]
    return [n for n, digest in files.items() if not (folder / n).is_file() or sha256_file(folder / n) != digest]
