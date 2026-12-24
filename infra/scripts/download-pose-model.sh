#!/usr/bin/env bash
# Tải MediaPipe Pose Landmarker (lite) từ nguồn chính thức của Google.
# License: Apache-2.0 (theo model card của MediaPipe). File .task không được commit.
set -euo pipefail

URL="https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"
SHA256="59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a"
DEST="$(cd "$(dirname "$0")/../.." && pwd)/services/ai-python/models/pose_landmarker_lite.task"

if [ ! -f "$DEST" ]; then
  mkdir -p "$(dirname "$DEST")"
  curl -fsSL "$URL" -o "$DEST.part"
  mv "$DEST.part" "$DEST"
fi
echo "$SHA256  $DEST" | sha256sum -c -
