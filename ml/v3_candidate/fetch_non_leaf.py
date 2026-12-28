"""Fetch the listed Wikimedia Commons photos (no plants) again and check them against the project's own checksums.

    ml/.venv/Scripts/python.exe -m ml.v3_candidate.fetch_non_leaf

One request at a time, with a pause, as Wikimedia asks. A file that differs from the list is kept, but marked.
"""

import csv
import hashlib
import os
import time
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LIST = os.path.join(ROOT, "ml", "experiments", "e5b2", "data", "non_plant_manifest.csv")
OUT = os.path.join(ROOT, "ml", "datasets", "raw", "non_leaf", "wikimedia_commons")


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(LIST, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["source_name"] == "wikimedia_commons"]
    log = []
    for r in rows:
        path = os.path.join(OUT, f"{r['image_id']}.jpg")
        status = "ok"
        if not os.path.exists(path):
            for attempt in range(4):
                try:
                    request = urllib.request.Request(r["download_url"], headers={"User-Agent": "dataset-research-script/1.0"})
                    with urllib.request.urlopen(request, timeout=60) as response, open(path + ".part", "wb") as f:
                        f.write(response.read(20 << 20))
                    os.replace(path + ".part", path)
                    break
                except urllib.error.HTTPError as exc:
                    status = f"http_{exc.code}"
                    if exc.code != 429:
                        break
                    time.sleep(20 * (attempt + 1))
                except OSError:
                    status = "network_error"
                    time.sleep(5)
            time.sleep(0.2)
        digest = ""
        if os.path.exists(path):
            with open(path, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            status = "same_as_before" if digest == r["sha256"] else "file_differs_from_list"
        log.append({"image_id": r["image_id"], "status": status, "sha256": digest})
    with open(os.path.join(OUT, "fetch_log.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["image_id", "status", "sha256"])
        w.writeheader()
        w.writerows(log)
    print({s: sum(x["status"] == s for x in log) for s in {x["status"] for x in log}})


if __name__ == "__main__":
    main()
