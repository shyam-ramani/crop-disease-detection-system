"""Start-up time, answer times, memory and processor use of the real service over HTTP, with V1 only.

    .\\venv\\Scripts\\python.exe benchmarks\\benchmark_api.py

Takes under a minute. Run it on an otherwise idle machine. It starts its own server on a free local port and stops it again.
The photos are the committed test photos and the sensor values are made up. This measures speed, not accuracy.
"""

import ctypes
import json
import os
import platform
import signal
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import benchmark_inference as base  # also puts the service on the import path

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "tests"))


def serve(port):
    import uvicorn

    # On Windows, sys.executable of a virtual environment is only a launcher, so the real process gives its own number.
    print(os.getpid(), flush=True)
    uvicorn.run("app.main:app", host="127.0.0.1", port=port, log_level="warning")


def use(pid):
    """Memory now, highest memory so far and processor time of a process."""
    if sys.platform != "win32":
        with open(f"/proc/{pid}/status") as f:
            mb = {line.split(":")[0]: int(line.split()[1]) / 1024 for line in f if line.startswith("Vm")}
        with open(f"/proc/{pid}/stat") as f:
            ticks = f.read().rsplit(")", 1)[1].split()[11:13]
        return {"rss_mb": round(mb["VmRSS"], 1), "peak_rss_mb": round(mb["VmHWM"], 1),
                "cpu_s": sum(map(int, ticks)) / os.sysconf("SC_CLK_TCK")}

    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong), ("peak", ctypes.c_size_t), ("now", ctypes.c_size_t),
                    *((f"x{i}", ctypes.c_size_t) for i in range(6))]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = ctypes.c_void_p
    handle = ctypes.c_void_p(kernel32.OpenProcess(0x1000 | 0x0010, False, pid))  # query and read
    counters, times = Counters(cb=ctypes.sizeof(Counters)), [ctypes.c_ulonglong() for _ in range(4)]
    try:
        if not (kernel32.K32GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
                and kernel32.GetProcessTimes(handle, *map(ctypes.byref, times))):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        kernel32.CloseHandle(handle)
    return {"rss_mb": round(counters.now / 2**20, 1), "peak_rss_mb": round(counters.peak / 2**20, 1),
            "cpu_s": (times[2].value + times[3].value) / 1e7}


class Server:
    def __enter__(self):
        import httpx

        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        env = {**os.environ, "AI_DEVICE": "cpu", "ENABLE_V2_RELIABILITY_PIPELINE": "false", "LOG_LEVEL": "WARNING"}
        start = time.perf_counter()
        self.process = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--serve", str(port)], env=env, text=True,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.pid = int(self.process.stdout.readline())
        self.client = httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=60)
        while True:
            try:
                if self.client.get("/ready").status_code == 200:
                    break
            except httpx.TransportError:
                pass
            if self.process.poll() is not None or time.perf_counter() - start > 40:
                self.__exit__()
                sys.exit("BLOCKED: the service did not become ready. Are the trained weights in ml/models?")
            time.sleep(0.05)
        self.ready_ms = round((time.perf_counter() - start) * 1000)
        return self

    def use(self):
        return use(self.pid)

    def __exit__(self, *_):
        self.client.close()
        if self.process.poll() is None:
            os.kill(self.pid, signal.SIGTERM)  # only the server that this script started
        self.process.wait(20)

    def post(self, path, **kwargs):
        answer = self.client.post(path, **kwargs)
        if answer.status_code != 200:
            raise RuntimeError(f"{path} answered {answer.status_code}")
        return answer.json()


def main():
    import synthetic_telemetry
    import torch

    photos = {"small": base.small_photo("cotton"), "phone": base.photo("cotton")}
    message = synthetic_telemetry.message("valid", datetime.now(timezone.utc), location={"state": "Gujarat"})
    advice = {"prediction_id": "benchmark", "crop": "cotton", "prediction_status": "ACCEPTED", "predicted_class": "bacterial_blight"}
    risk = {"schema_version": "1.0", "environmental_message": message}
    report = {"environment": {
        "cpu": base.cpu_name(), "logical_cpus": os.cpu_count(), "os": platform.platform(), "python": platform.python_version(),
        "torch": torch.__version__, "device": "cpu", "pipeline": "V1 only", "photos": {k: f"{len(v)} bytes" for k, v in photos.items()}}}

    with Server() as first:
        report["start_to_ready_ms"] = [first.ready_ms]
    with Server() as s:
        report["start_to_ready_ms"].append(s.ready_ms)

        def photo(size="small", crop="cotton"):
            return s.post(f"/predict/{crop}", files={"file": ("l.jpg", photos[size], "image/jpeg")})

        report["after_start"] = s.use()
        t0 = time.perf_counter()
        photo()
        report["first_prediction_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        calls = {
            "prediction_small_photo": (photo, 60), "prediction_phone_photo": (lambda: photo("phone"), 20),
            "recommendation": (lambda: s.post("/v1/recommendations", json=advice), 100),
            "environmental_assessment": (lambda: s.post("/v1/environmental-assessments", json=message), 100),
            "disease_risk_assessment": (lambda: s.post("/v1/disease-risk-assessments", json=risk), 100)}
        report["one_at_a_time"] = {}
        for name, (call, n) in calls.items():
            before = s.use()["cpu_s"]
            row = base.measure(call, 3, n, lambda: None)
            report["one_at_a_time"][name] = {**row, "cpu_ms_per_call": round((s.use()["cpu_s"] - before) * 1000 / (n + 3), 1)}

        report["at_the_same_time"] = {}
        for users in (2, 4, 8):
            samples = []

            def one(_):
                t = time.perf_counter()
                photo()
                samples.append((time.perf_counter() - t) * 1000)

            t0 = time.perf_counter()
            with ThreadPoolExecutor(users) as pool:
                list(pool.map(one, range(users * 5)))
            seconds = time.perf_counter() - t0
            report["at_the_same_time"][f"{users}_users"] = {**base.stats(samples), "slowest_ms": round(max(samples), 1),
                                                            "photos_per_second": round(len(samples) / seconds, 1)}
        report["at_the_end"] = s.use()

    with open(os.path.join(_HERE, "results", "api_cpu.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--serve"]:
        serve(int(sys.argv[2]))
    else:
        main()
