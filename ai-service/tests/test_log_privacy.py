"""The metadata of a photo (EXIF, GPS position, camera, XMP) must not appear in the log. The photos are made here, all values are invented."""

import io
import json
import logging
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import pytest
import synthetic
import torch
from PIL import Image, ImageOps
from PIL.PngImagePlugin import PngInfo
from PIL.TiffImagePlugin import IFDRational
from uvicorn.logging import AccessFormatter, DefaultFormatter

from app.core import log_privacy
from app.core.logging import JsonFormatter, RequestIdFilter, TextFormatter, configure_logging, log_event
from app.main import app
from app.services.crop_identity_shadow import CropIdentityShadow
from app.utils import image_validation

SECRETS = {"make": "SecretMake", "model": "SecretModel 9", "artist": "Ramesh Secretname", "serial": "SN-SECRET-77", "lens": "SecretLens",
           "time": "2026:08:15 06:07:08", "xmp": "SecretXmp", "comment": "SecretComment"}
XMP = f'<x:xmpmeta xmlns:x="adobe:ns:meta/"><a>{SECRETS["xmp"]}</a></x:xmpmeta>'.encode()
# The position as Pillow prints it: numbers, fractions and raw bytes.
POSITION = [IFDRational(v, d) for v, d in ((23, 1), (17, 1), (48913, 1000))]
MARKS = [*SECRETS.values(), "48.913", "48913", repr(bytes.fromhex("0000bf11"))[2:-1], repr(bytes.fromhex("11bf0000"))[2:-1], "GPSLatitude", "Exif", "b'"]


def exif():
    e = Image.Exif()
    e[0x010F], e[0x0110], e[0x013B], e[0x0112] = SECRETS["make"], SECRETS["model"], SECRETS["artist"], 6
    details = e.get_ifd(0x8769)
    details[0x9003], details[0xA431], details[0xA434] = SECRETS["time"], SECRETS["serial"], SECRETS["lens"]
    details[0x9286] = b"ASCII\0\0\0" + SECRETS["comment"].encode()
    gps = e.get_ifd(0x8825)
    gps[1], gps[2], gps[3], gps[4] = "N", tuple(POSITION), "E", tuple(POSITION)
    return e


def photo(fmt="JPEG", size=(300, 200)):
    out, image = io.BytesIO(), synthetic.textured_image(size)
    options = {"exif": exif()}
    if fmt == "PNG":
        text = PngInfo()
        text.add_text("Comment", SECRETS["comment"])
        text.add_itxt("XML:com.adobe.xmp", XMP.decode())
        options["pnginfo"] = text
    else:
        options.update(quality=95, xmp=XMP)
    if fmt == "MPO":
        options.update(save_all=True, append_images=[synthetic.textured_image((64, 64))])
    image.save(out, fmt, **options)
    return out.getvalue()


