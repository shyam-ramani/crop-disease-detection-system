"""MPO camera photos: JPEG files with more pictures behind the first one, usually saved as ".jpg".

Generated files cover every rule. Real camera photos are used only if the local, untracked dataset is present.
"""

import csv
import io
import os
import struct

import numpy as np
import pytest
import synthetic
import torch
from PIL import Image, MpoImagePlugin

from app.core.config import settings
from app.core.errors import ServiceError
from app.utils import image_validation
from app.utils.image_validation import decode_rgb

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_MANIFEST = os.path.join(_REPO, "ml", "experiments", "e7_missing_diseases", "data", "cotton_agml_6hm6pc3y43_manifest.csv")
CROPS = ("cotton", "groundnut")

LEAF = synthetic.textured_image()
RED = synthetic.solid_image((200, 10, 10), (640, 424))


def jpeg(image, **options):
    buf = io.BytesIO()
    image.save(buf, "JPEG", quality=90, **options)
    return buf.getvalue()


def mpo(first, *others, **options):
    buf = io.BytesIO()
    first.save(buf, "MPO", quality=90, save_all=True, append_images=list(others), **options)
    return buf.getvalue()


def with_index(first, count, entries=None, tail=b""):
    """A JPEG with a hand-made list of pictures, which may lie about how many there are and where."""
    entries = [(0x030000, len(first), 0)] + [(0, 100, 100 + i) for i in range(count - 1)] if entries is None else entries
    table = b"".join(struct.pack("<LLLHH", kind, size, offset, 0, 0) for kind, size, offset in entries)
    ifd = b"II\x2a\x00" + struct.pack("<LH", 8, 3)
    ifd += struct.pack("<HHL4s", 0xB000, 7, 4, b"0100")
    ifd += struct.pack("<HHLL", 0xB001, 4, 1, count)
    ifd += struct.pack("<HHLL", 0xB002, 7, len(table), 8 + 2 + 3 * 12 + 4) + struct.pack("<L", 0) + table
    segment = b"MPF\x00" + ifd
    return first[:2] + b"\xff\xe2" + struct.pack(">H", len(segment) + 2) + segment + first[2:] + tail


def refusal(data):
    with pytest.raises(ServiceError) as caught:
        decode_rgb(data)
    return caught.value.status_code, caught.value.error_code


def post(client, data, crop="cotton", name="leaf.jpg", mime="image/jpeg", prefix=""):
    return client.post(f"{prefix}/predict/{crop}", files={"file": (name, data, mime)})


def same(a, b):
    return np.array_equal(np.asarray(a), np.asarray(b))


@pytest.mark.parametrize("others", [[RED], [RED, LEAF], [RED] * 12], ids=["2", "3", "13"])
def test_the_first_picture_is_used_exactly_as_the_plain_jpeg(others):
    image, fmt = decode_rgb(mpo(LEAF, *others))
    assert fmt == "MPO" and image.mode == "RGB"
    assert same(image, decode_rgb(jpeg(LEAF))[0])


def test_a_list_with_a_single_picture_is_a_plain_jpeg():
    image, fmt = decode_rgb(with_index(jpeg(LEAF), 1))
    assert fmt == "JPEG" and same(image, decode_rgb(jpeg(LEAF))[0])


@pytest.mark.parametrize("orientation, size", [(1, (200, 100)), (3, (200, 100)), (6, (100, 200)), (8, (100, 200))])
def test_rotation_is_applied(orientation, size):
    exif = Image.Exif()
    exif[0x0112] = orientation
    leaf = synthetic.textured_image((200, 100))
    image, fmt = decode_rgb(mpo(leaf, RED, exif=exif))
    assert fmt == "MPO" and image.size == size
    assert same(image, decode_rgb(jpeg(leaf, exif=exif))[0])


def test_grey_photos_become_rgb():
    assert decode_rgb(mpo(LEAF.convert("L"), RED))[0].mode == "RGB"


