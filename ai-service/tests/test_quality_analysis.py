"""ml/evaluation/analyse_quality_check.py must measure exactly what the service measures, or its numbers mean nothing."""

import numpy as np
import pytest
import synthetic
import test_staging_trial  # noqa: F401  puts ml/evaluation on the path
from PIL import Image

import analyse_quality_check as analysis
from app.services.quality import quality_warnings


def photo(size=(640, 480), seed=0):
    small = np.random.default_rng(seed).integers(40, 215, (size[1] // 4, size[0] // 4, 3), dtype=np.uint8)
    return Image.fromarray(small).resize(size, Image.Resampling.BILINEAR)


@pytest.mark.parametrize("picture", [photo(), photo((480, 640)), synthetic.solid_image((5, 5, 5)), synthetic.solid_image((250, 250, 250))])
@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
def test_the_middle_view_is_the_live_check(picture, crop):
    assert analysis.warns(*analysis.views(picture)["middle"], crop) == quality_warnings(picture, crop, analysis.CONFIG)


def test_share_of_the_photo_that_the_check_sees():
    assert analysis.share_seen((4000, 3000)) == analysis.share_seen((3000, 4000)) == pytest.approx(0.574, abs=0.001)


def test_the_live_check_is_blind_outside_the_middle():
    pictures = analysis.defects(photo())
    live = {name: bool(quality_warnings(p, "groundnut", analysis.CONFIG)) for name, p in pictures.items()}
    assert not live["unchanged"] and not live["blur outside the middle only"]
    assert live["blur everywhere"] and live["blur in the middle only"] and live["very dark"]
    assert all(p.size == pictures["unchanged"].size for p in pictures.values())
