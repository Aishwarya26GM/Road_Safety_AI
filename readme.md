# 🚀 AI-Based Road Infrastructure Analysis System

This project is an AI-powered system that analyzes road videos to detect infrastructure changes and safety issues by comparing **base (old)** and **present (new)** footage.

---

## 📌 Key Features

* **Video frame extraction**
  Converts input road videos into individual frames for detailed analysis.

* **Multi-class detection using YOLO**
  Detects multiple road elements (vehicles, signs, lanes, etc.) using YOLO object detection.

* **Pavement, lane, sign & shoulder analysis**
  Evaluates road conditions like cracks, lane quality, sign visibility, and shoulder damage.

* **Base vs Present comparison**
  Compares old and new road data to identify deterioration or improvements.

* **AI-generated summary (Gemini API)**
  Uses AI to generate human-readable insights and recommendations from analysis results.

* **Automated PDF report generation**
  Creates a final report with results, comparisons, and visual insights.

* **Optional Streamlit dashboard**
  Provides an interactive UI to visualize frames, detections, and analysis outputs.

---

## ⚙️ Tech Stack

* **Python**
  Core programming language used for building the entire pipeline and automation.

* **YOLO**
  Deep learning model used for real-time object detection of road elements.

* **OpenCV**
  Used for image processing tasks like frame extraction, edge detection, and analysis.

* **Gemini API**
  Generates AI-based summaries and insights from the detected infrastructure data.

* **Streamlit**
  Provides an interactive web dashboard for visualizing results and analysis.

---

## 🗂️ Folder Structure

```
road_ai_project/
│── README.md
│── requirements.txt
│
├── input_videos/
│   ├── base.mp4
│   └── present.mp4
│
├── src/
│   ├── extract_frames.py
│   ├── detect_multiclass.py
│   ├── align_and_compare_multi.py
│   ├── gemini_summary.py
│   ├── make_final_report.py
│   └── dashboard.py
│
├── frames/        # extracted frames
├── results/       # output JSON & reports
└── venv/          # virtual environment (ignored)
```

---

## ▶️ How to Run

```bash
python -m venv venv
pip install -r requirements.txt

python src/extract_frames.py input_videos/base.mp4 --out frames/base
python src/detect_multiclass.py --video base --out results/multi_base.json
python src/align_and_compare_multi.py
python src/make_final_report.py
```

---

## 📊 Output

* JSON analysis
* AI-generated insights
* Final PDF report

---

## 🎯 Use Case

Supports **Road Safety Audits (RSA)** by automatically detecting road issues and safety risks.

---

## 👨‍💻 Author

Aishwarya GM
