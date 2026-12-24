"""Chạy pose estimation một lần cho mỗi video, lưu keypoints và thời gian từng bước."""
import sys, time, json
from pathlib import Path
import numpy as np
import cv2
from app.main import MODEL_PATH
from app.pipeline import pose, squat
from app.pipeline.video import sample_frames
out = Path(sys.argv[1])
for f in sys.argv[2:]:
    p = Path(f)
    c = cv2.VideoCapture(str(p)); w, h, fps = c.get(3), c.get(4), c.get(5); c.release()
    t0 = time.perf_counter(); frames = list(sample_frames(p)); t1 = time.perf_counter()
    poses = pose.estimate(iter(frames), MODEL_PATH); t2 = time.perf_counter()
    r = squat.analyze(poses); t3 = time.perf_counter()
    np.savez(out / f"{p.stem}.npz", times=poses.times, points=poses.points, visibility=poses.visibility)
    if r.reps:
        k = min(range(len(frames)), key=lambda i: abs(poses.times[i] - r.reps[1].bottom_s))
        s = min(range(len(frames)), key=lambda i: abs(poses.times[i] - r.reps[1].start_s))
        for n, i in (("bottom", k), ("start", s)):
            cv2.imwrite(str(out / f"{p.stem}_{n}.png"), cv2.cvtColor(frames[i].rgb, cv2.COLOR_RGB2BGR))
    else:
        i = len(frames)//2
        cv2.imwrite(str(out / f"{p.stem}_mid.png"), cv2.cvtColor(frames[i].rgb, cv2.COLOR_RGB2BGR))
    print(json.dumps(dict(video=p.stem, w=w, h=h, fps=fps, dur=float(poses.times[-1]), frames=len(frames),
      with_pose=int((~np.isnan(poses.points[:,0,0])).sum()), decode_s=t1-t0, pose_s=t2-t1, rules_ms=(t3-t2)*1000, reason=r.reason,
      reps=[{k:(round(v,2) if not isinstance(v,bool) else v) for k,v in vars(x).items()} for x in r.reps])))
