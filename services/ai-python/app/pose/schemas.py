"""Kiểu dữ liệu landmark, cũng là JSON schema cho các module khác. Không phụ thuộc MediaPipe."""

import math
from collections.abc import Iterable
from typing import Annotated, Literal, Protocol, Self

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from app.pose.landmarks import LANDMARK_COUNT, LANDMARK_NAMES

Finite = Annotated[float, Field(allow_inf_nan=False)]
Probability = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]
DEFAULT_MIN_CONFIDENCE = 0.5


class RawLandmark(Protocol):
    """Phần cần dùng của landmark MediaPipe."""

    x: float | None
    y: float | None
    z: float | None
    visibility: float | None
    presence: float | None


def _probability(value: float | None) -> float:
    if value is None or not math.isfinite(value):
        return 0.0
    return min(max(float(value), 0.0), 1.0)


class Landmark(BaseModel):
    """Một điểm khớp. Tọa độ không hợp lệ thành null cả ba trục và độ tin cậy bằng 0."""

    model_config = ConfigDict(frozen=True)

    id: Annotated[int, Field(ge=0, lt=LANDMARK_COUNT)]
    name: str
    x: Finite | None
    y: Finite | None
    z: Finite | None
    visibility: Probability
    presence: Probability

    @classmethod
    def from_raw(cls, landmark_id: int, raw: RawLandmark) -> Self:
        name = LANDMARK_NAMES[landmark_id]
        x, y, z = raw.x, raw.y, raw.z
        if (
            x is None
            or y is None
            or z is None
            or not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z))
        ):
            return cls(id=landmark_id, name=name, x=None, y=None, z=None, visibility=0, presence=0)
        return cls(
            id=landmark_id,
            name=name,
            x=x,
            y=y,
            z=z,
            visibility=_probability(raw.visibility),
            presence=_probability(raw.presence),
        )

    @property
    def confidence(self) -> float:
        """Thấp hơn trong hai giá trị: điểm nằm trong khung hình và điểm không bị che."""
        return min(self.visibility, self.presence)

    def is_reliable(self, min_confidence: float = DEFAULT_MIN_CONFIDENCE) -> bool:
        return self.x is not None and self.confidence >= min_confidence


def landmarks_from_raw(raw: Iterable[RawLandmark]) -> tuple[Landmark, ...]:
    return tuple(Landmark.from_raw(i, point) for i, point in enumerate(raw))


class PoseResult(BaseModel):
    """Kết quả của một ảnh hoặc một frame.

    landmarks: x, y chia cho chiều rộng, chiều cao ảnh (có thể ngoài [0, 1] khi điểm ra ngoài
    khung); z là độ sâu tương đối so với hông, cùng thang với x.
    world_landmarks: ước lượng của mô hình, đơn vị mét, gốc ở giữa hông. Đây không phải phép đo
    3D đã hiệu chuẩn.
    """

    model_config = ConfigDict(frozen=True)

    timestamp_ms: Annotated[int, Field(ge=0)]
    image_width: Annotated[int, Field(gt=0)]
    image_height: Annotated[int, Field(gt=0)]
    inference_ms: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    landmarks: tuple[Landmark, ...]
    world_landmarks: tuple[Landmark, ...]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def pose_detected(self) -> bool:
        return len(self.landmarks) > 0

    @computed_field  # type: ignore[prop-decorator]
    @property
    def landmark_count(self) -> int:
        return len(self.landmarks)

    @model_validator(mode="after")
    def _complete(self) -> Self:
        for points in (self.landmarks, self.world_landmarks):
            if points and tuple(p.name for p in points) != LANDMARK_NAMES:
                raise ValueError("landmarks must be empty or all 33 points in MediaPipe order")
        if len(self.landmarks) != len(self.world_landmarks):
            raise ValueError("landmarks and world_landmarks must be detected together")
        return self


class PoseRecording(BaseModel):
    """Chuỗi landmark của một video hoặc một lần quay webcam."""

    schema_version: Literal[1]
    source: str
    model: str
    source_fps: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None
    frames: tuple[PoseResult, ...]
