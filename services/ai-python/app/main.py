"""HTTP API nội bộ của AI service. Contract: packages/contracts/openapi/ai-service.yaml."""

import os
import shutil
import tempfile
from pathlib import Path
from threading import BoundedSemaphore
from typing import Annotated, Literal

import torch
from fastapi import FastAPI, Form, UploadFile
from pydantic import BaseModel

from app import observability
from app.observability import ServiceError
from app.pipeline import pose, squat
from app.pipeline.video import VideoError, sample_frames
from app.schemas import AnalysisResult, build_result

MAX_VIDEO_BYTES = 50 * 1024 * 1024
BUSY_WAIT_S = 20
MODEL_PATH = Path(
    os.environ.get("POSE_MODEL_PATH")
    or Path(__file__).parents[1] / "models" / "pose_landmarker_lite.task"
)

observability.configure_logging()
app = FastAPI(title="AI Personal Trainer - AI Service")
observability.install(app)

# Pose estimation chiếm trọn CPU, nên xử lý từng video một.
_slot = BoundedSemaphore(1)


class Health(BaseModel):
    status: Literal["ok"]
    device: Literal["cuda", "cpu"]


@app.get("/healthz")
def healthz() -> Health:
    return Health(status="ok", device="cuda" if torch.cuda.is_available() else "cpu")


@app.post("/v1/analyses")
def create_analysis(
    exercise: Annotated[Literal["squat"], Form()], video: UploadFile
) -> AnalysisResult:
    if video.size is not None and video.size > MAX_VIDEO_BYTES:
        raise ServiceError(413, "video_too_large", "video exceeds 50 MiB")
    if not MODEL_PATH.is_file():
        raise ServiceError(503, "model_unavailable", "pose model is not installed")
    if not _slot.acquire(timeout=BUSY_WAIT_S):
        raise ServiceError(503, "busy", "another video is being analyzed")
    try:
        # File tạm bị xóa ngay khi ra khỏi khối with, kể cả khi có lỗi.
        with tempfile.NamedTemporaryFile(suffix=".video") as file:
            shutil.copyfileobj(video.file, file)
            file.flush()
            poses = pose.estimate(sample_frames(Path(file.name)), MODEL_PATH)
    except VideoError as error:
        raise ServiceError(422, error.code, "video cannot be analyzed") from error
    finally:
        _slot.release()
    return build_result(poses, squat.analyze(poses))
