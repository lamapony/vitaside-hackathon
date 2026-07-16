"""Consent, validation, and non-diagnostic guarantees for skin photos."""
from __future__ import annotations

from pathlib import Path

from PIL import Image
import pytest

import skin_analysis as skin


def _image(path: Path, size: tuple[int, int] = (256, 256)) -> Path:
    Image.new("RGB", size, color=(138, 92, 76)).save(path, format="PNG")
    return path


def test_skin_analysis_requires_explicit_consent(tmp_path: Path):
    result = skin.analyze_skin_photo(str(_image(tmp_path / "photo.png")))
    assert result["error"] == "user_consent required"
    assert "diagnosis" in result["disclaimer"].lower()


@pytest.mark.parametrize(
    ("content", "reason"),
    [(b"", "empty"), (b"not an image", "valid or supported image")],
)
def test_skin_analysis_rejects_invalid_files(tmp_path: Path, content: bytes, reason: str):
    path = tmp_path / "invalid.bin"
    path.write_bytes(content)
    result = skin.analyze_skin_photo(str(path), user_consent=True)
    assert reason in result["error"]


def test_skin_analysis_rejects_missing_and_out_of_bounds_images(tmp_path: Path):
    missing = skin.analyze_skin_photo(str(tmp_path / "missing.png"), user_consent=True)
    assert missing["error"] == "image not found"

    too_small = skin.analyze_skin_photo(
        str(_image(tmp_path / "small.png", (63, 64))),
        user_consent=True,
    )
    assert "too small" in too_small["error"]

    minimum_size = skin.analyze_skin_photo(
        str(_image(tmp_path / "minimum.png", (64, 64))),
        user_consent=True,
    )
    assert "error" not in minimum_size

    too_large = skin.analyze_skin_photo(
        str(_image(tmp_path / "large.png", (6001, 100))),
        user_consent=True,
    )
    assert "too large" in too_large["error"]


def test_skin_analysis_is_descriptive_local_and_non_diagnostic(tmp_path: Path):
    result = skin.analyze_skin_photo(
        str(_image(tmp_path / "photo.png")),
        user_consent=True,
        use_external=True,
    )

    assert result["image_quality"] == {"ok": True}
    assert result["image_fingerprint"]
    assert result["abcde_observations"]["diameter_px"] == 256
    assert result["observations"]
    assert result["external"]["status"] == "stub"
    assert result["audit"] == {"consent_given": True, "external_requested": True}
    serialized_keys = " ".join(result).lower()
    assert "risk_score" not in serialized_keys
    assert "probability" not in serialized_keys
    assert "diagnosis" not in serialized_keys


def test_skin_validation_enforces_byte_limit_before_decode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    path = tmp_path / "oversized.bin"
    path.write_bytes(b"12345")
    monkeypatch.setattr(skin, "_MAX_FILE_BYTES", 4)
    result = skin._validate_image(path)
    assert result == {"ok": False, "reason": "image exceeds 0 MB limit"}
