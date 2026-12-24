"""PoseDetector, nguồn hình và vòng lặp demo.

Test cần người thật dùng ảnh ở POSE_TEST_IMAGE; ảnh người không được commit vào repo.
"""

import hashlib
import io
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

from app.core import config
from app.pose import PoseDetector, PoseModelError, PoseResult
from app.pose.drawing import DrawOptions
from app.pose.landmarks import LANDMARK_NAMES
from app.pose.serializer import load_recording
from app.pose.session import Outputs, handle_key, run
from app.pose.sources import FrameSource, SourceError
from scripts import download_pose_model
from tests.pose_data import pose_result

ROOT = Path(__file__).parents[1]
BLANK = np.zeros((48, 64, 3), dtype=np.uint8)
TEST_IMAGE = os.environ.get("POSE_TEST_IMAGE")


def needs_model(model_type: config.ModelType) -> pytest.MarkDecorator:
    return pytest.mark.skipif(
        not config.model_path(model_type).is_file(), reason=f"chưa tải model {model_type}"
    )


# --- model ---


def test_missing_model_explains_how_to_download(monkeypatch: Any, tmp_path: Path) -> None:
    monkeypatch.setattr(config, "MODELS_DIR", tmp_path)
    with pytest.raises(PoseModelError, match="download_pose_model.py full"):
        PoseDetector("full")


def test_wrong_size_model_is_rejected(monkeypatch: Any, tmp_path: Path) -> None:
    monkeypatch.setattr(config, "MODELS_DIR", tmp_path)
    config.model_path("lite").write_bytes(b"cut off download")
    with pytest.raises(PoseModelError, match="unexpected size"):
        PoseDetector("lite")


@pytest.mark.model
def test_corrupt_model_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "bad.task"
    path.write_bytes(b"not a model")
    with pytest.raises(PoseModelError, match="cannot load"):
        PoseDetector(model_file=path)


def test_download_verifies_content(monkeypatch: Any, tmp_path: Path) -> None:
    content = b"model"
    spec = config.ModelSpec("https://x.test/m", hashlib.sha256(content).hexdigest(), len(content))
    monkeypatch.setattr(config, "MODELS_DIR", tmp_path)
    monkeypatch.setitem(config.MODEL_SPECS, "lite", spec)
    replies = [b"wrong", content]
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_, **__: io.BytesIO(replies.pop(0)))
    with pytest.raises(ValueError, match="checksum"):
        download_pose_model.download("lite")
    assert list(tmp_path.iterdir()) == []

    assert download_pose_model.download("lite").read_bytes() == content
    download_pose_model.download("lite")  # đã hợp lệ nên không tải lại


# --- nhận diện với model thật ---


@pytest.mark.model
@pytest.mark.parametrize(
    "model_type", [pytest.param(m, marks=needs_model(m)) for m in config.MODEL_TYPES]
)
def test_no_person(model_type: config.ModelType) -> None:
    with PoseDetector(model_type) as detector:
        result = detector.detect(BLANK)
    assert not result.pose_detected
    assert (result.landmarks, result.world_landmarks) == ((), ())
    assert (result.image_width, result.image_height) == (64, 48)


@pytest.mark.model
@needs_model("lite")
def test_modes_timestamps_and_close() -> None:
    detector = PoseDetector(running_mode="video")
    used = [detector.detect_video(BLANK, t).timestamp_ms for t in (0, 0, 40, 10)]
    assert used == [0, 1, 40, 41]
    with pytest.raises(RuntimeError, match="running_mode"):
        detector.detect(BLANK)
    for bad in (BLANK[..., 0], BLANK.astype(np.float32), BLANK[:0]):
        with pytest.raises(ValueError, match="uint8 RGB"):
            detector.detect_video(bad, 100)  # type: ignore[arg-type]
    detector.close()
    detector.close()
    with pytest.raises(RuntimeError, match="closed"):
        detector.detect_video(BLANK, 200)


@pytest.mark.model
@needs_model("lite")
@pytest.mark.skipif(TEST_IMAGE is None, reason="đặt POSE_TEST_IMAGE là ảnh toàn thân một người")
def test_person_has_33_landmarks() -> None:
    bgr = cv2.imread(str(TEST_IMAGE))
    assert bgr is not None
    image = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    with PoseDetector() as detector:
        result = detector.detect(np.asarray(image, dtype=np.uint8))
    assert result.pose_detected
    for points in (result.landmarks, result.world_landmarks):
        assert [(p.id, p.name) for p in points] == list(enumerate(LANDMARK_NAMES))
        assert all(p.x is not None for p in points)
    assert sum(p.is_reliable() for p in result.landmarks) > 20
    nose, ankle = result.landmarks[0], result.landmarks[27]
    assert nose.y is not None and ankle.y is not None and nose.y < ankle.y


