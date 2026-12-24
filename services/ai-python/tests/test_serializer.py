import json
import math
from pathlib import Path

import pytest

from app.pose.landmarks import LANDMARK_NAMES
from app.pose.metrics import FpsMeter, RunStats
from app.pose.serializer import RecordingWriter, load_recording, save_frame, to_json
from tests.pose_data import pose_result, raw


def reject_constant(name: str) -> None:
    raise AssertionError(f"JSON chứa {name}")


def test_frame_json_format() -> None:
    result = pose_result(raw(x=float("nan")), raw(z=float("-inf")), raw(x=1 / 3), timestamp_ms=40)
    body = json.loads(to_json(result), parse_constant=reject_constant)
    assert (body["timestamp_ms"], body["pose_detected"], body["landmark_count"]) == (40, True, 33)
    assert [(p["id"], p["name"]) for p in body["landmarks"]] == list(enumerate(LANDMARK_NAMES))
    assert body["landmarks"][0]["x"] is None
    assert body["landmarks"][2] == {
        "id": 2, "name": "left_eye", "x": 0.333333, "y": 0.5, "z": 0.0,
        "visibility": 0.9, "presence": 0.8,
    }  # fmt: skip


def test_no_pose_has_empty_landmarks() -> None:
    body = json.loads(to_json(pose_result(detected=False)))
    assert (body["pose_detected"], body["landmark_count"], body["landmarks"]) == (False, 0, [])


def test_recording_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "new" / "run.json"
    with RecordingWriter(path, source="tập.mp4", model="lite", source_fps=30) as writer:
        writer.write(pose_result())
        writer.write(pose_result(detected=False, timestamp_ms=33))
    recording = load_recording(path)
    assert (recording.source, recording.model, recording.source_fps) == ("tập.mp4", "lite", 30)
    assert [f.pose_detected for f in recording.frames] == [True, False]
    assert recording.frames[0].landmarks == pose_result().landmarks


@pytest.mark.parametrize("frames", [0, 1])
def test_recording_is_valid_after_an_error(tmp_path: Path, frames: int) -> None:
    path = tmp_path / "run.json"
    with (
        pytest.raises(RuntimeError),
        RecordingWriter(path, source="camera 0", model="lite", source_fps=None) as writer,
    ):
        for _ in range(frames):
            writer.write(pose_result())
        raise RuntimeError
    assert len(load_recording(path).frames) == frames


def test_save_frame(tmp_path: Path) -> None:
    path = save_frame(pose_result(), tmp_path / "frames", 7)
    assert path.name == "frame_000007.json"
    assert json.loads(path.read_text())["landmark_count"] == 33


def test_speed_metrics() -> None:
    meter = FpsMeter(window=3)
    assert meter.tick(0) == 0
    assert [meter.tick(t) for t in (0.1, 0.2, 0.3)] == pytest.approx([10, 10, 10])

    stats = RunStats()
    assert stats.summary(0)["inference_fps"] is None
    for detected in (True, True, False, True):
        stats.add(pose_result(detected=detected))
    summary = stats.summary(wall_s=2)
    assert summary["inference_fps"] == 200
    assert summary["end_to_end_fps"] == 2
    assert summary["missed_ratio"] == 0.25
    assert len(stats.inference_ms) == 3, "frame đầu là khởi động"
    assert all(math.isfinite(v) for v in summary.values() if v is not None)
