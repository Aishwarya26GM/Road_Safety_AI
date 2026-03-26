import streamlit as st, os, json
from PIL import Image
st.set_page_config(layout="wide",page_title="AI Road Compare")
base="results/compare"
if not os.path.exists(base): st.error("Run pipeline first."); st.stop()
pairs=[p for p in os.listdir(base) if p.startswith("pair_")]
st.title("Road Infrastructure Comparative Dashboard")
sel=st.selectbox("Select frame pair",pairs)
if sel:
    path=os.path.join(base,sel)
    js=os.path.join(path,"compare.json"); img=os.path.join(path,"side.jpg")
    if os.path.exists(js): st.json(json.load(open(js)))
    if os.path.exists(img): st.image(Image.open(img),use_column_width=True)
pdf=os.path.join(base,"report.pdf")
if os.path.exists(pdf): st.download_button("Download PDF report",open(pdf,"rb"),file_name="report.pdf")
