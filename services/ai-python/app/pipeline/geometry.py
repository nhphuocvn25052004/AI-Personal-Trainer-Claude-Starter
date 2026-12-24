"""Hàm hình học thuần trên keypoints; NaN (khớp thiếu) được truyền qua kết quả."""

import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import savgol_filter

from app.pipeline.pose import FloatArray


def joint_angle(a: FloatArray, joint: FloatArray, b: FloatArray) -> FloatArray:
    """Góc a-joint-b theo độ, trong khoảng [0, 180]."""
    u, v = a - joint, b - joint
    cross = u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
    dot = (u * v).sum(axis=-1)
    result: FloatArray = np.degrees(np.abs(np.arctan2(cross, dot)))
    return result


def lean_from_vertical(bottom: FloatArray, top: FloatArray) -> FloatArray:
    """Góc giữa đoạn bottom→top và phương thẳng đứng; 0 là thẳng đứng."""
    d = top - bottom
    result: FloatArray = np.degrees(np.arctan2(np.abs(d[..., 0]), -d[..., 1]))
    return result


def fill_gaps(times: FloatArray, values: FloatArray, max_gap_s: float) -> FloatArray:
    """Nội suy các khoảng thiếu ngắn; khoảng dài hơn max_gap_s giữ nguyên NaN."""
    valid = np.flatnonzero(~np.isnan(values))
    if len(valid) < 2:
        return values
    filled: FloatArray = values.copy()
    for left, right in zip(valid[:-1], valid[1:], strict=True):
        if right - left > 1 and times[right] - times[left] <= max_gap_s:
            inside = slice(left + 1, right)
            filled[inside] = np.interp(times[inside], times[[left, right]], values[[left, right]])
    return filled


def smooth(values: FloatArray) -> FloatArray:
    """Lọc median bỏ điểm nhảy, rồi Savitzky-Golay giữ biên độ đáy; xử lý từng đoạn liên tục."""
    result: FloatArray = values.copy()
    valid = ~np.isnan(values)
    edges = np.flatnonzero(np.diff(np.concatenate(([False], valid, [False])).astype(int)))
    for start, end in zip(edges[::2], edges[1::2], strict=True):
        if end - start >= 5:
            segment = median_filter(values[start:end], size=3, mode="nearest")
            result[start:end] = savgol_filter(segment, window_length=5, polyorder=2)
    return result
