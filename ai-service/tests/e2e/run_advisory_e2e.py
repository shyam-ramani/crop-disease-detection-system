"""The advisory in one real run: backend with the proposed patches -> PostgreSQL -> AI service with V1 and the advisory switched on.

    .\\venv\\Scripts\\python.exe tests\\e2e\\run_advisory_e2e.py --backend <changed copy> --frontend <changed copy>

It needs what run_e2e.py needs, and changes as little: own temporary database, made-up users and farms, no .env file.
It needs a copy of the backend with member2-prediction-safety-rev3.patch, member2-crop-choice-check.patch and member2-advisory-connection.patch.
The advisory is on only inside this run, with a key that exists only for this run. No outside service is called.
"""

import argparse
import hashlib
import hmac
import io
import json
import os
import secrets
import shutil
import sys
import tempfile
import time

import httpx
import run_e2e as e2e
from PIL import Image, ImageFilter

KEY = f"SYNTHETIC-{secrets.token_hex(24)}"
PATH = "/v1/agricultural-advisories"
SOIL_TYPE = "Synthetic black soil"
calls = []  # every advisory request that reached the AI service: headers, body, status, answer
check, BOTH, M1, M2, User = e2e.check, e2e.BOTH, e2e.M1, e2e.M2, e2e.User


class Middle(e2e.Middle):
    def _ai(self, method, path, headers, body):
        out = super()._ai(method, path, headers, body)
        if path == PATH:
            calls.append({"headers": {k.lower(): v for k, v in headers.items()}, "body": body, "status": out[0], "answer": out[2]})
        return out


class Stack(e2e.Stack):
    advisory = {"AGENTIC_ADVISORY_ENABLED": "true", "AGENTIC_ADVISORY_SHARED_KEY": KEY}

    def __init__(self, *args):
        self.db = None
        try:
            super().__init__(*args)
        except BaseException:
            for process in self.processes:  # a failed start must not leave a program running
                self.end(process)
            if self.db:
                self.db.stop()
            raise

    def _start(self, name, command, env, cwd, own_pid=False):
        self.command = command
        return super()._start(name, command, {**env, **(self.advisory if name == "ai" else {})}, cwd, own_pid)

    def switch_on(self):
        self.end(self.processes[-1])
        self._start("backend", self.command, {**self.env, **self.advisory}, self.empty)
        self._until(f"{self.url}/api/v1/health/ready")


def signed(body, key=KEY, age=0):
    stamp, nonce = str(int(time.time()) - age), secrets.token_urlsafe(24)
    signature = hmac.new(key.encode(), f"{stamp}.{nonce}.".encode() + body, hashlib.sha256).hexdigest()
    return {"Content-Type": "application/json", "X-Advisory-Timestamp": stamp, "X-Advisory-Nonce": nonce, "X-Advisory-Signature": signature}


def ask(user, prediction, /, **body):
    """Status, advisory, and how many requests reached the AI service."""
    before = len(calls)
    r = user.http.post(f"/predictions/{prediction}/advisory", json=body)
    return r.status_code, (r.json().get("data") or {}).get("advisory") or {}, len(calls) - before, r.text


def farmer_with_farm(s, name, crop="Cotton"):
    user = User(s, name)
    farm = User.data(user.http.post("/farms", json={"name": "Synthetic farm", "locationName": "Synthetic village", "soilType": SOIL_TYPE,
                                                    "latitude": 21.1234, "longitude": 70.1234}))["farm"]["id"]
    field = User.data(user.http.post("/crops", json={"farmId": farm, "cropName": crop}))["crop"]["id"]
    return user, farm, field


