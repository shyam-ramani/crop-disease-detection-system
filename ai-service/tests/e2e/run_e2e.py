"""The whole way in one run: app -> backend -> PostgreSQL -> AI service, with the real programs.

    .\\venv\\Scripts\\python.exe tests\\e2e\\run_e2e.py

Needs Node.js and PostgreSQL programs on PATH, node_modules in backend/ and frontend/, and the trained V1 weights. Takes about a minute.
- It creates its OWN database, upload folder and settings in a temporary folder and deletes them at the end. It never reads a .env file
  and never connects to an existing database.
- It changes nothing in backend/ or frontend/. With --backend and --frontend it tests a changed copy instead.
- Users, farms, coordinates, scores and sensor values are MADE UP. The result says nothing about crops, farmers or Gujarat.
Every check states what must be true. "GAP" means that it is not true today. The exit code is 0 only without a gap.
"""

import argparse
import hashlib
import io
import json
import logging
import os
import queue
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_HERE = os.path.dirname(os.path.abspath(__file__))
_SERVICE = os.path.dirname(os.path.dirname(_HERE))
_ROOT = os.path.dirname(_SERVICE)
sys.path[:0] = [_SERVICE, os.path.join(_SERVICE, "tests"), os.path.join(_SERVICE, "benchmarks")]

import benchmark_inference as photos
import httpx
import synthetic_telemetry
from contract import display_cases
from contract.export_contract import recommendation_request
from PIL import Image, ImageFilter

RESULTS = os.path.join(_ROOT, "docs", "integration-resolution", "e2e")
SQL = os.path.join(_ROOT, "docs", "integration-resolution", "proposals")
EDGE = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
M1, M2, BOTH = "Member 1", "Member 2", "Both"
SERVICE_KEY, PASSWORD, PHONE = f"SYNTHETIC-{secrets.token_hex(12)}", f"Synth3tic!{secrets.token_hex(4)}", "+910000000000"

checks = []
logging.getLogger("httpx").setLevel(logging.WARNING)


def check(topic, owner, must, ok, seen):
    checks.append({"topic": topic, "owner": owner, "must": must, "result": "NOT_RUN" if ok is None else "OK" if ok else "GAP", "seen": str(seen)})


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def program(name):
    return shutil.which(name) or sys.exit(f"BLOCKED: {name} is not on PATH")


# --- the programs -----------------------------------------------------------------------------------------------------------------

