# src/utils.py
import os
def ensure_dir(d):
    if d and not os.path.exists(d):
        os.makedirs(d, exist_ok=True)