def damaged(fmt="JPEG"):
    raw = photo(fmt)
    return raw[: len(raw) * 2 // 3]


def bad_exif():
    """The list of EXIF values claims more bytes than the file has."""
    raw = photo()
    at = raw.index(b"Exif\0\0") + 6
    return raw[:at + 8] + b"\xff\xff" + raw[at + 10:]


@contextmanager
def everything_logged(formatter, name=None):
    """All a handler of this logger would write, at DEBUG."""
    out, logger = io.StringIO(), logging.getLogger(name)
    handler, before = logging.StreamHandler(out), logger.level
    handler.addFilter(RequestIdFilter())
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    try:
        yield out
    finally:
        logger.removeHandler(handler)
        logger.setLevel(before)


TEXT = TextFormatter("%(asctime)s | %(levelname)s | %(name)s | request_id=%(request_id)s | %(message)s")
FORMATS = pytest.mark.parametrize("formatter", [TEXT, JsonFormatter()], ids=["text", "json"])


def assert_clean(text):
    assert [m for m in MARKS if m in text] == []
    assert "PIL." not in text


def post(client, data, path="/predict/cotton"):
    return client.post(path, files={"file": ("a.jpg", data, "image/jpeg")})


# The leak itself

def test_without_the_protection_the_same_photo_does_leak():
    """Control: otherwise the tests below would also pass with a photo that holds nothing."""
    pillow, factory = logging.getLogger("PIL"), logging.getLogRecordFactory()
    level = pillow.level
    logging.setLogRecordFactory(logging.LogRecord)
    pillow.propagate = True
    pillow.setLevel(logging.DEBUG)
    try:
        with everything_logged(TEXT) as log:
            image_validation.decode_rgb(photo())
    finally:
        logging.setLogRecordFactory(factory)
        pillow.propagate = False
        pillow.setLevel(level)
    for word in ("make", "model", "artist", "serial", "lens", "time"):
        assert SECRETS[word] in log.getvalue()
    assert "GPSLatitude" in log.getvalue()


@FORMATS
@pytest.mark.parametrize("fmt", ["JPEG", "MPO", "PNG", "WEBP"])
@pytest.mark.parametrize("path", ["/predict/cotton", "/predict/groundnut", "/v2/predict/cotton"])
def test_nothing_of_the_metadata_is_logged_for_a_good_photo(v2_client, formatter, fmt, path):
    with everything_logged(formatter) as log:
        assert post(v2_client, photo(fmt), path).status_code == 200
    assert "prediction_completed" in log.getvalue()
    assert_clean(log.getvalue())


@FORMATS
@pytest.mark.parametrize("data, status", [(damaged(), 400), (damaged("PNG"), 400), (damaged("WEBP"), 400), (photo(size=(20, 20)), 400), (photo(size=(900, 40)), 400), (photo("TIFF"), 415)],
                         ids=["damaged jpeg", "damaged png", "damaged webp", "too small", "too thin", "tiff"])
def test_nothing_is_logged_for_a_refused_photo(v1_client, formatter, data, status):
    with everything_logged(formatter) as log:
        assert post(v1_client, data).status_code == status
    assert "request_rejected" in log.getvalue()
    assert_clean(log.getvalue())


@pytest.mark.filterwarnings("always")
def test_a_damaged_metadata_block_is_not_logged_or_printed(v1_client, capfd):
    with everything_logged(TEXT) as log:
        post(v1_client, bad_exif())
    printed = capfd.readouterr()
    assert_clean(log.getvalue())
    assert not any(s in printed.out + printed.err for s in SECRETS.values())


# Errors

def leaking_errors():
    def plain():
        raise RuntimeError(f"cannot use {exif().tobytes()!r}")

    def words():
        raise ValueError(f"GPS position {POSITION} of {SECRETS['model']}")

    def chained():
        try:
            words()
        except ValueError as exc:
            raise RuntimeError("step failed") from exc

    def group():
        raise ExceptionGroup("several", [ValueError("harmless"), KeyError(f"camera_model {SECRETS['model']}")])

    def noted():
        error = RuntimeError("step failed")
        error.add_note(f"EXIF: {SECRETS['make']}")
        raise error

    def inside_pillow():
        class Box(tuple):
            def __iter__(self):
                raise TypeError(SECRETS["make"])  # no hint in the text: only the place shows that it is from Pillow
        Image.new("RGB", (9, 9)).crop(Box((0, 0, 1, 1)))

    return [plain, words, chained, group, noted, inside_pillow]


@FORMATS
@pytest.mark.parametrize("fail", leaking_errors(), ids=lambda f: f.__name__)
def test_an_error_with_metadata_keeps_its_place_but_not_its_text(v1_client, monkeypatch, formatter, fail):
    monkeypatch.setattr(app.state.model_manager.get_predictor("cotton"), "predict", lambda *_a, **_k: fail())
    with everything_logged(formatter) as log:
        assert post(v1_client, photo()).json()["error_code"] == "INFERENCE_FAILED"
    text = log.getvalue()
    assert_clean(text)
    assert "prediction_failed_detail" in text and log_privacy.WITHHELD in text
    assert "test_log_privacy.py" in text and re.search(r"(Error|Group): \[withheld", text)


def test_an_unexpected_error_in_the_photo_reader_is_clean_in_our_log_and_in_that_of_uvicorn(v1_client, monkeypatch):
    def broken(_raw):
        raise SystemError(f"exif {SECRETS['serial']}")

    monkeypatch.setattr(image_validation, "decode_rgb", broken)
    with everything_logged(TEXT) as log:
        assert post(v1_client, photo()).status_code == 500
    assert "unhandled_error" in log.getvalue()
    assert_clean(log.getvalue())
    try:
        broken(b"")
    except SystemError as exc:
        with everything_logged(DefaultFormatter("%(levelprefix)s %(message)s", use_colors=False), "uvicorn.error") as server_log:
            logging.getLogger("uvicorn.error").error("Exception in ASGI application\n", exc_info=exc)
    assert "Exception in ASGI application" in server_log.getvalue() and "SystemError: [withheld" in server_log.getvalue()
    assert_clean(server_log.getvalue())


def test_a_failing_shadow_does_not_log_metadata(v1_client):
    class Check:
        model_version = preprocessing_version = "fake"

        def look(self, _photo, _crop):
            raise RuntimeError(f"exif {SECRETS['make']}")

    shadow = CropIdentityShadow(Check())
    app.state.crop_identity_shadow = shadow
    with everything_logged(TEXT) as log:
        post(v1_client, photo())
        end = time.monotonic() + 10
        while not shadow.records() and time.monotonic() < end:
            time.sleep(0.005)
    assert shadow.records()[0].shadow_status == "ERROR"
    assert "crop_identity_shadow_failed" in log.getvalue()
    assert_clean(log.getvalue())


@FORMATS
def test_ordinary_errors_keep_their_text(formatter):
    with everything_logged(formatter) as log:
        try:
            raise ValueError("Checksum of cotton.pt differs")
        except ValueError:
            logging.getLogger("ai_service").exception("model_load_failed")
    assert "Checksum of cotton.pt differs" in log.getvalue() and "withheld" not in log.getvalue()


# Messages

@pytest.mark.parametrize("level", [logging.DEBUG, logging.INFO, logging.WARNING, logging.ERROR, logging.CRITICAL])
@FORMATS
def test_a_careless_log_line_is_cleaned_at_every_level(formatter, level):
    logger, image = logging.getLogger("some.library"), Image.open(io.BytesIO(photo()))
    with everything_logged(formatter) as log:
        logger.log(level, "photo %s of %s", image.info, "cotton")
        logger.log(level, "photo %s", exif())
        logger.log(level, "photo %(info)s", {"info": image.info})
        logger.log(level, "position %s", POSITION[2])
        logger.log(level, "raw %s", exif().tobytes())
        logger.log(level, f"camera make {SECRETS['make']}")
        logger.log(level, "failed: %s", ValueError(f"GPS {POSITION}"))
        log_event(logger, level, "photo_seen", crop="cotton", gps_latitude=48.913, info=image.info)
    assert_clean(log.getvalue())
    assert len(log.getvalue().splitlines()) == 8 and "cotton" in log.getvalue()


def test_a_value_that_cannot_be_read_never_stops_the_caller():
    class Broken:
        def __str__(self):
            raise RuntimeError("no text")

    with everything_logged(TEXT) as log:
        logging.getLogger("ai_service").info("value %s", Broken())
    assert log_privacy.WITHHELD in log.getvalue()


def test_the_access_log_keeps_its_line_and_its_five_values():
    formatter = AccessFormatter('%(client_addr)s "%(request_line)s" %(status_code)s', use_colors=False)
    with everything_logged(formatter, "uvicorn.access") as log:
        for path in ("/predict/cotton", "/x?latitude=48.913"):
            logging.getLogger("uvicorn.access").info('%s - "%s %s HTTP/%s" %d', "1.2.3.4:5", "GET", path, "1.1", 404)
    first, second = log.getvalue().splitlines()
    assert "/predict/cotton" in first and "404" in second and "48.913" not in second


def test_setting_up_twice_changes_nothing_and_a_module_of_pillow_cannot_be_opened_again():
    factory, child = logging.getLogRecordFactory(), logging.getLogger("PIL.TiffImagePlugin")
    configure_logging("DEBUG")
    assert logging.getLogRecordFactory() is factory and logging.getLogger("PIL").propagate is False
    child.setLevel(logging.DEBUG)
    try:
        with everything_logged(TEXT) as log:
            image_validation.decode_rgb(photo())
        assert log.getvalue() == ""
    finally:
        child.setLevel(logging.NOTSET)


def test_the_real_setup_in_a_new_process_writes_nothing_about_the_photo(tmp_path):
    """No test tool in between: the handlers that the service itself sets up, at DEBUG."""
    (tmp_path / "a.jpg").write_bytes(photo())
    code = ("import sys; from app.core.logging import configure_logging; configure_logging('DEBUG', sys.argv[2]); import logging\n"
            "from app.utils.image_validation import decode_rgb\n"
            "print(decode_rgb(open(sys.argv[1], 'rb').read())[0].size); logging.getLogger('x').debug('still here')")
    for fmt in ("text", "json"):
        done = subprocess.run([sys.executable, "-c", code, str(tmp_path / "a.jpg"), fmt], capture_output=True, text=True, timeout=120,
                              cwd=Path(__file__).parents[1])
        assert done.returncode == 0 and "(200, 300)" in done.stdout and "still here" in done.stderr
        assert_clean(done.stdout + done.stderr)


# Photos and answers stay the same

@pytest.mark.parametrize("fmt", ["JPEG", "MPO", "PNG", "WEBP"])
def test_the_photo_and_its_metadata_are_not_changed(fmt):
    raw = photo(fmt)
    with everything_logged(TEXT):
        image, _ = image_validation.decode_rgb(raw)
    with Image.open(io.BytesIO(raw)) as plain:
        expected = ImageOps.exif_transpose(plain).convert("RGB")
    assert image.size == (200, 300) and image.tobytes() == expected.tobytes()
    assert image.getexif()[0x010F] == SECRETS["make"], "only the log is cleaned"


def test_the_model_gets_the_same_numbers_with_and_without_the_protection(v1_client):
    predictor, inputs = app.state.model_manager.get_predictor("cotton"), []
    hook = predictor.model.register_forward_pre_hook(lambda _m, args: inputs.append(args[0].clone()))
    answers = []
    protected = logging.getLogRecordFactory()
    try:
        for factory in (protected, logging.LogRecord):
            logging.setLogRecordFactory(factory)
            body = post(v1_client, photo()).json()
            answers.append({k: v for k, v in body.items() if k not in ("prediction_id", "inference_time_ms")})
    finally:
        logging.setLogRecordFactory(protected)
        hook.remove()
    assert answers[0] == answers[1] and torch.equal(*inputs)


def test_the_json_log_stays_valid_json(v1_client):
    with everything_logged(JsonFormatter()) as log:
        post(v1_client, photo())
        logging.getLogger("x").error("a %s", b"raw")
    assert all(json.loads(line) for line in log.getvalue().splitlines())
