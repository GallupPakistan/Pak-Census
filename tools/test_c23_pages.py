import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from streamlit.testing.v1 import AppTest
from utils import districts
t=districts.table(); lab=dict(zip(t.district,t.label))
cases=[(None,None,None,"All"),(["Sindh"],None,None,"All"),(None,"Lahore",None,"All"),(None,"Lahore","Model Town","All"),
       (None,"Chiniot",None,"Rural"),(None,"Hazara (old district)",None,"All"),(["Balochistan"],None,None,"Urban"),(None,"Islamabad",None,"All"),(None,"Haripur","Khanpur","All"),(None,"Karachi South",None,"Rural")]
for f in sys.argv[1:]:
    for provs,d,teh,area in cases:
        at=AppTest.from_file(f if os.path.isabs(f) else os.path.join(ROOT, f),default_timeout=240)
        if provs: at.session_state["filter_provinces"]=["Sindh"] if provs==["Sindh"] else ["Balochistan"]
        if d: at.session_state["filter_district"]=lab[d]
        if teh: at.session_state["filter_tehsil"]=teh
        at.session_state["filter_urban"]=area
        at.run()
        for e in at.exception:
            loc=[l for l in e.stack_trace if "pak_census/" in l and "File" in l]
            print("ERR",f.split('/')[-1],provs,d,teh,area,e.message[:100],"|",(loc[-1].strip() if loc else "")[-70:])
print("done")