class Database:
    def __init__(self, folder):
        self.data, self.log, self.port = os.path.join(folder, "pg"), os.path.join(folder, "pg.log"), free_port()
        self.url = f"postgresql://e2e@127.0.0.1:{self.port}/e2e"
        quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "check": True}
        subprocess.run([program("initdb"), "-D", self.data, "-U", "e2e", "-A", "trust", "-E", "UTF8", "--no-locale", "-N"], **quiet)
        options = f"-p {self.port} -c listen_addresses=127.0.0.1 -c shared_buffers=16MB -c max_connections=20 -c fsync=off"
        subprocess.run([program("pg_ctl"), "-D", self.data, "-l", self.log, "-w", "-o", options, "start"], **quiet)
        self.running = True
        self.sql("CREATE DATABASE e2e", "postgres")

    def sql(self, text, name="e2e", file=None):
        done = subprocess.run([program("psql"), "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1", "-p", str(self.port), "-U", "e2e", "-d", name,
                               *(["-f", file] if file else ["-c", text])], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
        if done.returncode:
            raise RuntimeError(done.stderr[-500:])
        return done.stdout.strip()

    def stop(self):
        if self.running:
            self.running = False
            subprocess.run([program("pg_ctl"), "-D", self.data, "-m", "immediate", "-w", "stop"], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Middle:
    """Stands between backend and AI service: passes calls on, or answers like a broken service. Also serves the built app."""

    def __init__(self, folder):
        self.answer, self.target, self.seen, self.backend, self.app = None, None, {}, None, os.path.join(folder, "app")
        self.http = httpx.Client(timeout=30)
        self.ai, self.web = (self._serve(h) for h in (self._ai, self._web))

    def _serve(self, handle):
        class Handler(BaseHTTPRequestHandler):
            def _any(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                try:
                    status, headers, content = handle(self.command, self.path, self.headers, body)
                    self.send_response(status)
                    for k, v in headers:
                        self.send_header(k, v)
                    self.send_header("Content-Length", str(len(content)))
                    self.end_headers()
                    self.wfile.write(content)
                except OSError:
                    pass  # the caller gave up first

            do_GET = do_POST = do_PATCH = do_DELETE = _any

            def log_message(self, *_):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{server.server_address[1]}"

    def _forward(self, base, method, path, headers, body):
        keep = {k: v for k, v in headers.items() if k.lower() not in ("host", "content-length", "connection", "accept-encoding")}
        r = self.http.request(method, base + path, headers=keep, content=body)
        return r.status_code, [(k, v) for k, v in r.headers.multi_items() if k in ("content-type", "set-cookie", "x-request-id")], r.content

    def _ai(self, method, path, headers, body):
        if method == "POST":
            self.seen = {k.lower(): v for k, v in headers.items()}
        if self.answer is None:
            return self._forward(self.target, method, path, headers, body)
        return self.answer()

    def _web(self, method, path, headers, body):
        if path.startswith("/api/"):
            return self._forward(self.backend, method, path, headers, body)
        file = os.path.normpath(os.path.join(self.app, path.split("?")[0].lstrip("/")))
        if not (file.startswith(self.app) and os.path.isfile(file)):
            file = os.path.join(self.app, "index.html")
        kind = {".js": "text/javascript", ".css": "text/css", ".html": "text/html", ".svg": "image/svg+xml"}.get(os.path.splitext(file)[1], "application/octet-stream")
        with open(file, "rb") as f:
            return 200, [("Content-Type", kind)], f.read()

    def say(self, case):
        content = case["text"].encode() if "text" in case else json.dumps(case["body"]).encode()
        self.answer = lambda: (case["status"], [("Content-Type", "application/json")], content)


class Browser:
    def __init__(self, folder):
        path = next((p for p in EDGE if os.path.isfile(p)), None)
        if not path:
            raise FileNotFoundError("no Microsoft Edge")
        self.process = subprocess.Popen([program("node"), os.path.join(_HERE, "browser.mjs"), path, os.path.join(folder, "edge")],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self.lines = queue.Queue()
        threading.Thread(target=lambda: [self.lines.put(line) for line in self.process.stdout], daemon=True).start()
        self.lines.get(timeout=30)

    def __call__(self, do, **values):
        self.process.stdin.write(json.dumps({"do": do, **values}) + "\n")
        self.process.stdin.flush()
        answer = json.loads(self.lines.get(timeout=40))
        if "error" in answer:
            raise RuntimeError(f"{do}: {answer['error']}")
        return answer["value"]

    def close(self):
        try:
            self.process.stdin.write('{"do": "quit"}\n')
            self.process.stdin.close()
            self.process.wait(10)
        except (OSError, subprocess.TimeoutExpired):
            self.process.kill()


class Stack:
    def __init__(self, folder, backend, frontend):
        self.folder, self.code, self.processes = folder, backend, []
        self.empty = os.path.join(folder, "work")  # working folder of the programs, so that no .env file is found
        os.makedirs(self.empty)
        self.logs = {n: os.path.join(folder, f"{n}.log") for n in ("backend", "ai")}
        self.middle = Middle(folder)
        clean = {k: v for k, v in os.environ.items() if not re.match(r"(?i)(AI_|JWT_|DATABASE|POSTGRES|PG|ENABLE_|SEED|UPLOAD|STORAGE|NODE_ENV|CLIENT_URL|API_|SENSOR_)", k)}
        node, port = program("node"), free_port()
        ai_port = free_port()
        self.middle.target = f"http://127.0.0.1:{ai_port}"
        self.ai = self._start("ai", [sys.executable, "-c", "import os,sys,uvicorn;print(os.getpid(),flush=True);uvicorn.run('app.main:app',host='127.0.0.1',port=int(sys.argv[1]))", str(ai_port)],
                              {**clean, "AI_DEVICE": "cpu", "AI_SERVICE_API_KEYS": SERVICE_KEY, "AI_REQUIRE_API_KEY": "true"}, _SERVICE, own_pid=True)
        build = subprocess.Popen([node, os.path.join(frontend, "node_modules", "vite", "bin", "vite.js"), "build", "--outDir", self.middle.app, "--logLevel", "error"],
                                 cwd=frontend, env=clean, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.db = Database(folder)
        self.env = {**clean, "DATABASE_URL": self.db.url, "NODE_ENV": "development", "LOG_LEVEL": "silent", "CHECKPOINT_DISABLE": "1"}
        tsx = "file:///" + os.path.join(backend, "node_modules", "tsx", "dist", "loader.mjs").replace("\\", "/")
        for step in ([os.path.join(backend, "node_modules", "prisma", "build", "index.js"), "migrate", "deploy", "--config", os.path.join(backend, "prisma.config.ts")],
                     ["--import", tsx, os.path.join(backend, "prisma", "seed.ts")]):
            done = subprocess.run([node, *step], env=self.env, cwd=self.empty, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
            if done.returncode:
                raise RuntimeError((done.stdout + done.stderr)[-1500:])
        self.env.update({
            "NODE_ENV": "production", "LOG_LEVEL": "info", "PORT": str(port), "CLIENT_URL": self.middle.web, "UPLOAD_DIR": os.path.join(folder, "uploads"),
            "JWT_ACCESS_SECRET": secrets.token_hex(32), "JWT_REFRESH_SECRET": secrets.token_hex(32), "AUTH_COOKIE_SECURE": "false", "BCRYPT_ROUNDS": "4",
            "RATE_LIMIT_MAX": "100000", "AUTH_RATE_LIMIT_MAX": "1000", "AI_PROVIDER": "fastapi", "AI_SERVICE_URL": self.middle.ai,
            "AI_SERVICE_API_KEY": SERVICE_KEY, "AI_SERVICE_TIMEOUT_MS": "3000"})
        self._start("backend", [node, "--import", tsx, os.path.join(backend, "src", "server.ts")], self.env, self.empty)
        self.url = self.middle.backend = f"http://127.0.0.1:{port}"
        self._until(f"{self.url}/api/v1/health/ready")
        self._until(f"{self.middle.target}/ready")
        self.built = build.wait(60) == 0

    def _start(self, name, command, env, cwd, own_pid=False):
        with open(self.logs[name], "ab") as log:
            p = subprocess.Popen(command, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE if own_pid else log, stderr=log)
        # The Python program of a virtual environment on Windows is only a launcher, so the real process gives its own number.
        pid = int(p.stdout.readline()) if own_pid else p.pid
        self.processes.append((p, pid))
        return p, pid

    @staticmethod
    def _until(url):
        for _ in range(300):
            try:
                if httpx.get(url, timeout=3).status_code == 200:
                    return
            except httpx.TransportError:
                pass
            time.sleep(0.1)
        raise RuntimeError(f"not ready: {url}")

    @staticmethod
    def end(process):
        p, pid = process
        if p.poll() is None:
            os.kill(pid, signal.SIGTERM)  # only programs that this script started
            p.wait(15)

    def close(self):
        for process in self.processes:
            self.end(process)
        self.db.stop()


class User:
    def __init__(self, stack, name, role=None):
        self.stack, self.email = stack, f"{name}@example.invalid"
        self.http = httpx.Client(base_url=f"{stack.url}/api/v1", timeout=30)
        self.id = self.data(self.http.post("/auth/register", json={"email": self.email, "password": PASSWORD, "fullName": f"Synthetic {name}"}))["user"]["id"]
        if role:
            stack.db.sql(f"UPDATE users SET role = '{role}' WHERE id = '{self.id}'")
        token = self.data(self.http.post("/auth/login", json={"email": self.email, "password": PASSWORD}))["accessToken"]
        self.token, self.http.headers["Authorization"] = token, f"Bearer {token}"

    @staticmethod
    def data(response):
        if response.status_code >= 400:
            raise RuntimeError(f"{response.request.url.path} answered {response.status_code}: {response.text[:300]}")
        return response.json()["data"]

    def upload(self, content, **links):
        out = self.data(self.http.post("/uploads", files={"image": ("leaf.jpg", content, "image/jpeg")}, data=links))
        return out.get("image", out)

    def predict(self, content, crop="cotton", **links):
        return self.http.post("/predictions", json={"imageId": self.upload(content)["id"], "cropName": crop, **links})


# --- what counts as a leak --------------------------------------------------------------------------------------------------------

def words(label):
    return label.replace("_", " ").lower()


def shown(prediction, label):
    """What a held-back result still tells the app, whatever the fields are called."""
    text = json.dumps({k: v for k, v in prediction.items() if k != "rawResponse"}, ensure_ascii=False).lower()
    found = []
    if prediction.get("predictedDisease") or (label != "healthy" and words(label) in text):
        found.append("name")
    if prediction.get("isHealthy") is not None:
        found.append("'healthy'" if prediction["isHealthy"] else "'diseased'")
    if disease_advice(prediction):
        found.append("steps for the disease")
    return found


def disease_advice(prediction):
    """Texts from the disease table carry a source or "verified". The general "ask an expert" text has neither."""
    explanation = prediction.get("farmerExplanation") or {}
    return any(r.get("source") or r.get("isVerified") for r in prediction.get("recommendations") or []) or explanation.get("verificationStatus") == "VERIFIED"


# --- the checks -------------------------------------------------------------------------------------------------------------------

def real_service(s, farmer, farm, crop, leaf):
    """Steps 1 to 17 of the task with the real V1 model."""
    r = farmer.predict(leaf, farmId=farm, cropId=crop)
    p = r.json()["data"]["prediction"] if r.status_code == 201 else {}
    raw = p.get("rawResponse") or {}
    check("chain", BOTH, "Login, farm, crop, upload, prediction and storage work with the real V1 model", r.status_code == 201 and raw.get("prediction_status") == "ACCEPTED",
          f"{r.status_code}, {raw.get('prediction_status')}")
    stored = farmer.http.get(f"/predictions/{p.get('id')}").json()["data"]["prediction"]
    check("chain", M2, "The stored prediction equals the answer, with the complete AI answer", stored["rawResponse"] == raw, f"{len(raw)} fields of the AI answer stored")
    check("chain", M2, "Farm and crop belong to the stored prediction", (stored["farmId"], stored["cropId"]) == (farm, crop), "stored")
    check("trace", M2, "The request ID of the backend reaches the AI service", s.middle.seen.get("x-request-id") == r.headers.get("x-request-id") is not None,
          s.middle.seen.get("x-request-id") and "sent" or "not sent")
    with open(s.logs["ai"], encoding="utf-8", errors="replace") as a, open(s.logs["backend"], encoding="utf-8", errors="replace") as b:
        trace = r.headers.get("x-request-id") or "none"
        check("trace", BOTH, "One request can be found in the logs of both services", trace in b.read() and trace in a.read(), "looked for the same ID in both logs")
    check("caller", M2, "The backend sends its key to the AI service", s.middle.seen.get("x-api-key") == SERVICE_KEY, "sent" if "x-api-key" in s.middle.seen else "not sent")
    with httpx.Client(base_url=s.middle.target, timeout=30) as ai:
        for name, headers in (("no", {}), ("a wrong", {"X-API-Key": "wrong"}), ("an empty", {"X-API-Key": ""})):
            status = ai.post("/predict/cotton", files={"file": ("l.jpg", leaf, "image/jpeg")}, headers=headers).status_code
            check("caller", BOTH, f"A call with {name} key is refused by the AI service", status == 401, status)
        check("caller", M1, "/health answers without a key", ai.get("/health").status_code == 200, "200")
        ai.headers["X-API-Key"] = SERVICE_KEY

        # The calls that the backend does not make yet, with the values it has stored.
        a = ai.post("/v1/recommendations", json=recommendation_request(raw)).json()
        check("advice", M1, "The stored prediction is enough to ask for advice. Without an approval no step comes back",
              a["recommendation_status"] == "NO_APPROVED_GUIDANCE" and not a["recommendations"], a["recommendation_status"])
        now = datetime.now(timezone.utc)
        for name in ("valid", "stale", "missing", "invalid"):
            message = synthetic_telemetry.message(name, now, location={"state": "Gujarat"})
            e = ai.post("/v1/environmental-assessments", json=message)
            k = ai.post("/v1/disease-risk-assessments", json={"schema_version": "1.0", "environmental_message": message}).json()
            check("readings", M1, f"Simulated message '{name}': checked, never a risk level or a diagnosis",
                  e.status_code == 200 and k["risk_category"] == "NOT_AVAILABLE" and k["diagnosis_confirmed"] is False, k["risk_category"])
    with Image.open(io.BytesIO(leaf)) as im:
        blurred = io.BytesIO()
        im.filter(ImageFilter.GaussianBlur(12)).save(blurred, "JPEG")
    p = User.data(farmer.predict(blurred.getvalue()))["prediction"]
    status, label = s.db.sql(f"SELECT raw_response->>'prediction_status', raw_response->>'predicted_class' FROM predictions WHERE id = '{p['id']}'").split("|")
    found = shown(p, label)
    check("held back", M2, "A really blurred photo gives no name, no verdict and no steps", status != "ACCEPTED" and not found, f"{status}: {', '.join(found) or 'nothing'}")
    status = farmer.predict(leaf, crop="tomato").status_code
    check("chain", M2, "An unsupported crop is refused", status == 400, status)
    upload = farmer.http.post("/uploads", files={"image": ("leaf.jpg", b"\xff\xd8\xff" + b"0" * 400, "image/jpeg")})
    status = upload.status_code if upload.status_code >= 400 else farmer.http.post(
        "/predictions", json={"imageId": upload.json()["data"].get("image", upload.json()["data"])["id"], "cropName": "cotton"}).status_code
    check("chain", BOTH, "A damaged photo is refused", status == 400, status)
    with open(s.logs["ai"], encoding="utf-8", errors="replace") as f:
        check("secrets", M1, "The AI service writes no key into its log", SERVICE_KEY not in f.read(), "not found")


def held_back(s, farmer, leaf):
    leaking_raw, total = [], 0
    for case in display_cases.cases():
        s.middle.say(case)
        crop = "cotton" if case["name"] == "answer_for_another_crop" else (case.get("body") or {}).get("crop", "cotton")
        before = int(s.db.sql("SELECT count(*) FROM predictions"))
        r = farmer.predict(leaf, crop=crop)
        stored = int(s.db.sql("SELECT count(*) FROM predictions")) - before
        if case["show"] == display_cases.ERROR:
            check("held back", M2, f"{case['name']}: error and nothing stored that looks like a result", r.status_code >= 400 and not stored, f"{r.status_code}, {stored} stored")
            continue
        label = case["body"]["predicted_class"]
        if case["show"] == display_cases.NAME:
            p = User.data(r)["prediction"]
            check("held back", M2, f"{case['name']}: the name is shown", words(label) in (p["predictedDisease"] or "").lower(), p["predictedDisease"])
            continue
        total += 1
        if r.status_code >= 400:
            check("held back", M2, f"{case['name']}: no name, no verdict, no steps", True, f"refused with {r.status_code}")
            continue
        p = User.data(r)["prediction"]
        found = shown(User.data(farmer.http.get(f"/predictions/{p['id']}"))["prediction"], label) or shown(p, label)
        check("held back", M2, f"{case['name']}: no name, no verdict, no steps", not found, ", ".join(found) or "nothing shown")
        if {"predicted_class", "top_3"} & set(p.get("rawResponse") or {}):
            leaking_raw.append(case["name"])
    check("held back", M2, "The raw names of held-back results do not reach the app", not leaking_raw, f"{len(leaking_raw)} of {total} held-back cases send them")
    rows = User.data(farmer.http.get("/predictions?limit=100"))
    rows = rows if isinstance(rows, list) else rows["items"]
    bad = [p for p in rows if (p["rawResponse"] or {}).get("prediction_status") != "ACCEPTED" and p["predictedDisease"]]
    check("held back", M2, "The history shows no held-back name", not bad, f"{len(bad)} held-back rows with a name")
    # As the backend stored it before the rule existed. The number must stay the same with and without such rows.
    def seen():
        found = User.data(farmer.http.get("/predictions?search=blight&limit=100"))
        numbers = User.data(farmer.http.get("/predictions/summary"))["summary"]
        return len(found if isinstance(found, list) else found["items"]), numbers["healthyCount"], numbers["diseasedCount"]
    where = "WHERE raw_response->>'prediction_status' = 'LOW_CONFIDENCE'"
    s.db.sql(f"CREATE TABLE before_test AS SELECT id, predicted_disease, is_healthy FROM predictions {where}; UPDATE predictions SET predicted_disease = NULL, is_healthy = NULL {where}")
    without = seen()
    s.db.sql(f"UPDATE predictions SET predicted_disease = 'Cotton - Bacterial Blight', is_healthy = (raw_response->>'predicted_class' = 'healthy') {where}")
    with_old = seen()
    s.db.sql("UPDATE predictions p SET predicted_disease = b.predicted_disease, is_healthy = b.is_healthy FROM before_test b WHERE b.id = p.id; DROP TABLE before_test")
    check("held back", M2, "Search and numbers tell nothing about held-back results stored earlier", without == with_old, f"found, healthy, diseased: {without} without them, {with_old} with them")


def advice(s, farmer, leaf):
    classes = [(crop, label) for crop in ("cotton", "groundnut") for label in display_cases.contract._classes(crop)]
    verified = []
    for crop, label in classes:
        s.middle.say({"status": 200, "body": display_cases.contract._v1(crop, label, "accepted") | {
            "prediction_status": "ACCEPTED", "displayable_class": label, "low_confidence": False}})
        if disease_advice(User.data(farmer.predict(leaf, crop=crop))["prediction"]):
            verified.append(label)
    check("advice", M2, "No class gets advice that no expert approved", not verified, f"{len(verified)} of {len(classes)} classes get it")
    a = User.data(farmer.http.post("/intelligence/assess", json={"crop": "cotton", "predictedDisease": "Bacterial Blight", "isHealthy": False, "confidence": 0.99}))
    text = json.dumps(a)
    check("advice", M2, "Made-up values sent by a user give no 'VERIFIED' advice", '"VERIFIED"' not in text, "VERIFIED" if '"VERIFIED"' in text else "none")
    text = json.dumps(User.data(farmer.http.get("/intelligence/diseases/cotton/bacterial_blight")))
    check("advice", M2, "The disease page calls nothing 'VERIFIED' that no expert approved", '"VERIFIED"' not in text, "VERIFIED" if '"VERIFIED"' in text else "none")


def failures(s, farmer, leaf):
    for name, answer, want in (("does not answer in time", lambda: time.sleep(4) or (200, [], b"{}"), 504), ("is not there", None, 503)):
        if answer:
            s.middle.answer = answer
        else:
            s.middle.answer, target, s.middle.target = None, s.middle.target, f"http://127.0.0.1:{free_port()}"
            s.middle.answer = lambda: (_ for _ in ()).throw(OSError())  # closes the connection without an answer
        before, start = s.db.sql("SELECT count(*) FROM predictions"), time.perf_counter()
        r = farmer.predict(leaf)
        check("failure", M2, f"AI service {name}: clear error, nothing stored", r.status_code == want and s.db.sql("SELECT count(*) FROM predictions") == before,
              f"{r.status_code} after {time.perf_counter() - start:.1f} s")
    s.middle.target = target
    image, before = farmer.upload(leaf)["id"], int(s.db.sql("SELECT count(*) FROM predictions"))
    s.middle.answer = lambda: time.sleep(4) or (200, [], b"{}")
    first = farmer.http.post("/predictions", json={"imageId": image, "cropName": "cotton"}).status_code
    s.middle.say(display_cases.cases()[0])
    second = farmer.http.post("/predictions", json={"imageId": image, "cropName": "cotton"}).status_code
    stored = int(s.db.sql("SELECT count(*) FROM predictions")) - before
    check("failure", M2, "A second try after a time-out stores exactly one prediction", (first, second, stored) == (504, 201, 1), f"{first}, then {second}, {stored} stored")
    image = farmer.upload(leaf)["id"]
    first, second = (User.data(farmer.http.post("/predictions", json={"imageId": image, "cropName": "cotton"}))["prediction"]["id"] for _ in range(2))
    left = len(User.data(farmer.http.get(f"/predictions/{first}"))["prediction"]["images"])
    check("failure", M2, "The same photo sent twice: no prediction loses its photo", first == second or left == 1, f"two predictions, the older one has {left} photos")


def access(s, farmer, farm, leaf):
    s.middle.say(display_cases.cases()[0])
    exif = Image.Exif()
    exif[0x010F], exif[0x0112] = "SYNTHETIC CAMERA", 6
    exif.get_ifd(0x8825).update({1: "N", 2: (1.0, 2.0, 3.0), 3: "E", 4: (4.0, 5.0, 6.0)})
    with Image.open(io.BytesIO(leaf)) as im:
        out = io.BytesIO()
        im.crop((0, 0, 384, 256)).save(out, "JPEG", exif=exif)  # wide, stored with "turn me": upright it is tall
    image = farmer.upload(out.getvalue(), farmId=farm)["id"]
    prediction = User.data(farmer.http.post("/predictions", json={"imageId": image, "cropName": "cotton", "farmId": farm}))["prediction"]["id"]
    User.data(farmer.http.patch("/users/profile", json={"phone": PHONE}))
    paths = {"farm": f"/farms/{farm}", "photo": f"/uploads/{image}/file", "photo data": f"/uploads/{image}", "prediction": f"/predictions/{prediction}", "profile": f"/users/{farmer.id}"}
    other, agronomist, admin = User(s, "other"), User(s, "agronomist", "AGRONOMIST"), User(s, "admin", "ADMIN")
    for user, name, must in ((other, "Another farmer", "opens nothing of this farmer"), (agronomist, "An agronomist without an order", "opens nothing of this farmer")):
        opened = [k for k, path in paths.items() if user.http.get(path).status_code == 200]
        check("access", M2, f"{name} {must}", not opened, ", ".join(opened) or "nothing")
    trace = farmer.http.get(paths["farm"]).headers.get("x-request-id", "")
    opened = [k for k, path in paths.items() if other.http.get(path, headers={"X-Request-ID": trace}).status_code == 200]
    check("access", M2, "The request ID of the owner opens nothing for others", bool(trace) and not opened, ", ".join(opened) or "nothing")
    r = other.http.post("/predictions", json={"imageId": image, "cropName": "cotton"})
    check("access", M2, "Another farmer cannot use this photo for a prediction", r.status_code == 403, r.status_code)
    status = httpx.get(f"{s.url}/api/v1/farms/{farm}").status_code
    check("access", M2, "Without a login nothing opens", status == 401, status)
    status = httpx.post(f"{s.url}/api/v1/auth/register", json={"email": "x@example.invalid", "password": PASSWORD, "fullName": "Synthetic X", "role": "ADMIN"})
    role = status.json().get("data", {}).get("user", {}).get("role") if status.status_code < 400 else "refused"
    check("access", M2, "Nobody can sign up as an administrator", role != "ADMIN", role)
    opened = [k for k, path in paths.items() if admin.http.get(path).status_code == 200]
    time.sleep(0.3)
    with open(s.logs["backend"], encoding="utf-8", errors="replace") as f:
        lines = [json.loads(x) for x in f if '"foreign_access"' in x]
    written = {x["objectType"] for x in lines if x["userId"] == admin.id and x["allowed"]}
    check("access", M2, "What an administrator opens is written down", len(opened) == 5 and {"farm", "image", "prediction", "profile"} <= written,
          f"opened {len(opened)} of 5, " + (f"log lines for {', '.join(sorted(written))}" if written else "no log of it"))
    refused = {x["objectType"] for x in lines if x["userId"] == other.id and not x["allowed"]}
    check("access", M2, "A refused try is written down with user and record", {"farm", "image", "prediction", "profile"} <= refused, ", ".join(sorted(refused)) or "no log of it")
    with Image.open(io.BytesIO(farmer.http.get(paths["photo"]).content)) as im:
        after = im.getexif()
        check("photo privacy", M2, "A photo from the backend holds no place and no camera name", not after.get_ifd(0x8825) and 0x010F not in after,
              "place and camera name are in the file" if after.get_ifd(0x8825) else "no place")
        check("photo privacy", BOTH, "The photo is still the right way up (the AI service uses the stored rotation)", after.get(0x0112) == 6 or im.width < im.height, "rotation kept")
        with Image.open(io.BytesIO(out.getvalue())) as sent:
            check("photo privacy", M2, "The picture itself is unchanged", sent.convert("RGB").tobytes() == im.convert("RGB").tobytes(), "same picture")


def app_in_browser(s, farmer, folder, photo, shots):
    try:
        if not s.built:
            raise FileNotFoundError("the app could not be built")
        b = Browser(folder)
    except (FileNotFoundError, queue.Empty) as error:
        return check("app", M2, "The app shows held-back results safely", None, f"not run: {error or 'browser did not start'}")
    try:
        b("goto", url=f"{s.middle.web}/login", wait="!!document.querySelector('#login-email')")
        b("fill", selector="#login-email", value=farmer.email)
        b("fill", selector="#login-password", value=PASSWORD)
        b("click", selector="button[type=submit]")
        b("wait", expression="location.pathname === '/dashboard'")
        by_name = {c["name"]: c for c in display_cases.cases()}
        for name in ("accepted", "low_confidence", "low_confidence_healthy", "poor_photo", "status_missing"):
            case = by_name[name]
            s.middle.say(case)
            label = case["body"]["predicted_class"]
            b("goto", url=f"{s.middle.web}/diagnose", wait="!!document.querySelector('#diagnose-crop-name') && !!document.querySelector('input[type=file]')")
            b("file", selector="input[type=file]", file=photo)
            b("fill", selector="#diagnose-crop-name", value=case["body"]["crop"])
            b("wait", expression="!document.querySelector('form button[type=submit]').disabled")
            b("click", selector="form button[type=submit]")
            b("wait", expression="!!document.querySelector('.kpi-label, .alert-error')")
            text = b("text", selector=".two-col > div:last-child, .alert-error")
            if shots and name in ("accepted", "low_confidence_healthy", "poor_photo"):
                b("shot", file=os.path.join(shots, f"{name}.png"))
            if case["show"] == display_cases.NAME:
                check("app", M2, "accepted: the page shows the name and no 'Verified Source'", words(label) in text.lower() and "Verified Source" not in text,
                      "Verified Source" if "Verified Source" in text else "name only")
                continue
            seen = [w for w, found in ((label, words(label) in text.lower() if label != "healthy" else False), ("Disease Detected", "Disease Detected" in text),
                                       ("Healthy", re.search(r"\bHealthy\b", text)), ("Verified Source", "Verified Source" in text), ("percentage", re.search(r"\d+%", text))) if found]
            check("app", M2, f"{name}: the page shows no name, no verdict and no percentage", not seen, ", ".join(seen) or "nothing of it")
        for page, wait in (("dashboard", "document.querySelectorAll('.data-table tbody tr').length > 0"), ("history", "document.querySelectorAll('tbody tr').length > 0")):
            b("goto", url=f"{s.middle.web}/{page}", wait=wait)
            # The four newest rows are the held-back results from above.
            text = b("text", selector="tbody tr:nth-child(-n+4)")
            seen = [w for w in ("Bacterial Blight", "Rust", "Healthy", "NONE") if w in text]
            check("app", M2, f"The page '{page}' shows no name and no 'Healthy' for held-back results", not seen, ", ".join(seen) or "nothing of it")
    finally:
        b.close()


def proposed_tables(s, farmer, leaf):
    add, remove = (os.path.join(SQL, n) for n in ("proposed_schema_additions.sql", "proposed_schema_rollback.sql"))
    if not os.path.isfile(add):
        return
    old = "SELECT md5(string_agg(t, '|' ORDER BY t)) FROM (SELECT concat_ws(',', id, farmer_id, predicted_disease, confidence, raw_response, created_at) t FROM predictions) x"
    before, counts = s.db.sql(old), "SELECT (SELECT count(*) FROM predictions), (SELECT count(*) FROM recommendations), (SELECT count(*) FROM crop_images), (SELECT count(*) FROM farms)"
    numbers = s.db.sql(counts)
    s.db.sql("", file=add)
    check("database", M2, "The proposed fields can be added without changing an old row", s.db.sql(old) == before and s.db.sql(counts) == numbers, f"rows {numbers}")
    s.middle.say(display_cases.cases()[0])
    status = farmer.predict(leaf).status_code
    check("database", M2, "The backend still works with the added fields", status == 201, status)
    examples = {e["path"]: json.dumps(e["response"]).replace("'", "''") for e in display_cases.contract.examples() if e["path"].startswith("/v1/")}
    s.db.sql("INSERT INTO advice_answers (prediction_id, recommendation_id, status, knowledge_base_version, engine_version, response) SELECT p.id, "
             "r->>'recommendation_id', r->>'recommendation_status', r->>'knowledge_base_version', r->>'engine_version', r "
             f"FROM (SELECT id FROM predictions LIMIT 1) p, (SELECT '{examples['/v1/recommendations']}'::jsonb r) x")
    for kind, path in (("ENVIRONMENT", "/v1/environmental-assessments"), ("DISEASE_RISK", "/v1/disease-risk-assessments")):
        s.db.sql("INSERT INTO field_assessments (farm_id, kind, assessment_id, data_origin, status, response) SELECT f.id, "
                 f"'{kind}', r->>'assessment_id', r->>'data_origin', coalesce(r->>'assessment_status', r->>'data_quality_status'), r FROM (SELECT id FROM farms LIMIT 1) f, (SELECT '{examples[path]}'::jsonb r) x")
    stored = s.db.sql("SELECT (SELECT count(*) FROM advice_answers), (SELECT count(*) FROM field_assessments)")
    check("database", BOTH, "Real answers for advice, readings and risk fit into the proposed tables", stored == "1|2", stored)
    s.db.sql("", file=os.path.join(SQL, "proposed_duplicate_requests.sql"))
    again = "INSERT INTO prediction_requests (user_id, idempotency_key, request_hash) VALUES ('{}', 'synthetic-key-0001', 'x') ON CONFLICT DO NOTHING"
    other = s.db.sql("SELECT id FROM users WHERE id <> '" + farmer.id + "' LIMIT 1")
    for user in (farmer.id, farmer.id, other):
        s.db.sql(again.format(user))
    rows = s.db.sql("SELECT count(*), count(DISTINCT user_id) FROM prediction_requests")
    check("database", M2, "The proposed table lets the same request start only once for each user", rows == "2|2", rows)
    s.db.sql("DROP TABLE prediction_requests")
    s.db.sql("DELETE FROM predictions WHERE created_at = (SELECT max(created_at) FROM predictions)")
    s.db.sql("", file=remove)
    check("database", M2, "The additions can be taken back", s.db.sql(old) == before, "same rows")


def database_fails(s, farmer, leaf):
    s.middle.say(display_cases.cases()[0])
    image, ready = farmer.upload(leaf)["id"], s.middle.answer

    def answer():
        s.db.stop()
        return ready()

    s.middle.answer = answer
    r = farmer.http.post("/predictions", json={"imageId": image, "cropName": "cotton"})
    leak = re.search(r"(?i)prisma|postgres|econn|127\.0\.0\.1|select ", r.text)
    check("failure", M2, "The database fails after the prediction: safe error without internal details", r.status_code >= 500 and not leak, f"{r.status_code}, {'details' if leak else 'no details'}")
    s.end(s.processes[-1])
    with open(s.logs["backend"], encoding="utf-8", errors="replace") as f:
        log = f.read()
    found = [n for n, v in (("key", SERVICE_KEY), ("password", PASSWORD), ("login token", farmer.token), ("phone number", PHONE), ("email", farmer.email)) if v in log]
    check("secrets", M2, "The backend writes no key, password, token, phone number or email into its log", not found and len(log) > 1000, ", ".join(found) or "not found")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--backend", default=os.path.join(_ROOT, "backend"))
    parser.add_argument("--frontend", default=os.path.join(_ROOT, "frontend"))
    parser.add_argument("--out", help="file for the results")
    parser.add_argument("--shots", help="existing folder for pictures of the app")
    args = parser.parse_args()
    start = time.perf_counter()
    folder = tempfile.mkdtemp(prefix="sch-e2e-")
    stack = None
    try:
        stack = Stack(folder, os.path.abspath(args.backend), os.path.abspath(args.frontend))
        leaf = photos.small_photo("cotton")
        photo = os.path.join(folder, "leaf.jpg")
        with open(photo, "wb") as f:
            f.write(leaf)
        farmer = User(stack, "farmer")
        farm = User.data(farmer.http.post("/farms", json={"name": "Synthetic farm"}))["farm"]["id"]
        crop = User.data(farmer.http.post("/crops", json={"farmId": farm, "cropName": "Cotton"}))["crop"]["id"]
        real_service(stack, farmer, farm, crop, leaf)
        stack.end(stack.ai)  # frees its memory: all other answers are prepared ones
        held_back(stack, farmer, leaf)
        advice(stack, farmer, leaf)
        failures(stack, farmer, leaf)
        access(stack, farmer, farm, leaf)
        app_in_browser(stack, farmer, folder, photo, args.shots)
        proposed_tables(stack, farmer, leaf)
        database_fails(stack, farmer, leaf)
    finally:
        if stack:
            stack.close()
        for _ in range(20):
            shutil.rmtree(folder, ignore_errors=True)
            if not os.path.exists(folder):
                break
            time.sleep(0.25)
    count = {r: sum(c["result"] == r for c in checks) for r in ("OK", "GAP", "NOT_RUN")}
    for c in checks:
        print(f"{c['result']:7} {c['topic']:13} {c['must']}  [{c['seen']}]")
    print(count, f"{time.perf_counter() - start:.0f} seconds")
    if args.out:
        def digest(path):
            files = sorted(os.path.join(d, f) for d, _, n in os.walk(path) for f in n)
            return hashlib.sha256(b"".join(hashlib.sha256(open(f, "rb").read()).digest() for f in files)).hexdigest()[:16]
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"note": "Made-up users, scores, coordinates and sensor values. Says nothing about crops, farmers or Gujarat.",
                       "code": {"backend/src": digest(os.path.join(args.backend, "src")), "frontend/src": digest(os.path.join(args.frontend, "src"))},
                       "count": count, "checks": checks}, f, indent=2, ensure_ascii=False)
            f.write("\n")
    return 1 if count["GAP"] or count["NOT_RUN"] else 0


if __name__ == "__main__":
    sys.exit(main())
