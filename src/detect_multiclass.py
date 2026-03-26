# src/detect_multiclass.py
import os, json, argparse, sys, time
import cv2
import numpy as np
from tqdm import tqdm
from src.lane_and_shoulder import detect_lane_markings, detect_shoulder_issues
from src.utils import ensure_dir

# NOTE: ultralytics import is inside a try/except so the script can show a friendly error.
try:
    from ultralytics import YOLO
except Exception as e:
    YOLO = None
    print("WARNING: ultralytics not available. Install with: pip install ultralytics", file=sys.stderr)

# Target max width for inference (keeps aspect ratio)
TARGET_WIDTH = 1280

def choose_device():
    # Let ultralytics pick the best device but print status
    try:
        import torch
        mps = getattr(torch.backends, "mps", None)
        if mps is not None and torch.backends.mps.is_available() and torch.backends.mps.is_built():
            return "mps"
    except Exception:
        pass
    return "cpu"

def load_model(path, device=None):
    if YOLO is None:
        raise RuntimeError("Ultralytics YOLO is not installed. Run: pip install ultralytics")
    if not os.path.exists(path):
        print(f"Model {path} not found. Attempting to use 'yolov8n.pt' (will download if needed).")
        path = "yolov8n.pt"
    print(f"[MODEL] Loading model: {path} (device={device})")
    model = YOLO(path)
    try:
        if device and device != "cpu":
            model.to(device)
    except Exception:
        # some ultralytics versions manage device automatically
        pass
    return model

def resize_keep_aspect(img, target_w=TARGET_WIDTH):
    h, w = img.shape[:2]
    if w <= target_w:
        return img, w, h
    new_w = target_w
    new_h = int(h * (new_w / w))
    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    return resized, new_w, new_h

def safe_result_to_boxes(res):
    # Ultralyics results: res.boxes, res.masks (optional)
    boxes = []
    masks = []
    try:
        for b in getattr(res, "boxes", []):
            try:
                xyxy = b.xyxy[0].tolist() if hasattr(b, "xyxy") else None
                cls = int(b.cls[0]) if hasattr(b, "cls") else None
                conf = float(b.conf[0]) if hasattr(b, "conf") else None
                boxes.append({"xyxy": xyxy, "cls": cls, "conf": conf})
            except Exception:
                continue
    except Exception:
        pass

    try:
        m = getattr(res, "masks", None)
        if m is not None and hasattr(m, "data"):
            for md in m.data:
                try:
                    masks.append(md.cpu().numpy())
                except Exception:
                    continue
    except Exception:
        pass

    return boxes, masks

