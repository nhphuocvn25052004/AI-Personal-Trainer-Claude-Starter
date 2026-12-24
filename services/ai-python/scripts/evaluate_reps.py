"""So số rep do pipeline đếm với nhãn đếm tay trong một manifest CSV.

    python -m scripts.evaluate_reps ../../data/manifests/squat-smoke.csv <thư mục video>

Cột cần có: file, sha256, split, expected_reps (để trống nếu pipeline phải từ chối đánh giá).
"""

import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

from app.main import MODEL_PATH
from app.pipeline import pose, squat
from app.pipeline.video import VideoError, sample_frames


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("videos", type=Path)
    args = parser.parse_args()

    errors: list[int] = []
    refusals = wrong_refusals = missed_refusals = 0
    for row in csv.DictReader(args.manifest.open(encoding="utf-8")):
        path = args.videos / row["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise SystemExit(f"checksum không khớp: {path}")
        outcome: str | None
        started = time.perf_counter()
        try:
            poses = pose.estimate(sample_frames(path), MODEL_PATH)
            analysis = squat.analyze(poses)
            outcome = analysis.reason
            counted = len(analysis.reps)
        except VideoError as error:
            outcome, counted = error.code, 0
        elapsed = round(time.perf_counter() - started, 1)

        should_refuse = row["expected_reps"] == ""
        if outcome is not None:
            refusals += 1
            wrong_refusals += not should_refuse
        elif should_refuse:
            missed_refusals += 1
        else:
            errors.append(counted - int(row["expected_reps"]))
        print(
            json.dumps(
                {
                    **row,
                    "sha256": row["sha256"][:12],
                    "counted": counted,
                    "outcome": outcome,
                    "seconds": elapsed,
                },
                ensure_ascii=False,
            )
        )

    print(
        json.dumps(
            {
                "pipeline": squat.PIPELINE_VERSION,
                "evaluated": len(errors),
                "mae": round(sum(map(abs, errors)) / len(errors), 3) if errors else None,
                "over_count": sum(e for e in errors if e > 0),
                "under_count": -sum(e for e in errors if e < 0),
                "refusals": refusals,
                "wrong_refusals": wrong_refusals,
                "missed_refusals": missed_refusals,
            }
        )
    )


if __name__ == "__main__":
    main()
