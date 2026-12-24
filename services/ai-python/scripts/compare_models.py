"""So tốc độ và tỉ lệ nhận diện của các model trên cùng một video, chạy lần lượt.

    python scripts/compare_models.py --input squat.mp4 --models lite full heavy

Không có ground truth nên kết quả không cho biết model nào chính xác hơn.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.core.config import MODEL_TYPES  # noqa: E402
from app.pose.detector import PoseDetector, PoseModelError  # noqa: E402
from app.pose.drawing import DrawOptions  # noqa: E402
from app.pose.session import Outputs, run  # noqa: E402
from app.pose.sources import FrameSource, SourceError  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="So sánh tốc độ các model Pose Landmarker")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--models", nargs="+", choices=MODEL_TYPES, default=MODEL_TYPES)
    parser.add_argument("--max-frames", type=int)
    args = parser.parse_args()
    try:
        for model_type in args.models:
            with (
                FrameSource.from_video(args.input) as source,
                PoseDetector(model_type, "video") as detector,
            ):
                summary = run(source, detector, DrawOptions(), Outputs(False), args.max_frames)
            print(json.dumps({"model": model_type, "video": args.input.name, **summary}))
    except (PoseModelError, SourceError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
