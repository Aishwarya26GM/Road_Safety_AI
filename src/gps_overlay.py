# src/gps_overlay.py
import sys, json, cv2

def overlay_gps(video_in, gps_json, video_out):
    with open(gps_json, 'r') as f:
        gps = json.load(f)  # list of {frame_idx, lat, lon, time}
    cap = cv2.VideoCapture(video_in)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(video_out, fourcc, fps, (w,h))
    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        # find nearest gps
        entry = min(gps, key=lambda x: abs(x['frame_idx']-frame_idx)) if gps else None
        if entry:
            text = f"GPS: {entry['lat']:.6f}, {entry['lon']:.6f}  Time: {entry.get('time','')}"
            cv2.putText(frame, text, (20, h-40), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)
        out.write(frame)
        frame_idx+=1
    out.release()
    cap.release()
    print("Saved GPS-overlay video:", video_out)

if __name__=="__main__":
    if len(sys.argv)<4:
        print("Usage: python src/gps_overlay.py input.mp4 gps.json output.mp4")
        sys.exit(1)
    overlay_gps(sys.argv[1], sys.argv[2], sys.argv[3])