def process_frames(frames_folder, out_json, overlay_out, obj_model_path, seg_model_path, conf=0.25):
    ensure_dir(overlay_out)
    ensure_dir(os.path.dirname(out_json) or ".")
    device = choose_device()
    # Load detection model
    model = None
    seg_model = None
    if YOLO is None:
        raise RuntimeError("Ultralytics YOLO not installed. Run: pip install ultralytics")
    model = load_model(obj_model_path, device=device)
    # try loading seg model if provided and exists
    if seg_model_path:
        try:
            seg_model = load_model(seg_model_path, device=device)
        except Exception as e:
            print("Seg model not loaded:", e)

    results = {}
    files = sorted([f for f in os.listdir(frames_folder) if f.lower().endswith(('.jpg','.png'))])
    if not files:
        print("No frames found in", frames_folder)
        return results

    start_time = time.time()
    for fn in tqdm(files, desc="Detecting", unit="frame"):
        path = os.path.join(frames_folder, fn)
        try:
            frame = cv2.imread(path)
            if frame is None:
                print("Warning: cannot read frame", path)
                continue

            # Resize for faster inference (maintain aspect ratio)
            small, sw, sh = resize_keep_aspect(frame, TARGET_WIDTH)
            entry = {"objects": [], "pavement": {}, "lane": {}, "shoulder": {}}

            # YOLO detection on resized frame using numpy array input (fast)
            try:
                res = model(small, conf=conf)[0]  # returns a Results object
            except Exception as e:
                print(f"Model inference error on {fn}: {e}")
                # try once more with path fallback
                try:
                    res = model(path, conf=conf)[0]
                except Exception as e2:
                    print(f"Second attempt failed on {fn}: {e2}")
                    continue

            boxes, masks = safe_result_to_boxes(res)

            # Convert boxes back to original image coordinates
            scale_x = frame.shape[1] / sw
            scale_y = frame.shape[0] / sh
            for b in boxes:
                if b["xyxy"] is None:
                    continue
                x1, y1, x2, y2 = b["xyxy"]
                x1 = int(x1 * scale_x); y1 = int(y1 * scale_y)
                x2 = int(x2 * scale_x); y2 = int(y2 * scale_y)
                cls_id = int(b["cls"]) if b["cls"] is not None else -1
                label = model.names.get(cls_id, str(cls_id)).lower() if hasattr(model, "names") else str(cls_id)
                conf_v = round(float(b["conf"] or 0), 3)
                entry["objects"].append({"label": label, "conf": conf_v, "bbox": [x1,y1,x2,y2]})
                # draw bbox on overlay (original frame)
                cv2.rectangle(frame, (x1,y1), (x2,y2), (0,255,0), 2)
                cv2.putText(frame, f"{label} {conf_v:.2f}", (x1, max(10,y1-6)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,255,0), 1)

            # Process segmentation masks (if seg model loaded OR masks from detection)
            mask_total = 0
            mask_count = 0
            # if seg_model present, use it; else use masks detected by object model
            use_masks = masks
            if seg_model is not None:
                try:
                    seg_res = seg_model(small, conf=conf)[0]
                    _, seg_masks = safe_result_to_boxes(seg_res)
                    use_masks = seg_masks or use_masks
                except Exception as e:
                    print("Segmentation inference failed on", fn, ":", e)

            if use_masks:
                for m in use_masks:
                    try:
                        # m is a 2D array relative to the resized frame shape (sh, sw)
                        if m.shape[0] != sh or m.shape[1] != sw:
                            # try to resize to small dims
                            m = cv2.resize(m, (sw, sh), interpolation=cv2.INTER_NEAREST)
                        mask_resized = (m > 0.5).astype("uint8") * 255
                        # scale mask back to original full-size frame
                        mask_full = cv2.resize(mask_resized, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_NEAREST)
                        area = int((mask_full > 127).sum())
                        if area > 0:
                            mask_total += area
                            mask_count += 1
                            color_mask = np.zeros_like(frame)
                            color_mask[:,:,2] = mask_full
                            frame = cv2.addWeighted(frame, 0.7, color_mask, 0.3, 0)
                    except Exception as e:
                        continue

            entry["pavement"]["mask_count"] = int(mask_count)
            entry["pavement"]["total_mask_area"] = int(mask_total)

            # lane & shoulder heuristics on original frame (better accuracy)
            try:
                lane = detect_lane_markings(frame)
                sh = detect_shoulder_issues(frame)
                entry["lane"] = {"line_count": lane.get("line_count", 0), "faded_score": lane.get("faded_score", 0)}
                entry["shoulder"] = {"shoulder_present": sh.get("shoulder_present", False),
                                     "erosion_score": sh.get("erosion_score", 0),
                                     "left": sh.get("left", False), "right": sh.get("right", False)}
            except Exception as e:
                entry["lane"] = {"line_count": 0, "faded_score": 0}
                entry["shoulder"] = {"shoulder_present": False, "erosion_score": 0, "left": False, "right": False}
                print("Lane/shoulder error on", fn, ":", e)

            # save overlay image
            overlay_path = os.path.join(overlay_out, fn.replace(".jpg","_ov.jpg"))
            cv2.imwrite(overlay_path, frame)
            results[fn] = entry

        except Exception as err:
            print("Unhandled error processing", fn, ":", err)
            continue

    elapsed = time.time() - start_time
    print(f"[DETECT] Processed {len(results)} frames in {elapsed:.1f}s ({(len(results)/max(elapsed,1)):.2f} fps)")
    json.dump(results, open(out_json, "w"), indent=2)
    print("Saved:", out_json)
    return results

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", required=True)
    parser.add_argument("--out", default="results/multi.json")
    parser.add_argument("--overlays", default="frames/overlays")
    parser.add_argument("--obj_model", default="best.pt")
    parser.add_argument("--seg_model", default="")
    parser.add_argument("--conf", type=float, default=0.25)
    args = parser.parse_args()
    process_frames(args.frames, args.out, args.overlays, args.obj_model, args.seg_model, args.conf)
