#!/bin/bash

echo ""
echo "=========================================="
echo " 🚀 Starting Full Road AI Pipeline"
echo "=========================================="
echo ""

# Ensure folders exist
mkdir -p stabilized input_videos frames/base frames/present results

echo "[1/9] Skipping stabilization (videos already stable)"
cp input_videos/base.mp4 stabilized/base.mp4
cp input_videos/present.mp4 stabilized/present.mp4
echo "     ✔ Videos copied"

echo ""
echo "[2/9] Extracting frames…"
PYTHONPATH=. python src/extract_frames.py stabilized/base.mp4 --out frames/base
PYTHONPATH=. python src/extract_frames.py stabilized/present.mp4 --out frames/present
echo "     ✔ Frames extracted"

echo ""
echo "[3/9] Running multi-class YOLO detection…"
PYTHONPATH=. python src/detect_multiclass.py --frames frames/base --out results/base.json --conf 0.25
PYTHONPATH=. python src/detect_multiclass.py --frames frames/present --out results/present.json --conf 0.25
echo "     ✔ Detection completed"

echo ""
echo "[4/9] Comparing base vs present…"
PYTHONPATH=. python src/align_and_compare_multi.py --base results/base.json --present results/present.json --out results/
echo "     ✔ Comparison completed"

echo ""
echo "[5/9] Generating Gemini Summary (if key exists)…"
if [ -z "$GEMINI_API_KEY" ]; then
    echo "     ❗ GEMINI_API_KEY not set — skipping summary"
else
    PYTHONPATH=. python src/gemini_summary.py --summary results/summary.json --out results/llm_summary.json
    echo "     ✔ Gemini summary created"
fi

echo ""
echo "[6/9] Generating final PDF report…"
PYTHONPATH=. python src/make_final_report.py
echo "     ✔ Final report generated"

echo ""
echo "[7/9] Running lane + shoulder audit…"
PYTHONPATH=. python src/lane_and_shoulder.py
echo "     ✔ Road markings audit done"

echo ""
echo "[8/9] Starting dashboard (optional)…"
# Uncomment if you want auto dashboard launch
# streamlit run src/dashboard.py

echo ""
echo "=========================================="
echo " 🎉 Pipeline completed successfully!"
echo "=========================================="