def accepted(s, leaf):
    farmer, farm, field = farmer_with_farm(s, "farmer")
    p = User.data(farmer.predict(leaf, farmId=farm, cropId=field))["prediction"]
    status, _, sent, _ = ask(farmer, p["id"])
    check("switch", M2, "Without a setting the advisory is off: 404, nothing sent. The prediction works", (status, sent) == (404, 0), f"{status}, {sent} sent")
    s.switch_on()
    raw = p["rawResponse"]
    check("accepted", BOTH, "V1 gives an accepted result with a name", raw["prediction_status"] == "ACCEPTED" and p["predictedDisease"], raw["prediction_status"])
    rows = "SELECT md5(string_agg(p::text, '|' ORDER BY id)) FROM predictions p"
    before = s.db.sql(rows)
    status, a, sent, text = ask(farmer, p["id"], disease="rust", prediction={"disease": "rust", "status": "ACCEPTED"}, farmer_id="other")
    call = calls[-1]
    body, answer = json.loads(call["body"]), json.loads(call["answer"])
    check("accepted", BOTH, "The signed request is accepted by the real advisory", (status, sent, call["status"]) == (200, 1, 200), f"{status}, {call['status']}")
    check("contract", M2, "Class, version and owner come from the database, not from the browser",
          body["prediction"]["disease"] == raw["predicted_class"] and body["prediction"]["model_version"] == raw["model_version"]
          and body["requester"]["farmer_id"] == body["prediction"]["farmer_id"] == body["farm_context"]["farmer_id"] == farmer.id, "stored values sent")
    check("contract", M2, "No village, coordinate, email or name leaves the backend",
          not any(x in call["body"].decode() for x in ("village", "21.12", "70.12", "example.invalid", "Synthetic farm")), "none of them")
    drafts = sum(len(answer[k]) for k in ("immediate_actions", "prevention_steps", "soil_management"))
    check("approval", BOTH, "The advisory gives drafts, and the backend passes none of them on",
          answer["status"] == "DRAFT_FOR_EXPERT_REVIEW" and drafts > 0 and set(a) == {"status", "message", "farmerReleaseApproved"}
          and a["farmerReleaseApproved"] is False and "claim_id" not in text and raw["predicted_class"].replace("_", " ") not in text.lower(),
          f"{drafts} drafts, 0 passed on")
    missing = answer["context_quality"]["missing"]
    check("farm data", M1, "Missing soil values stay missing: no number, no soil step",
          not any(v["value"] is not None or v["usable"] for v in answer["soil"]["values"]) and not answer["soil_management"], f"missing: {', '.join(missing)}")
    check("farm data", M1, "Missing state, district and crop stage are named, not guessed",
          answer["regional_context"]["state"] is None and answer["regional_context"]["district"] is None and {"state", "district", "crop_stage"} <= set(missing), "named")
    check("accepted", BOTH, "The stored prediction did not change", s.db.sql(rows) == before, "same rows")
    return farmer, farm, p["id"], call


def signature(s, call):
    body, headers = call["body"], {k: v for k, v in call["headers"].items() if k.startswith("x-advisory") or k == "content-type"}
    changed = body.replace(b'"cotton"', b'"groundnut"')
    foreign = json.loads(body)
    foreign["requester"]["farmer_id"] = "another-farmer"
    foreign = json.dumps(foreign).encode()
    with httpx.Client(base_url=s.middle.target, timeout=30) as ai:
        for must, content, head, want in (
                ("The same signed request a second time is refused", body, headers, 409),
                ("A changed body is refused", changed, {**signed(body)}, 401),
                ("A wrong key is refused", body, signed(body, "x" * 40), 401),
                ("A signature older than 5 minutes is refused", body, signed(body, age=400), 401),
                ("A request without a signature is refused", body, {"Content-Type": "application/json"}, 401),
                ("A signed request for somebody else's prediction is refused", foreign, signed(foreign), 403)):
            r = ai.post(PATH, content=content, headers=head)
            check("signature", M1, must, r.status_code == want, f"{r.status_code} {r.json().get('error_code')}")


