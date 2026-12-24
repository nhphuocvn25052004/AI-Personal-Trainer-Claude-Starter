"""Nhận diện tư thế trực tiếp từ webcam.

python scripts/webcam_demo.py --camera 0 --model lite
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.pose.cli import add_common_arguments, run_demo  # noqa: E402
from app.pose.sources import FrameSource  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Pose Landmarker trên webcam")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    add_common_arguments(parser)
    args = parser.parse_args()
    return run_demo(
        args, lambda: FrameSource.from_camera(args.camera, args.width, args.height), display=True
    )


if __name__ == "__main__":
    sys.exit(main())