# --- nguồn hình ---


class FakeCapture:
    def __init__(self, frames: int, opened: bool = True) -> None:
        self.frames, self.opened, self.released = frames, opened, False

    def isOpened(self) -> bool:
        return self.opened

    def get(self, _: int) -> float:
        return 0.0

    def set(self, *_: float) -> bool:
        return True

    def read(self) -> tuple[bool, Any]:
        self.frames -= 1
        return (True, BLANK) if self.frames >= 0 else (False, None)

    def release(self) -> None:
        self.released = True


def test_unreadable_video(tmp_path: Path) -> None:
    with pytest.raises(SourceError, match="not found"):
        FrameSource.from_video(tmp_path / "missing.mp4")
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(b"not a video")
    with pytest.raises(SourceError, match="cannot open"):
        FrameSource.from_video(broken)


def test_unavailable_camera_is_released(monkeypatch: Any) -> None:
    capture = FakeCapture(0, opened=False)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: capture)
    with pytest.raises(SourceError, match="cannot open camera 3"):
        FrameSource.from_camera(3, 640, 480)
    assert capture.released


def test_camera_unplugged_while_running(monkeypatch: Any) -> None:
    capture = FakeCapture(2)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: capture)
    seen: list[int] = []
    with (
        pytest.raises(SourceError, match="stopped sending"),
        FrameSource.from_camera(0, 640, 480) as source,
    ):
        seen.extend(t for t, _ in source)
    assert len(seen) == 2
    assert capture.released


# --- vòng lặp demo ---


class FakeDetector:
    model_type = "lite"

    def __init__(self) -> None:
        self.timestamps: list[int] = []

    def detect_video(self, _: Any, timestamp_ms: int) -> PoseResult:
        self.timestamps.append(timestamp_ms)
        return pose_result(timestamp_ms=timestamp_ms)


@pytest.mark.parametrize(("suffix", "codec"), [(".avi", "MJPG"), (".mp4", "mp4v")])
def test_run_writes_all_outputs(tmp_path: Path, suffix: str, codec: str) -> None:
    video = tmp_path / f"in{suffix}"
    writer = cv2.VideoWriter(str(video), cv2.VideoWriter.fourcc(*codec), 10, (64, 48))
    for _ in range(5):
        writer.write(BLANK)
    writer.release()

    detector: Any = FakeDetector()
    outputs = Outputs(False, tmp_path / "out.mp4", tmp_path / "run.json", tmp_path / "frames")
    with FrameSource.from_video(video) as source:
        summary = run(source, detector, DrawOptions(), outputs)
    assert summary["frames"] == summary["detected_frames"] == 5
    assert detector.timestamps == [0, 100, 200, 300, 400]
    assert len(load_recording(tmp_path / "run.json").frames) == 5
    assert len(list((tmp_path / "frames").iterdir())) == 5
    with FrameSource.from_video(tmp_path / "out.mp4") as written:
        assert len(list(written)) == 5


def test_quit_key_stops_and_closes_window(monkeypatch: Any) -> None:
    keys = [-1, ord("d"), ord("q")]
    closed = []
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: FakeCapture(100))
    monkeypatch.setattr(cv2, "imshow", lambda *_: None)
    monkeypatch.setattr(cv2, "waitKey", lambda _: keys.pop(0))
    monkeypatch.setattr(cv2, "getWindowProperty", lambda *_: 1.0)
    monkeypatch.setattr(cv2, "destroyAllWindows", lambda: closed.append(True))
    detector: Any = FakeDetector()
    options = DrawOptions()
    with FrameSource.from_camera(0, 640, 480) as source:
        assert run(source, detector, options, Outputs())["frames"] == 3
    assert options.debug
    assert closed


def test_keys_toggle_options() -> None:
    options = DrawOptions()
    assert all(handle_key(ord(key), options) for key in "PbLl")
    assert (options.points, options.bones, options.labels) == (False, False, "name")
    assert handle_key(-1, options)
    assert not handle_key(ord("Q"), options)


def test_demo_script_reports_error_without_traceback() -> None:
    script = [sys.executable, "scripts/video_demo.py", "--input", "missing.mp4", "--no-display"]
    done = subprocess.run(script, cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert done.returncode == 1
    assert "error: video file not found: missing.mp4" in done.stderr
    assert "Traceback" not in done.stderr
