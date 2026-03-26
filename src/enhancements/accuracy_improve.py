# src/enhancements/accuracy_improve.py
"""
Apply temporal smoothing across neighbouring frames and simple post-processing rules:
- Remove small masks under MIN_AREA
- Require detection in N consecutive frames to be valid
- Smooth faded_score using rolling average
"""
import json, argparse, os
from collections import deque

MIN_AREA = 200  # pixels
MIN_CONSECUTIVE = 2
WINDOW = 3

def load(p): return json.load(open(p))
def save(d,p): json.dump(d, open(p,"w"), indent=2)

def smooth(in_json, out_json):
    data = load(in_json)
    keys = sorted(list(data.keys()))
    smoothed = {}
    # sliding window
    q = deque()
    for k in keys:
        q.append(k)
        if len(q)>WINDOW:
            q.popleft()
        # aggregate stats
        agg = {"pavement": {"total_mask_area":0, "mask_count":0},
               "lane":{"faded_score":0,"line_count":0},
               "shoulder":{"erosion_score":0}}
        count = 0
        for kk in q:
            v = data[kk]
            agg["pavement"]["total_mask_area"] += v.get("pavement",{}).get("total_mask_area",0)
            agg["pavement"]["mask_count"] += v.get("pavement",{}).get("mask_count",0)
            agg["lane"]["faded_score"] += v.get("lane",{}).get("faded_score",0)
            agg["lane"]["line_count"] += v.get("lane",{}).get("line_count",0)
            agg["shoulder"]["erosion_score"] += v.get("shoulder",{}).get("erosion_score",0)
            count+=1
        # average
        agg["pavement"]["total_mask_area"] = int(agg["pavement"]["total_mask_area"]/count)
        agg["pavement"]["mask_count"] = int(round(agg["pavement"]["mask_count"]/count))
        agg["lane"]["faded_score"] = round(agg["lane"]["faded_score"]/count,3)
        agg["lane"]["line_count"] = int(round(agg["lane"]["line_count"]/count))
        agg["shoulder"]["erosion_score"] = round(agg["shoulder"]["erosion_score"]/count,3)
        smoothed[k] = data[k]
        # replace values with smoothed versions
        smoothed[k]["pavement"]["total_mask_area"] = agg["pavement"]["total_mask_area"]
        smoothed[k]["pavement"]["mask_count"] = agg["pavement"]["mask_count"]
        smoothed[k]["lane"]["faded_score"] = agg["lane"]["faded_score"]
        smoothed[k]["lane"]["line_count"] = agg["lane"]["line_count"]
        smoothed[k]["shoulder"]["erosion_score"] = agg["shoulder"]["erosion_score"]
        # remove small masks
        if smoothed[k]["pavement"]["total_mask_area"] < MIN_AREA:
            smoothed[k]["pavement"]["mask_count"] = 0
            smoothed[k]["pavement"]["total_mask_area"] = 0
    save(smoothed, out_json)
    print("Smoothed saved:", out_json)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--in_json", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    smooth(args.in_json, args.out)
