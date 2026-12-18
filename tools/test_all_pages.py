import sys, re, glob, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from streamlit.testing.v1 import AppTest
import streamlit as st
from utils import districts
t=districts.table(); lab=dict(zip(t.district,t.label))
cases=[(None,None,"All Years","All"),("Lahore",None,"All Years","All"),("Lahore","Model Town","All Years","All"),("Tharparkar",None,"1998","Rural"),
       ("Hazara (old district)",None,"All Years","All"),("Chiniot",None,"All Years","Urban"),(None,None,"2023","Urban"),("Kohlu",None,"All Years","All")]
files=sorted(os.path.join(ROOT, f) for f in glob.glob("pages/*.py"))
bad=0
for f in files:
    for d,teh,yr,area in cases:
        at=AppTest.from_file(f if os.path.isabs(f) else os.path.join(ROOT, f),default_timeout=300)
        dsel=None
        if d:
            at.session_state["filter_district"]=lab[d]; st.session_state["filter_district"]=lab[d]; dsel=districts.selected()
        if teh: at.session_state["filter_tehsil"]=teh
        at.session_state["filter_year"]=yr; at.session_state["filter_urban"]=area
        own=any(k in f for k in ["C23","13_","14_","15_"]); geo=any(k in f for k in ["02_","11_","12_"])
        at.session_state["_district_active"]=not(own or geo)
        at.session_state["_district_banner"]=None if (own or geo or not dsel) else dsel
        at.session_state["_pbs_scope"]=None if (own or geo or not dsel) else (dsel["pbs_district"] or "")
        at.session_state["_pbs_tehsil"]=teh if (teh and not(own or geo)) else None
        at.run()
        for e in at.exception:
            bad+=1; loc=[l for l in e.stack_trace if "pak_census/" in l and "File" in l]
            print("ERR",os.path.basename(f)[:24],d,teh,yr,area,e.message[:90],"|",(loc[-1].strip() if loc else "")[-60:])
        for m in at.markdown:
            if 'chart-title' in m.value and re.search(r"\bnan\b|None|inf\b", re.sub("<[^>]+>","",m.value)):
                print("TITLE",os.path.basename(f)[:24],d,teh,yr,area,re.sub("<[^>]+>","",m.value)[:120])
print("done, errors:",bad)
