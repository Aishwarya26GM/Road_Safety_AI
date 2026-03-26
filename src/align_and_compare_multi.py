import os, json, argparse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from src.utils import ensure_dir

def safe_outfile(path, default_name="compare_summary.json"):
    """ If user gives a folder, create a file inside it. """
    if path.endswith("/") or os.path.isdir(path):
        ensure_dir(path)
        return os.path.join(path, default_name)
    ensure_dir(os.path.dirname(path) or ".")
    return path

def load_json(path):
    return json.load(open(path, "r"))

def compare(base, present):
    out = {
        "Base Analysis": {},
        "Present Analysis": {},
        "Change Analysis": {}
    }

    # Pavement comparison
    b_p = [base[k]["pavement"]["total_mask_area"] for k in base]
    p_p = [present[k]["pavement"]["total_mask_area"] for k in present]

    b_avg = sum(b_p) / max(1, len(b_p))
    p_avg = sum(p_p) / max(1, len(p_p))

    diff = p_avg - b_avg
    pct = (diff / max(b_avg, 1)) * 100

    severity = (
        "High" if pct > 40 else
        "Medium" if pct > 15 else
        "Low"
    )

    out["Base Analysis"] = {
        "Avg Pavement Area": b_avg,
        "Frames": len(base)
    }

    out["Present Analysis"] = {
        "Avg Pavement Area": p_avg,
        "Frames": len(present)
    }

    out["Change Analysis"] = {
        "Damage Increase (%)": round(pct, 2),
        "Severity": severity,
        "Area Difference": round(diff, 2)
    }

    return out

def make_pdf(summary, pdf_path):
    ensure_dir(os.path.dirname(pdf_path) or ".")
    c = canvas.Canvas(pdf_path, pagesize=A4)
    width, height = A4

    y = height - 50
    c.setFont("Helvetica-Bold", 20)
    c.drawString(40, y, "Road Comparison Report")
    y -= 40

    c.setFont("Helvetica", 12)

    for section, data in summary.items():
        c.setFont("Helvetica-Bold", 14)
        c.drawString(40, y, section)
        y -= 25
        c.setFont("Helvetica", 12)
        for k, v in data.items():
            c.drawString(60, y, f"{k}: {v}")
            y -= 18
        y -= 10

    c.save()

def main(args):
    base = load_json(args.base)
    present = load_json(args.present)

    summary = compare(base, present)

    # Fix output handling
    json_path = safe_outfile(args.out, "summary.json")
    pdf_path = safe_outfile(args.pdf, "report.pdf")

    json.dump(summary, open(json_path, "w"), indent=2)
    print("📄 JSON summary saved:", json_path)

    make_pdf(summary, pdf_path)
    print("📄 PDF report saved:", pdf_path)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--present", required=True)
    parser.add_argument("--out", default="results/")
    parser.add_argument("--pdf", default="results/")
    args = parser.parse_args()
    main(args)