def test_later_pictures_are_never_opened_whatever_the_file_claims(monkeypatch):
    monkeypatch.setattr(MpoImagePlugin.MpoImageFile, "seek", lambda *_: pytest.fail("opened another picture"))
    huge = b"\xff\xd8\xff\xc0" + struct.pack(">HBHHB", 11, 8, 65535, 65535, 1) + b"\x01\x11\x00"  # claims 4,295 MP
    first = jpeg(LEAF)
    expected = decode_rgb(first)[0]
    for data in (
        mpo(LEAF, *[RED] * 200),
        with_index(first, 4000),
        with_index(first, 2, [(0x030000, len(first), 0), (0, len(huge), len(first))], huge),
        with_index(first, 2, [(0x030000, 2**32 - 1, 2**32 - 1), (0, 2**32 - 1, 2**32 - 1)]),
    ):
        image, fmt = decode_rgb(data)
        assert fmt == "MPO" and same(image, expected)


@pytest.mark.parametrize("data", [
    pytest.param(with_index(jpeg(LEAF), 2**32 - 1, []), id="claims-4-billion-pictures"),
    pytest.param(with_index(jpeg(LEAF), 3, [(0x030000, 1, 0)]), id="list-too-short"),
    pytest.param(with_index(jpeg(LEAF), 2, [(0x07000000, 1, 0)] * 2), id="unknown-picture-type"),
], )
@pytest.mark.filterwarnings("ignore:Image appears to be a malformed MPO")
def test_a_broken_picture_list_leaves_a_normal_jpeg(data):
    """The photo itself is intact. The service accepted such files before MPO support too."""
    image, fmt = decode_rgb(data)
    assert fmt == "JPEG" and same(image, decode_rgb(jpeg(LEAF))[0])


