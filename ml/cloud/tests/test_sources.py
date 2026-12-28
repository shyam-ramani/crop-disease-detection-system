"""Connectors, retries, the cache and batches, against a small server on this computer."""

import hashlib
import http.server
import os
import threading
import time

import numpy as np
import pytest

from ml.cloud import place, stream
from ml.cloud.connectors import Temporary, add_provider, check_source, connect
from ml.pipeline.common import ROOT, PipelineError

REV = "a" * 40


class Server(http.server.BaseHTTPRequestHandler):
    plan, seen = [], []

    def do_GET(self):
        type(self).seen.append((self.path, dict(self.headers)))
        status, headers, body = self.plan.pop(0) if self.plan else (200, {}, b"photo:" + self.path.encode())
        if status == "slow":
            time.sleep(1.5)
            status = 200
        self.send_response(status)
        for k, v in {"Content-Length": str(len(body)), **headers}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


@pytest.fixture
def server():
    Server.plan, Server.seen = [], []
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}"
    s.shutdown()
    s.server_close()


def hub(address, **options):
    c = connect({"provider": "huggingface", "repository": "owner/leaves", "revision": REV, "endpoint": address}, **{"timeout_seconds": 1, **options})
    c.waits = []
    c.sleep = c.waits.append
    return c


def code(work):
    with pytest.raises(PipelineError) as e:
        work()
    return e.value.code


def test_hugging_face_reads_one_file_at_a_fixed_commit(server, monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "hf_secret")
    assert hub(server).read("a b/1.jpg") == f"photo:/datasets/owner/leaves/resolve/{REV}/a%20b/1.jpg".encode()
    assert Server.seen[0][1]["Authorization"] == "Bearer hf_secret"


def test_the_token_is_not_sent_on_after_a_redirect(server, monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "hf_secret")
    Server.plan = [(302, {"Location": server + "/file-server/1.jpg"}, b"")]
    assert hub(server).read("1.jpg") == b"photo:/file-server/1.jpg"
    assert "Authorization" not in Server.seen[1][1]


def test_redirect_to_an_unprotected_address_is_refused(server):
    Server.plan = [(302, {"Location": "http://example.org/1.jpg"}, b"")]
    assert code(lambda: hub(server).read("1.jpg")) == "unsafe_address"


def test_temporary_problems_are_tried_again(server):
    Server.plan = [(503, {}, b""), (429, {"Retry-After": "7"}, b""), (200, {"Content-Length": "99"}, b"cut")]
    c = hub(server)
    assert c.read("1.jpg").startswith(b"photo:")
    assert len(c.waits) == 3 and c.waits[1] >= 7


def test_timeout_and_giving_up(server):
    Server.plan = [("slow", {}, b"x")] * 2
    c = hub(server, timeout_seconds=0.3, attempts=2)
    assert code(lambda: c.read("1.jpg")) == "source_unavailable" and len(c.waits) == 1


@pytest.mark.parametrize("status, expected", [(401, "access_denied"), (403, "access_denied"), (404, "not_found"), (400, "request_refused")])
def test_final_answers_are_not_repeated(server, status, expected):
    Server.plan = [(status, {}, b"")]
    assert code(lambda: hub(server).read("1.jpg")) == expected and len(Server.seen) == 1


def test_file_that_is_too_large(server):
    Server.plan = [(200, {}, b"x" * 2_000_000)]
    assert code(lambda: hub(server, max_file_mb=1).read("1.jpg")) == "file_too_large"


@pytest.mark.parametrize("source, expected", [
    ({"provider": "ftp"}, "unknown_provider"), ({"provider": "s3", "bucket": "b", "secret_key": "x"}, "invalid_config"),
    ({"provider": "s3", "bucket": "b", "endpoint": "https://user:pw@example.org"}, "invalid_config"), ({"provider": "s3", "bucket": "b", "endpoint": "http://example.org"}, "unsafe_address")])
def test_unsafe_source_descriptions(source, expected):
    assert code(lambda: check_source(source)) == expected


def test_a_branch_is_not_a_version():
    assert code(lambda: connect({"provider": "huggingface", "repository": "a/b", "revision": "main"})) == "invalid_config"


def test_local_source_stays_in_its_folder(tmp_path):
    (tmp_path / "in").mkdir()
    (tmp_path / "in/1.jpg").write_bytes(b"1")
    (tmp_path / "secret").write_bytes(b"2")
    c = connect({"provider": "local", "folder": str(tmp_path / "in")})
    assert c.read("1.jpg") == b"1" and code(lambda: c.read("../secret")) == "unsafe_path" and code(lambda: c.read("2.jpg")) == "not_found"


def test_project_source_reads_only_datasets():
    c = connect({"provider": "project"})
    assert code(lambda: c.read("backend/.env")) == "unsafe_path" and code(lambda: c.read("ml/datasets/../../backend/.env")) == "unsafe_path"


def test_a_later_provider_can_be_added(monkeypatch):
    from ml.cloud import connectors
    monkeypatch.setattr(connectors, "_PROVIDERS", dict(connectors._PROVIDERS))

    class Memory(connectors.Connector):
        provider = "memory"

        def _fetch(self, key):
            return key.encode()
    add_provider(Memory)
    assert connect({"provider": "memory"}).read("x") == b"x" and code(lambda: add_provider(Memory)) == "already_exists"


