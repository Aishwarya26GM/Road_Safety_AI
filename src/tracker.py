# src/tracker.py
"""
Simple centroid tracker. It receives multi_*.json and assigns stable IDs to object bbox detections.
Outputs a new json with tracker IDs added to objects.
"""
import json, argparse, os
import numpy as np
from scipy.spatial.distance import cdist

def load_json(p):
    return json.load(open(p))

def save_json(d,p):
    json.dump(d, open(p, "w"), indent=2)

class CentroidTracker:
    def __init__(self, max_lost=5):
        self.next_id=0
        self.tracks={}  # id -> centroid
        self.lost = {}
        self.max_lost=max_lost

    def update(self, detections):  # detections: list of (cx,cy)
        if len(self.tracks)==0:
            for d in detections:
                self.tracks[self.next_id]=d
                self.lost[self.next_id]=0
                self.next_id+=1
            return {i:-1 for i in range(len(detections))}  # temp (no mapping)
        # compute distance matrix
        ids=list(self.tracks.keys())
        tr = np.array([self.tracks[i] for i in ids])
        det = np.array(detections)
        if det.size==0:
            # all tracks lost
            for i in ids:
                self.lost[i]+=1
            return {}
        D = cdist(tr, det)
        rows = D.min(axis=1).argsort()
        cols = D.argmin(axis=1)[rows]
        assigned = {}
        used_cols=set()
        for r,c in zip(rows, cols):
            if c in used_cols: continue
            tid = ids[r]
            self.tracks[tid]=tuple(det[c])
            self.lost[tid]=0
            assigned[c]=tid
            used_cols.add(c)
        # new detections
        for i in range(len(detections)):
            if i not in assigned:
                self.tracks[self.next_id]=tuple(detections[i])
                self.lost[self.next_id]=0
                assigned[i]=self.next_id
                self.next_id+=1
        # expire lost
        for tid in list(self.tracks.keys()):
            if self.lost[tid] > self.max_lost:
                del self.tracks[tid]
                del self.lost[tid]
            else:
                if tid not in assigned.values():
                    self.lost[tid]+=1
        return assigned

def track_json(in_json, out_json):
    data = load_json(in_json)
    tracker = CentroidTracker()
    out = {}
    for fname,entry in data.items():
        objects = entry.get("objects", [])
        detections=[]
        for o in objects:
            bbox=o.get("bbox",[0,0,0,0])
            x1,y1,x2,y2 = bbox
            cx = int((x1+x2)/2)
            cy = int((y1+y2)/2)
            detections.append((cx,cy))
        mapping = tracker.update(detections)
        # add ids
        for idx,o in enumerate(objects):
            oid = mapping.get(idx, -1)
            o["track_id"] = int(oid) if oid is not None else -1
        out[fname]=entry
    save_json(out, out_json)
    print("Tracked json saved:", out_json)

if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--in_json", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    track_json(args.in_json, args.out)