def test_damage_in_the_first_picture_is_refused(v1_client):
    whole, first = mpo(LEAF, RED), len(jpeg(LEAF))
    for length in (100, first // 4, first // 2, first - 200):
        assert refusal(whole[:length]) == (400, "INVALID_IMAGE"), length
        response = post(v1_client, whole[:length])
        body = response.json()
        assert (response.status_code, body["success"], body["error_code"]) == (400, False, "INVALID_IMAGE")
        assert "predicted_class" not in body
        assert not any(word in response.text for word in ("Traceback", "PIL", "Users", ".py", "MPO"))


def test_damage_after_the_first_picture_does_not_matter():
    whole = mpo(LEAF, RED, RED)
    assert same(decode_rgb(whole[:-300])[0], decode_rgb(whole)[0])


def test_size_limits_still_apply(v1_client, monkeypatch):
    assert refusal(mpo(LEAF.resize((31, 300)), RED)) == (400, "IMAGE_TOO_SMALL")
    assert refusal(mpo(LEAF.resize((1300, 40)), RED)) == (400, "INVALID_DIMENSIONS")
    monkeypatch.setattr(image_validation.Image, "MAX_IMAGE_PIXELS", 60_000)  # LEAF has 65,536 pixels
    assert refusal(mpo(LEAF, RED)) == (400, "IMAGE_TOO_LARGE")
    monkeypatch.setattr(image_validation.Image, "MAX_IMAGE_PIXELS", 50_000_000)
    data = mpo(LEAF, RED)
    monkeypatch.setattr(settings, "max_upload_bytes", len(data) - 1)
    response = post(v1_client, data)
    assert (response.status_code, response.json()["error_code"]) == (413, "FILE_TOO_LARGE")


def test_the_real_pixel_limit_stops_a_photo_of_56_megapixels():
    assert image_validation.Image.MAX_IMAGE_PIXELS == 50_000_000
    assert refusal(mpo(synthetic.solid_image((9, 90, 9), (8000, 7000)), RED)) == (400, "IMAGE_TOO_LARGE")


@pytest.mark.parametrize("data, name, mime, status, code", [
    pytest.param(mpo(LEAF, RED), "a.jpg", "image/jpeg", 200, None, id="mpo-as-jpg"),
    pytest.param(mpo(LEAF, RED), "a.mpo", "image/mpo", 200, None, id="mpo-as-mpo"),
    pytest.param(mpo(LEAF, RED), "a.txt", "text/plain", 200, None, id="mpo-wrong-name-and-type"),
    pytest.param(synthetic.png(LEAF), "a.jpg", "image/jpeg", 200, None, id="png-named-jpg"),
    pytest.param(jpeg(LEAF), "a.exe", "application/x-msdownload", 200, None, id="jpeg-named-exe"),
    pytest.param(bytes(range(256)) * 8, "a.jpg", "image/jpeg", 400, "INVALID_IMAGE", id="random-named-jpg"),
    pytest.param(synthetic.encode(LEAF, "TIFF"), "a.jpg", "image/jpeg", 415, "UNSUPPORTED_FORMAT", id="tiff-named-jpg"),
    pytest.param(synthetic.encode(LEAF, "GIF"), "a.mpo", "image/mpo", 415, "UNSUPPORTED_FORMAT", id="gif-named-mpo"),
])
def test_only_the_content_decides_not_the_name_or_type(v1_client, data, name, mime, status, code):
    response = post(v1_client, data, name=name, mime=mime)
    assert (response.status_code, response.json().get("error_code")) == (status, code)


def _answer(response):
    assert response.status_code == 200
    return {k: v for k, v in response.json().items() if k not in ("prediction_id", "inference_time_ms")}


@pytest.mark.trained_weights
@pytest.mark.parametrize("prefix", ["", "/v2"], ids=["v1", "v2"])
def test_both_versions_answer_as_for_the_plain_jpeg(trained_client, leaf_bytes, prefix):
    for name in ("cotton", "groundnut", "other_crop"):
        with Image.open(io.BytesIO(leaf_bytes[name])) as im:
            photo = im.convert("RGB")
        for crop in CROPS:
            assert _answer(post(trained_client, mpo(photo, RED), crop, prefix=prefix)) == _answer(
                post(trained_client, jpeg(photo), crop, prefix=prefix)), (name, crop)


@pytest.mark.trained_weights
def test_models_receive_the_same_input(trained_client, leaf_bytes):
    from app.main import app

    with Image.open(io.BytesIO(leaf_bytes["cotton"])) as im:
        photo = im.convert("RGB")
    a, b = decode_rgb(mpo(photo, RED))[0], decode_rgb(jpeg(photo))[0]
    v1, v2 = app.state.model_manager, app.state.reliability_manager
    for transform in (v1.get_predictor("cotton").transform, v1.get_predictor("groundnut").transform,
                      v2.gate_tf, *v2.disease_tfs.values()):
        assert transform(a).shape == (3, 224, 224) and torch.equal(transform(a), transform(b))


def _camera_photos():
    if not os.path.isfile(_MANIFEST):
        return []
    with open(_MANIFEST, encoding="utf-8") as f:
        paths = [os.path.join(_REPO, *r["path"].replace("\\", "/").split("/")) for r in csv.DictReader(f)]
    return [p for p in paths if p.endswith(".jpg") and os.path.isfile(p)][:40:13]  # four photos, to stay quick


@pytest.mark.trained_weights
def test_real_camera_photos(trained_client):
    """Same pixels as the first picture cut out of the file, and an answer from both versions."""
    checked = 0
    for path in _camera_photos():
        with open(path, "rb") as f:
            data = f.read()
        with Image.open(io.BytesIO(data)) as im:
            if im.format != "MPO" or len(data) > settings.max_upload_bytes:
                continue
            size = im.mpinfo[0xB002][0]["Size"]
        image, fmt = decode_rgb(data)
        with Image.open(io.BytesIO(data[:size])) as first:
            assert fmt == "MPO" and same(image, first.convert("RGB"))
        for prefix in ("", "/v2"):
            assert post(trained_client, data, prefix=prefix).status_code == 200
        checked += 1
    if not checked:
        pytest.skip("BLOCKED: the local camera photos (untracked dataset) are not on this computer")
