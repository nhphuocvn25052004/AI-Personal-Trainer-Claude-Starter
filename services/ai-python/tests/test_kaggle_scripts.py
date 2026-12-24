"""Script kiểm tra dataset và so sánh model, với video tổng hợp thay cho video người thật."""

import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

from app.pose.detector import PoseDetector
from app.pose.serializer import RecordingWriter, load_recording
from scripts import audit_kaggle_dataset as audit
from scripts import test_pose_on_kaggle as kaggle
from tests.pose_data import pose_result, raw


def write_video(path: Path, frames: int = 12) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter.fourcc(*"mp4v"), 10.0, (64, 48))
    for i in range(frames):
        writer.write(np.full((48, 64, 3), 40 + i, dtype=np.uint8))
    writer.release()


def entry(path: str, sha: str, status: str = "ok") -> dict[str, Any]:
    return {"path": path, "exercise": path.split("/")[0], "sha256": sha, "status": status}


def test_selection_is_spread_and_skips_broken_and_duplicate_files() -> None:
    videos = [entry(f"squat/{i}.mp4", str(i)) for i in range(9)]
    videos += [entry("squat/copy.mp4", "0"), entry("squat/bad.mp4", "x", "unreadable")]
    videos += [entry("plank/1.mp4", "p")]
    chosen = [v["path"] for v in kaggle.select_videos(videos, ["squat", "plank"], 3)]
    assert chosen == ["squat/1.mp4", "squat/4.mp4", "squat/7.mp4", "plank/1.mp4"]


def test_same_stem_with_another_extension_gets_its_own_output(tmp_path: Path) -> None:
    first = kaggle.output_paths(tmp_path, "squat/a.mp4", "lite")
    second = kaggle.output_paths(tmp_path, "squat/a.MOV", "lite")
    assert not set(first) & set(second)


def test_comparison_weights_by_frame_and_drops_partly_failed_videos() -> None:
    def run(video: str, model: str, frames: int, detected: int, **extra: Any) -> kaggle.RunResult:
        return kaggle.RunResult(
            video,
            "squat",
            model,
            frames=frames,
            detected_frames=detected,
            valid_landmark_rate=0.5,
            inference_ms_mean=10,
            processing_s=1,
            **extra,
        )

    rows = kaggle.compare(
        [
            run("a", "lite", 100, 100),
            run("b", "lite", 300, 0),
            run("c", "lite", 50, 50),
            run("a", "full", 100, 100),
            run("b", "full", 300, 300),
            run("c", "full", 5, 5, status="failed"),
            run("hard", "lite", 900, 0, sample="extra"),
            run("hard", "full", 900, 0, sample="extra"),
        ]
    )
    overall = {r["model"]: r for r in rows if r["exercise"] == "ALL"}
    assert overall["lite"]["frames"] == overall["full"]["frames"] == 400
    assert overall["lite"]["detection_rate"] == 0.25
    assert overall["lite"]["inference_fps"] == 100
    assert [r["frames"] for r in rows if r["exercise"] == "EXTRA"] == [900, 900]


def test_gap_between_identical_recordings_is_zero(tmp_path: Path) -> None:
    # Vai và hông phải cách nhau, vì chiều dài thân là thước đo.
    points = [raw(y=0.2 if i < 23 else 0.8) for i in range(33)]
    path = tmp_path / "a.json"
    with RecordingWriter(path, source="a", model="lite", source_fps=30) as writer:
        writer.write(pose_result(*points))
    assert kaggle.model_gap(path, path) == 0


@pytest.mark.parametrize(
    ("person", "sampled", "reliable", "level"),
    [(0, 0, 0, "unknown"), (0, 8, 0, "none"), (3, 8, 0.9, "partial"), (8, 8, 0.9, "clear")],
)
def test_person_level(person: int, sampled: int, reliable: float, level: str) -> None:
    assert audit.person_level(person, sampled, reliable) == level


@pytest.mark.model
def test_audit_reads_real_properties_and_reports_broken_files(tmp_path: Path) -> None:
    write_video(tmp_path / "squat" / "ok.mp4")
    (tmp_path / "squat" / "broken.MOV").write_bytes(b"not a video")
    (tmp_path / "squat" / "notes.txt").write_text("x")
    paths = audit.find_videos(tmp_path)
    with PoseDetector("lite") as detector:
        broken, good = (audit.inspect(p, tmp_path, detector) for p in paths)
    assert (broken.status, broken.container) == ("unreadable", "mov")
    assert (good.status, good.exercise, good.decoded_frames) == ("ok", "squat", 12)
    assert (good.width, good.height, good.fps, good.duration_s) == (64, 48, 10, 1.2)
    assert good.person == "none"
    assert json.dumps(audit.summarize([broken, good]), allow_nan=False)


@pytest.mark.model
def test_processing_writes_every_output_and_reports_failure(tmp_path: Path) -> None:
    write_video(tmp_path / "in" / "squat" / "ok.mp4")
    out = tmp_path / "out"
    run = kaggle.process(tmp_path / "in", entry("squat/ok.mp4", "1"), "lite", out)
    assert (run.status, run.frames, run.detection_rate) == ("ok", 12, 0)
    json_path, csv_path, video_path = kaggle.output_paths(out, "squat/ok.mp4", "lite")
    assert len(load_recording(json_path).frames) == 12
    assert csv_path.read_text().startswith("frame,timestamp_ms,landmark_id")
    assert cv2.VideoCapture(str(video_path)).get(cv2.CAP_PROP_FRAME_COUNT) == 12

    failed = kaggle.process(tmp_path / "in", entry("squat/none.mp4", "2"), "lite", out)
    assert failed.status == "failed" and "not found" in failed.error