def ownership(s, prediction):
    for name, role in (("other", None), ("agronomist", "AGRONOMIST"), ("admin", "ADMIN")):
        status, _, sent, _ = ask(User(s, name, role), prediction)
        check("owner", M2, f"{name}: the prediction of somebody else gives no advisory", (status, sent) == (403, 0), f"{status}, {sent} sent")
    user, _, _ = farmer_with_farm(s, "second")
    status, _, sent, _ = ask(user, "aa0e8400-e29b-41d4-a716-446655440005")
    check("owner", M2, "An unknown prediction gives 404", (status, sent) == (404, 0), f"{status}, {sent} sent")
    status, _, sent, _ = ask(user, "not-an-id")
    check("owner", M2, "An invalid prediction ID gives 400", (status, sent) == (400, 0), f"{status}, {sent} sent")
    # The farm changed its owner after the photo.
    s.db.sql(f"UPDATE farms SET owner_id = '{user.id}' WHERE id = (SELECT farm_id FROM predictions WHERE id = '{prediction}')")
    return user


def held_back(s, leaf):
    farmer, farm, field = farmer_with_farm(s, "blurred")
    with Image.open(io.BytesIO(leaf)) as im:
        out = io.BytesIO()
        im.filter(ImageFilter.GaussianBlur(12)).save(out, "JPEG")
    p = User.data(farmer.predict(out.getvalue(), farmId=farm, cropId=field))["prediction"]
    label = s.db.sql(f"SELECT raw_response->>'predicted_class' FROM predictions WHERE id = '{p['id']}'")
    status, a, sent, text = ask(farmer, p["id"])
    check("held back", M2, "A really blurred photo: no name, no verdict, no confidence", not e2e.shown(p, label) and p["confidence"] is None, p["rawResponse"]["prediction_status"])
    check("held back", M2, "The complete AI answer stays in the database", bool(label), "class still stored for checks")
    check("held back", M2, "Nobody is asked for advice, and the message names a new photo or an expert",
          (status, sent, a.get("status")) == (200, 0, "EXPERT_REVIEW_REQUIRED") and "expert" in a["message"], a.get("status"))
    p = User.data(farmer.predict(leaf))["prediction"]
    status, a, sent, _ = ask(farmer, p["id"])
    check("farm data", M2, "A prediction without a farm gives no advice", (status, sent, a.get("status")) == (200, 0, "NOT_ELIGIBLE"), a.get("message"))


def wrong_crop(s, leaf):
    farmer, farm, field = farmer_with_farm(s, "groundnut", "Groundnut")
    r = farmer.predict(leaf, crop="cotton", farmId=farm, cropId=field)
    check("wrong crop", M2, "A crop that contradicts the field is refused before the model runs", r.status_code == 400, r.status_code)
    r = farmer.predict(leaf, crop="groundnut", farmId=farm, cropId=field)
    raw = r.json()["data"]["prediction"]["rawResponse"]
    # Only seen, not judged: a cotton leaf in a field that is recorded as groundnut. V1 cannot notice it.
    check("wrong crop", BOTH, "The answer says that the crop was not checked", raw.get("crop_identity_checked") is False, f"a cotton leaf sent as groundnut: {raw['prediction_status']}")


