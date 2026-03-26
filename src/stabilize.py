# src/stabilize.py
import sys
import cv2
import numpy as np

def stabilize_video(in_path, out_path):
    cap = cv2.VideoCapture(in_path)
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0

    # Read first frame
    ret, prev = cap.read()
    if not ret:
        raise RuntimeError("Cannot read video")

    prev_gray = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
    transforms = []

    for i in range(1, n_frames):
        ret, curr = cap.read()
        if not ret:
            break
        curr_gray = cv2.cvtColor(curr, cv2.COLOR_BGR2GRAY)

        # Feature points
        prev_pts = cv2.goodFeaturesToTrack(prev_gray, maxCorners=200, qualityLevel=0.01, minDistance=30, blockSize=3)
        curr_pts, status, _ = cv2.calcOpticalFlowPyrLK(prev_gray, curr_gray, prev_pts, None)

        # Filter good points
        idx = np.where(status == 1)[0]
        prev_pts = prev_pts[idx]
        curr_pts = curr_pts[idx]

        # Find transform
        m, _ = cv2.estimateAffinePartial2D(prev_pts, curr_pts)
        if m is None:
            m = np.eye(2,3)
        transforms.append(m)
        prev_gray = curr_gray

    # accumulate transforms and apply smoothing
    trajectory = []
    x, y, a = 0,0,0
    for m in transforms:
        dx = m[0,2]
        dy = m[1,2]
        da = np.arctan2(m[1,0], m[0,0])
        x += dx; y += dy; a += da
        trajectory.append((x,y,a))

    # smoothing
    smoothed = []
    radius = 30
    for i in range(len(trajectory)):
        sx, sy, sa = 0,0,0
        count=0
        for j in range(max(0, i-radius), min(len(trajectory), i+radius)):
            tx, ty, ta = trajectory[j]
            sx+=tx; sy+=ty; sa+=ta; count+=1
        smoothed.append((sx/count, sy/count, sa/count))

    # compute new transforms to apply
    new_transforms = []
    prev_x, prev_y, prev_a = 0,0,0
    for i in range(len(transforms)):
        x,y,a = trajectory[i]
        sx,sy,sa = smoothed[i]
        dx = sx - x
        dy = sy - y
        da = sa - a

        m = transforms[i].copy()
        # build rotation+translation matrix
        cos = np.cos(da); sin = np.sin(da)
        M = np.array([[cos, -sin, dx],
                      [sin,  cos, dy]])
        new_transforms.append(M)

    # Write stabilized video
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(out_path, fourcc, fps, (w,h))
    ret, frame = cap.read()
    i=0
    out.write(frame)  # write first frame as-is
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        M = new_transforms[i] if i < len(new_transforms) else np.eye(2,3)
        stabilized = cv2.warpAffine(frame, M, (w,h))
        out.write(stabilized)
        i+=1
    out.release()
    cap.release()
    print("Saved stabilized video:", out_path)

if __name__ == "__main__":
    if len(sys.argv)<3:
        print("Usage: python src/stabilize.py input.mp4 output.mp4")
        sys.exit(1)
    stabilize_video(sys.argv[1], sys.argv[2])
