# src/make_final_report.py
import os, json
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from PyPDF2 import PdfReader, PdfWriter

LLM_SUM = "results/compare/llm_summary.json"
COMPARE_SUM = "results/compare/multi_summary.json"
YOLO_PDF = "results/compare/multi_report.pdf"
FINAL_OUT = "results/final_report.pdf"

def ensure_dir(d): os.makedirs(os.path.dirname(d) or ".", exist_ok=True)

def read_llm():
    if not os.path.exists(LLM_SUM): return {}
    return json.load(open(LLM_SUM))

def read_compare():
    if not os.path.exists(COMPARE_SUM): return {}
    return json.load(open(COMPARE_SUM))

def create_ai_page(tmp_pdf, llm, compare):
    c = canvas.Canvas(tmp_pdf, pagesize=A4)
    y=800
    c.setFont("Helvetica-Bold", 20); c.drawString(40,y,"AI Road Safety Summary"); y-=30
    c.setFont("Helvetica-Bold", 14); c.drawString(40,y,"Executive Summary"); y-=18
    c.setFont("Helvetica", 12)
    exec_sum = llm.get("llm_parsed",{}).get("executive_summary", llm.get("llm_text","No AI summary available"))
    for line in exec_sum.split("\n"):
        c.drawString(45,y,line[:120]); y-=14
        if y<80: c.showPage(); y=800
    # add compare metrics
    y-=8
    c.setFont("Helvetica-Bold",14); c.drawString(40,y,"Key Metrics"); y-=18
    c.setFont("Helvetica",12)
    for k,v in compare.items():
        c.drawString(45,y, f"{k}: {v.get('verdict','')}")
        y-=14
        if y<80: c.showPage(); y=800
    c.save()

def merge(tmp_pdf):
    writer = PdfWriter()
    r_ai = PdfReader(tmp_pdf)
    for p in r_ai.pages: writer.add_page(p)
    if os.path.exists(YOLO_PDF):
        r_y = PdfReader(YOLO_PDF)
        for p in r_y.pages: writer.add_page(p)
    out = open(FINAL_OUT, "wb")
    writer.write(out); out.close()
    print("Final PDF:", FINAL_OUT)

if __name__=="__main__":
    os.makedirs("results/compare", exist_ok=True)
    llm = read_llm()
    compare = read_compare()
    tmp = "results/compare/_ai_page.pdf"
    create_ai_page(tmp, llm, compare)
    merge(tmp)
