import pytest


@pytest.fixture(autouse=True)
def _own_storage(tmp_path, monkeypatch):
    """No test may touch real storage, use real keys or reach the internet."""
    monkeypatch.setenv("SMART_CROP_ML_STORAGE", str(tmp_path / "storage"))
    for name in ("HF_TOKEN", "MLFLOW_TRACKING_URI", "AWS_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test-secret")
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