def failures(s, leaf):
    farmer, farm, field = farmer_with_farm(s, "failure")
    p = User.data(farmer.predict(leaf, farmId=farm, cropId=field))["prediction"]["id"]
    first = []

    def busy_once():
        s.middle.answer = None
        first.append(1)
        return 409, [("Content-Type", "application/json")], b"{}"

    s.middle.answer = busy_once
    status, _, sent, _ = ask(farmer, p)
    nonces = {c["headers"]["x-advisory-nonce"] for c in calls[-2:]}
    check("failure", BOTH, "After 409 the backend asks once more with a new one-time value", (status, sent, len(nonces)) == (200, 2, 2), f"{status} after {sent} calls")
    s.middle.answer = lambda: time.sleep(13) or (200, [], b"{}")
    start = time.perf_counter()
    status, a, _, _ = ask(farmer, p)
    check("failure", M2, "The advisory does not answer: error after 12 s, no advice", (status, a) == (504, {}), f"{status} after {time.perf_counter() - start:.0f} s")
    s.middle.answer = lambda: (_ for _ in ()).throw(OSError())
    status, a, _, _ = ask(farmer, p)
    check("failure", M2, "The advisory is not there: error, no advice", (status, a) == (503, {}), status)
    s.middle.answer = lambda: (200, [("Content-Type", "application/json")], json.dumps({"steps": ["Spray today"]}).encode())
    status, a, _, text = ask(farmer, p)
    check("failure", M2, "A made-up answer is refused", (status, a) == (502, {}) and "Spray" not in text, status)
    s.middle.answer = None
    status = farmer.http.get(f"/predictions/{p}").status_code
    check("failure", M2, "The page of the prediction works without the advisory", status == 200, status)
    codes = [ask(farmer, p)[0] for _ in range(4)]
    check("failure", M2, "A farmer can ask 6 times in a minute", codes == [200, 200, 429, 429], codes)


def secrets_stay(s):
    found = [n for n in ("backend", "ai") if any(x in open(s.logs[n], encoding="utf-8", errors="replace").read() for x in (KEY, SOIL_TYPE, "x-advisory-signature"))]
    check("secrets", BOTH, "Neither log holds the key, a signature or farm data", not found, ", ".join(found) or "not found")
    built = "".join(open(os.path.join(d, f), encoding="utf-8", errors="replace").read() for d, _, n in os.walk(s.middle.app) for f in n)
    check("secrets", M2, "The built app holds no key and no word of the advisory address", s.built and not any(x in built for x in (KEY, "SHARED_KEY", "agricultural-advisories")), "not found")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--backend", required=True)
    parser.add_argument("--frontend", required=True)
    parser.add_argument("--out", help="file for the results")
    args = parser.parse_args()
    start, folder, stack = time.perf_counter(), tempfile.mkdtemp(prefix="sch-adv-"), None
    for name in ("AGENTIC_ADVISORY_ENABLED", "AGENTIC_ADVISORY_SHARED_KEY", "WEATHER_PROVIDER", "SEARCH_PROVIDER", "LLM_PROVIDER", "AGENTIC_ADVISORY_CHECK_SOURCES", "LLM_API_KEY"):
        os.environ.pop(name, None)  # nothing outside this computer
    e2e.Middle = Middle
    try:
        stack = Stack(folder, os.path.abspath(args.backend), os.path.abspath(args.frontend))
        leaf = e2e.photos.small_photo("cotton")
        farmer, _, prediction, call = accepted(stack, leaf)
        signature(stack, call)
        ownership(stack, prediction)
        status, _, sent, _ = ask(farmer, prediction)
        check("owner", M2, "The farm of somebody else gives no advisory", (status, sent) == (403, 0), f"{status}, {sent} sent")
        held_back(stack, leaf)
        wrong_crop(stack, leaf)
        failures(stack, leaf)
        secrets_stay(stack)
    finally:
        if stack:
            stack.close()
        for _ in range(20):
            shutil.rmtree(folder, ignore_errors=True)
            if not os.path.exists(folder):
                break
            time.sleep(0.25)
    count = {r: sum(c["result"] == r for c in e2e.checks) for r in ("OK", "GAP", "NOT_RUN")}
    for c in e2e.checks:
        print(f"{c['result']:7} {c['topic']:11} {c['must']}  [{c['seen']}]")
    print(count, f"{time.perf_counter() - start:.0f} seconds")
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"note": "Made-up users, farms and coordinates. Says nothing about crops, farmers or Gujarat.", "count": count, "checks": e2e.checks},
                      f, indent=2, ensure_ascii=False)
            f.write("\n")
    return 1 if count["GAP"] or count["NOT_RUN"] else 0


if __name__ == "__main__":
    sys.exit(main())
