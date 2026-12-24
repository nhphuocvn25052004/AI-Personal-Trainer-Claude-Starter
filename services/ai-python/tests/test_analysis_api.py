"""Endpoint phân tích với MediaPipe và file video thật."""

import tempfile
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from jsonschema import validate

from app import main
from app.pipeline.squat import analyze
from app.schemas import build_result
from tests.skeleton import side_view, squat_angles
from tests.test_contract import assert_error, load, resolved

client = TestClient(main.app)
needs_model = pytest.mark.skipif(not main.MODEL_PATH.exists(), reason="Chưa tải model")


def video_bytes(tmp_path: Path, frames: int, fps: float) -> bytes:
    path = tmp_path / "v.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter.fourcc(*"MJPG"), fps, (64, 48))
    for _ in range(frames):
        writer.write(np.zeros((48, 64, 3), dtype=np.uint8))
    writer.release()
    return path.read_bytes()


def post(content: bytes, exercise: str = "squat") -> Any:
    return client.post("/v1/analyses", data={"exercise": exercise}, files={"video": content})


@pytest.mark.model
@needs_model
def test_video_without_person(tmp_path: Path) -> None:
    response = post(video_bytes(tmp_path, 30, 15))
    assert response.status_code == 200
    body = response.json()
    validate(body, resolved(load("ai-service.yaml"), "AnalysisResult"))
    assert (body["status"], body["reason"], body["rep_count"]) == (
        "insufficient_data",
        "no_person",
        0,
    )


@pytest.mark.model
@needs_model
def test_rejected_videos(tmp_path: Path) -> None:
    before = set(Path(tempfile.gettempdir()).glob("*.video"))
    assert_error(post(b"not a video"), 422, "invalid_video")
    assert_error(post(video_bytes(tmp_path, 70, 1)), 422, "video_too_long")
    assert set(Path(tempfile.gettempdir()).glob("*.video")) == before, "file tạm phải được xóa"


def test_invalid_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_error(post(b"x", exercise="push-up"), 422, "invalid_request")
    monkeypatch.setattr(main, "MAX_VIDEO_BYTES", 3)
    assert_error(post(b"1234"), 413, "video_too_large")


def test_missing_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "MODEL_PATH", Path("/missing.task"))
    assert_error(post(b"x"), 503, "model_unavailable")


def test_busy(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    model = tmp_path / "model.task"
    model.touch()
    monkeypatch.setattr(main, "MODEL_PATH", model)
    monkeypatch.setattr(main, "BUSY_WAIT_S", 0.01)
    with main._slot:
        assert_error(post(b"x"), 503, "busy")


def test_completed_result_matches_contract() -> None:
    poses = side_view(squat_angles(3))
    result = build_result(poses, analyze(poses)).model_dump(mode="json")
    assert result["rep_count"] == 3
    validate(result, resolved(load("ai-service.yaml"), "AnalysisResult"))
