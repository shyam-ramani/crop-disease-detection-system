import io, json, os, urllib.request, urllib.error, mimetypes, uuid
from pathlib import Path

BASE = "http://127.0.0.1:8001"
REPO = Path(r"C:\Users\Lenovo\smart-crop-health")

def get_json(url):
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="ignore")

def post_file(url, path_or_bytes, filename="leaf.jpg", content_type="image/jpeg"):
    boundary = uuid.uuid4().hex
    if isinstance(path_or_bytes, Path):
        data = path_or_bytes.read_bytes()
        filename = path_or_bytes.name
        content_type = mimetypes.guess_type(str(path_or_bytes))[0] or "image/jpeg"
    else:
        data = path_or_bytes
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode("utf-8") + data + f"\r\n--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="ignore")

print("1. Existing port 8000 /experimental/models/tomato:", get_json("http://127.0.0.1:8000/experimental/models/tomato")[0])
print("2. Port 8001 /health:", get_json(f"{BASE}/health"))
print("3. Port 8001 /experimental/models/tomato:", json.dumps(get_json(f"{BASE}/experimental/models/tomato")[1], indent=2))

# Find real Tomato val images (NOT locked test!) from split_manifest.csv
import csv
rows = list(csv.DictReader((REPO / "ml/experiments/tomato/split_manifest.csv").open(encoding="utf-8")))
val_samples = {}
for r in rows:
    if r["split"] == "val" and r["canonical_class"] not in val_samples:
        val_samples[r["canonical_class"]] = REPO / r["rel_path"]

print("\n4. REAL TOMATO VALIDATION IMAGES -> POST /experimental/predict/tomato")
for cls, p in sorted(val_samples.items()):
    code, res = post_file(f"{BASE}/experimental/predict/tomato", p)
    if code == 200:
        print(f"  TRUE={cls:24s} -> HTTP {code} | status={res['prediction_status']:22s} | tier={res['class_tier']:18s} | pred={res['predicted_class']:24s} | disp={str(res['displayable_class']):24s} | conf={res['confidence']:.4f} | treat={res['treatment_recommendation_allowed']} | exp={res['experimental']} | ood_val={res['ood_detection_validated']}")
    else:
        print(f"  TRUE={cls:24s} -> HTTP {code} | {res}")

# Negative tests
print("\n5. NEGATIVE TESTS")
# Invalid bytes
code, res = post_file(f"{BASE}/experimental/predict/tomato", b"not-a-valid-image", "bad.jpg", "image/jpeg")
print(f"  corrupt_bytes        -> HTTP {code} | {res[:160]}")
# Wrong MIME
code, res = post_file(f"{BASE}/experimental/predict/tomato", b"hello world", "note.txt", "text/plain")
print(f"  wrong_mime_txt       -> HTTP {code} | {res[:160]}")
# V1 /predict/tomato must stay 404
code, res = post_file(f"{BASE}/predict/tomato", next(iter(val_samples.values())))
print(f"  v1_predict_tomato    -> HTTP {code} | {res[:160]}")

# Non-tomato (Cotton) image sent to Tomato experimental endpoint
cotton_sample = next((REPO / "ml/datasets/raw/cotton/mendeley_sar_cld_2024").rglob("*.jpg"), None)
if cotton_sample:
    code, res = post_file(f"{BASE}/experimental/predict/tomato", cotton_sample)
    if code == 200:
        print(f"  non_tomato_cotton    -> HTTP {code} | status={res['prediction_status']} | pred={res['predicted_class']} | conf={res['confidence']:.4f} | disp={res['displayable_class']} | ood_val={res['ood_detection_validated']} | treat={res['treatment_recommendation_allowed']}")

# Regression: Cotton & Groundnut V1 on port 8001
print("\n6. COTTON & GROUNDNUT V1 REGRESSION (PORT 8001)")
if cotton_sample:
    code, res = post_file(f"{BASE}/predict/cotton", cotton_sample)
    print(f"  /predict/cotton      -> HTTP {code} | status={res.get('prediction_status')} | pred={res.get('predicted_class')} | conf={res.get('confidence')} | version={res.get('model_version')}")
gn_sample = next((REPO / "ml/datasets/raw/groundnut/mendeley_10361").rglob("*.jpg"), None)
if gn_sample:
    code, res = post_file(f"{BASE}/predict/groundnut", gn_sample)
    print(f"  /predict/groundnut   -> HTTP {code} | status={res.get('prediction_status')} | pred={res.get('predicted_class')} | conf={res.get('confidence')} | version={res.get('model_version')}")
