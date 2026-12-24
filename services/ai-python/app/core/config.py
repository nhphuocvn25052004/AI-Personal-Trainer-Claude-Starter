"""Cấu hình model pose. Chỉ dùng thư viện chuẩn để script tải model chạy được khi chưa cài gì."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, get_args

ModelType = Literal["lite", "full", "heavy"]
MODEL_TYPES: tuple[ModelType, ...] = get_args(ModelType)
MODELS_DIR = Path(__file__).parents[2] / "data" / "models"


@dataclass(frozen=True)
class ModelSpec:
    """URL lấy từ trang Pose Landmarker chính thức; license Apache-2.0."""

    url: str
    sha256: str
    size: int


_HUB = "https://huggingface.co/litert-community/MediaPipe-PoseLandmarker"
MODEL_SPECS: dict[ModelType, ModelSpec] = {
    "lite": ModelSpec(
        f"{_HUB}-Lite/resolve/main/pose_landmarker_lite.task",
        "59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a",
        5_777_746,
    ),
    "full": ModelSpec(
        f"{_HUB}-Full/resolve/main/pose_landmarker_full.task",
        "4eaa5eb7a98365221087693fcc286334cf0858e2eb6e15b506aa4a7ecdcec4ad",
        9_398_198,
    ),
    "heavy": ModelSpec(
        f"{_HUB}-Heavy/resolve/main/pose_landmarker_heavy.task",
        "64437af838a65d18e5ba7a0d39b465540069bc8aae8308de3e318aad31fcbc7b",
        30_664_242,
    ),
}


def model_path(model_type: ModelType) -> Path:
    return MODELS_DIR / f"pose_landmarker_{model_type}.task"


def service_model_path() -> Path:
    """Model mà HTTP API dùng; đổi bằng POSE_MODEL_PATH."""
    return Path(os.environ.get("POSE_MODEL_PATH") or model_path("lite"))
