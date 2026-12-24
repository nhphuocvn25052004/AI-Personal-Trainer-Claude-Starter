"""Tải model Pose Landmarker từ nguồn chính thức và kiểm tra checksum. Chỉ cần Python 3.11+.

python scripts/download_pose_model.py            # lite
python scripts/download_pose_model.py lite full  # hoặc: all
"""

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.core.config import MODEL_SPECS, MODEL_TYPES, ModelSpec, ModelType, model_path  # noqa: E402

TIMEOUT_S = 60


def matches(path: Path, spec: ModelSpec) -> bool:
    if not path.is_file() or path.stat().st_size != spec.size:
        return False
    return hashlib.sha256(path.read_bytes()).hexdigest() == spec.sha256


def download(model_type: ModelType) -> Path:
    """Trả về đường dẫn model hợp lệ; file cũ chỉ bị thay khi bản mới đã khớp checksum."""
    spec, path = MODEL_SPECS[model_type], model_path(model_type)
    if matches(path, spec):
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".part")
    try:
        with urllib.request.urlopen(spec.url, timeout=TIMEOUT_S) as response:
            # Không đọc quá kích thước đã biết, kể cả khi máy chủ trả về nội dung khác.
            partial.write_bytes(response.read(spec.size + 1))
        if not matches(partial, spec):
            raise ValueError(f"checksum mismatch for {spec.url}")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)
    return path


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("models", nargs="*", choices=[*MODEL_TYPES, "all"], default=["lite"])
    chosen = parser.parse_args().models
    for model_type in MODEL_TYPES if "all" in chosen else chosen:
        try:
            print(f"{model_type}: {download(model_type)}")
        except (OSError, ValueError) as error:
            print(f"{model_type}: {error}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
