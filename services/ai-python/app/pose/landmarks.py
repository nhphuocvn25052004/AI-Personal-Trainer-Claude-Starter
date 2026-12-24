"""33 landmark của MediaPipe Pose: tên theo ID, nhóm cơ thể và đường nối xương."""

from typing import Literal

LANDMARK_NAMES: tuple[str, ...] = (
    "nose",
    "left_eye_inner",
    "left_eye",
    "left_eye_outer",
    "right_eye_inner",
    "right_eye",
    "right_eye_outer",
    "left_ear",
    "right_ear",
    "mouth_left",
    "mouth_right",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_pinky",
    "right_pinky",
    "left_index",
    "right_index",
    "left_thumb",
    "right_thumb",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
    "left_heel",
    "right_heel",
    "left_foot_index",
    "right_foot_index",
)
LANDMARK_COUNT = len(LANDMARK_NAMES)

BodyPart = Literal["face", "torso", "left_arm", "right_arm", "left_leg", "right_leg"]

# Trái/phải là của người trong ảnh, không phải của người xem.
CONNECTIONS: dict[BodyPart, tuple[tuple[int, int], ...]] = {
    "face": ((0, 1), (1, 2), (2, 3), (3, 7), (0, 4), (4, 5), (5, 6), (6, 8), (9, 10)),
    "torso": ((11, 12), (11, 23), (12, 24), (23, 24)),
    "left_arm": ((11, 13), (13, 15), (15, 17), (15, 19), (15, 21), (17, 19)),
    "right_arm": ((12, 14), (14, 16), (16, 18), (16, 20), (16, 22), (18, 20)),
    "left_leg": ((23, 25), (25, 27), (27, 29), (27, 31), (29, 31)),
    "right_leg": ((24, 26), (26, 28), (28, 30), (28, 32), (30, 32)),
}


def body_part(landmark_id: int) -> BodyPart:
    if landmark_id <= 10:
        return "face"
    if landmark_id in (11, 12, 23, 24):
        return "torso"
    left = landmark_id % 2 == 1
    if landmark_id <= 22:
        return "left_arm" if left else "right_arm"
    return "left_leg" if left else "right_leg"
