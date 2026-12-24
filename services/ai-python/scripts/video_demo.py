"""Nhận diện tư thế trên file video.

python scripts/video_demo.py --input squat.mp4 --model lite --output out.mp4 --json out.json
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.pose.cli import add_common_arguments, run_demo  # noqa: E402
from app.pose.sources import FrameSource  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Pose Landmarker trên file video")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--no-display", action="store_true", help="không mở cửa sổ")
    add_common_arguments(parser)
    args = parser.parse_args()
    return run_demo(args, lambda: FrameSource.from_video(args.input), display=not args.no_display)


if __name__ == "__main__":
    sys.exit(main())
