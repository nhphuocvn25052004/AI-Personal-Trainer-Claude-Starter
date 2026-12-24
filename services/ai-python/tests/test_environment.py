"""Smoke test môi trường: chạy thao tác thật trên từng thư viện, không chỉ import."""

from pathlib import Path

import cv2
import joblib
import mediapipe as mp
import numpy as np
import pandas as pd
import pytest
import torch
import torchvision
from scipy.signal import find_peaks
from sklearn.linear_model import LogisticRegression

MODEL_PATH = Path(__file__).parents[1] / "models" / "pose_landmarker_lite.task"


def test_opencv_reads_synthetic_video(tmp_path: Path) -> None:
    path = str(tmp_path / "synthetic.avi")
    writer = cv2.VideoWriter(path, cv2.VideoWriter.fourcc(*"MJPG"), 10.0, (64, 48))
    assert writer.isOpened()
    for i in range(10):
        writer.write(np.full((48, 64, 3), i * 20, dtype=np.uint8))
    writer.release()

    capture = cv2.VideoCapture(path)
    frames = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frames.append(frame)
    capture.release()

    assert len(frames) == 10
    assert frames[0].shape == (48, 64, 3)
    assert frames[9].mean() > frames[0].mean()


def test_opencv_rejects_corrupt_video(tmp_path: Path) -> None:
    path = tmp_path / "corrupt.avi"
    path.write_bytes(b"not a video")

    assert not cv2.VideoCapture(str(path)).isOpened()


@pytest.mark.model
def test_pose_landmarker_runs_on_blank_image() -> None:
    if not MODEL_PATH.exists():
        pytest.skip("Chưa có model: chạy infra/scripts/download-pose-model.sh")
    vision = mp.tasks.vision
    options = vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=vision.RunningMode.IMAGE,
    )
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.zeros((256, 256, 3), dtype=np.uint8))

    with vision.PoseLandmarker.create_from_options(options) as landmarker:
        result = landmarker.detect(image)

    assert result.pose_landmarks == []


def test_torch_cpu_inference() -> None:
    model = torchvision.models.mobilenet_v3_small(weights=None).eval()
    with torch.inference_mode():
        output = model(torch.zeros(1, 3, 224, 224))

    assert output.shape == (1, 1000)


@pytest.mark.gpu
@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA không khả dụng")
def test_torch_cuda_matches_cpu() -> None:
    x = torch.arange(16, dtype=torch.float32).reshape(4, 4)
    torch.testing.assert_close((x.cuda() @ x.cuda()).cpu(), x @ x)

    model = torchvision.models.mobilenet_v3_small(weights=None).eval().cuda()
    with torch.inference_mode():
        output = model(torch.zeros(1, 3, 224, 224, device="cuda"))

    assert output.device.type == "cuda"
    assert output.shape == (1, 1000)


def test_scientific_stack(tmp_path: Path) -> None:
    peaks, _ = find_peaks(np.sin(np.linspace(0, 4 * np.pi, 200)))
    assert len(peaks) == 2

    frame = pd.DataFrame({"x": [0.0, 1.0, 2.0, 3.0], "y": [0, 0, 1, 1]})
    model = LogisticRegression().fit(frame[["x"]], frame["y"])
    joblib.dump(model, tmp_path / "model.joblib")
    restored = joblib.load(tmp_path / "model.joblib")
    assert (restored.predict(frame[["x"]]) == model.predict(frame[["x"]])).all()