class FakeS3:
    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def get_object(self, **k):
        self.asked.append(k)
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        import io
        return {"ContentLength": len(a), "Body": io.BytesIO(a)}


def refused(status):
    e = Exception("the message could hold private details")
    e.response = {"ResponseMetadata": {"HTTPStatusCode": status}}
    return e


def test_s3_prefix_retry_and_refusal():
    client = FakeS3(refused(503), TimeoutError(), b"photo", refused(403))
    from ml.cloud.connectors import S3
    c = S3({"provider": "s3", "bucket": "b", "prefix": "p/"}, client=client)
    c.sleep = lambda _: None
    assert c.read("aa/x") == b"photo" and client.asked[0] == {"Bucket": "b", "Key": "p/aa/x"}
    with pytest.raises(PipelineError) as e:
        c.read("y")
    assert e.value.code == "access_denied" and "private" not in str(e.value)


def test_real_boto3_client_with_a_local_server(server):
    pytest.importorskip("boto3")
    c = connect({"provider": "s3", "bucket": "b", "endpoint": server, "region": "us-east-1"}, timeout_seconds=2)
    c.sleep = lambda _: None
    Server.plan = [(503, {}, b""), (200, {}, b"photo")]
    assert c.read("aa/x") == b"photo" and Server.seen[-1][0].startswith("/b/aa/x")


# ---- storage place, cache and batches

def test_storage_has_no_default_and_never_lies_in_the_project(monkeypatch):
    monkeypatch.delenv("SMART_CROP_ML_STORAGE")
    assert code(place.folder) == "storage_not_set"
    for bad in (str(ROOT / "ml" / "x"), str(ROOT.parent), "relative"):
        monkeypatch.setenv("SMART_CROP_ML_STORAGE", bad)
        assert code(place.folder) == "protected_location"
    assert code(lambda: place.need_space(ROOT, 1e9)) == "disk_almost_full"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def test_cache_keeps_its_size_and_removes_only_its_own_files(tmp_path):
    folder = tmp_path / "cache"
    items = [bytes([i]) * 1000 for i in range(5)]
    cache = stream.Cache(folder, 3500 / 2**30, 0)
    mine = folder / sha(items[0])[:2] / "holiday.jpg"
    for i, x in enumerate(items):
        cache.put(sha(x), x)
        os.utime(folder / sha(x)[:2] / sha(x), (i, i))
        mine.parent.mkdir(exist_ok=True)
        mine.write_bytes(b"mine")
    assert cache.size <= 3500 and cache.get(sha(items[0])) is None and cache.get(sha(items[4])) == items[4]
    cache.clean()
    assert cache.size == 0 and mine.read_bytes() == b"mine"


def test_cache_does_not_fill_the_disk_and_repairs_damage(tmp_path):
    full = stream.Cache(tmp_path / "a", 1, min_free_gb=1e9)
    assert not full.put(sha(b"x"), b"x")
    cache = stream.Cache(tmp_path / "b", 1, 0)
    cache.put(sha(b"x"), b"x")
    (tmp_path / "b" / sha(b"x")[:2] / sha(b"x")).write_bytes(b"damaged")
    assert cache.get(sha(b"x")) is None


class Slow:
    """Answers in a mixed-up order."""
    def __init__(self):
        self.now = self.most = 0
        self.lock = threading.Lock()

    def read(self, key):
        with self.lock:
            self.now += 1
            self.most = max(self.most, self.now)
        time.sleep(0.02 if int(key) % 3 == 0 else 0)
        with self.lock:
            self.now -= 1
        return key.encode()


def photos(n):
    return [{"path": str(i), "sha256": sha(str(i).encode())} for i in range(n)]


def test_batches_keep_their_order_and_do_not_load_everything():
    source, order = Slow(), list(np.random.default_rng(0).permutation(100))
    r = stream.Reader(source)
    got = stream.batches(r, photos(100), order, 8, lambda data, at: np.array([int(data), at]), workers=4, ahead=2)
    first, ids = next(got)
    time.sleep(0.1)
    assert r.counts["photos"] <= 24 and first[:, 0].tolist() == ids == order[:8]
    rest = [ids, *(i for _, i in got)]
    assert sum(map(list, rest), []) == order and source.most <= 4


def test_a_changed_photo_stops_the_work():
    bad = photos(3)
    bad[2]["sha256"] = "0" * 64
    assert code(lambda: list(stream.batches(stream.Reader(Slow()), bad, [0, 1, 2], 1, lambda d, _: np.zeros(1)))) == "photo_changed"


def test_cache_saves_requests(tmp_path):
    r = stream.Reader(Slow(), stream.Cache(tmp_path, 1, 0))
    for _ in range(2):
        r.read(photos(5)[4])
    assert r.counts == {"photos": 2, "from_cache": 1, "bytes_fetched": 1}


def test_waiting_time_is_limited():
    c = connect({"provider": "project"})
    c.waits, c.sleep = [], lambda s: c.waits.append(s)
    c._fetch = lambda key: (_ for _ in ()).throw(Temporary("busy", 9999))
    assert code(lambda: c.read("x")) == "source_unavailable" and max(c.waits) <= 60
