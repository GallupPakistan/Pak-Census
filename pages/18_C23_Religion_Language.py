"""Census 2023 detail — Religion, mother tongue and nationality."""

import streamlit as st
import pandas as pd
from components.topbar import render_topbar
from components.cards import kpi_card, section_header
from utils import c23
from charts.common import bar_chart, chart_box

render_topbar(
    title="Religion, Language & Nationality · Census 2023",
    subtitle="Who lives where: faith, mother tongue and nationality, down to tehsil",
    eyebrow="GALLUP PAKISTAN • CENSUS 2023 DETAIL • PBS TEHSIL TABLES",
    chips=["Census 2023", "Religion and language by tehsil", "Nationality by district"],
    foot=c23.NOTE,
)
c23.header_note()
s = c23.scope()
PAL = ["#0B5D3B", "#1F8FC5", "#E0A526", "#B45309", "#7C3AED", "#E07A5F", "#5FA8D3", "#64748B", "#A3B18A", "#9CA3AF"]


def comp_section(num, title, prefix, unit_title):
    section_header(num, title, f"{s['label']}, 2023")
    comp = c23.composition(prefix)
    col1, col2 = st.columns(2)
    with col1:
        if len(comp):
            d = comp.sort_values("share")
            fig = bar_chart(d, x="share", y="Category", orientation="h", label="pct", height=max(300, 34 * len(d) + 90))
            fig.update_traces(marker_color="#0B5D3B")
            fig.update_xaxes(title="% of population")
            fig.update_yaxes(title="")
            top = comp.iloc[0]
            chart_box(fig, f"{top.Category}: {top.share:.1f}% of people in {s['label']}")
    with col2:
        if s["level"] != "tehsil":
            u = c23.composition_by_unit(prefix)
            cats = comp.Category.tolist()
            minority = [c for c in cats[1:]] or cats
            pick = st.selectbox(f"Compare {s['unit'].lower()}s on", cats[1:] + cats[:1] if len(cats) > 1 else cats,
                                key=f"pick_{prefix}")
            d = u[u.Category == pick].rename(columns={"share": "value"})
            fig, note = c23.unit_bar(d, x_title=f"{pick} (% of population)", color="#1F8FC5")
            hi, _ = c23.extremes(d)
            chart_box(fig, f"Highest share of {pick}: {hi.Unit} ({hi.value:.1f}%){note}" if hi is not None else unit_title)
    return comp


rel = c23.composition("rel:")
lang = c23.composition("lang:")
nat = c23.composition("nat:", district_only=True)
c = st.columns(4)
with c[0]:
    m = rel[(rel.Category == "Muslim") & rel.share.notna()]
    kpi_card("Muslim", f"{m.share.iloc[0]:.1f}%" if len(m) else "n/a", f"Non-Muslim: {100 - m.share.iloc[0]:.1f}%" if len(m) else "")
with c[1]:
    t = rel[rel.Category != "Muslim"].head(1)
    kpi_card("Largest minority", t.Category.iloc[0].split(" (")[0] if len(t) else "n/a",
             f"{t.share.iloc[0]:.2f}% · {c23.fmt_n(t.num.iloc[0])} people" if len(t) else "")
with c[2]:
    t = lang.head(1)
    kpi_card("Most spoken mother tongue", t.Category.iloc[0] if len(t) else "n/a", f"{t.share.iloc[0]:.1f}% of people" if len(t) else "")
with c[3]:
    a = nat[nat.Category == "Afghani"]
    kpi_card("Afghan nationals", c23.fmt_n(a.num.iloc[0]) if len(a) else "n/a",
             f"{a.share.iloc[0]:.2f}% of residents{' (district)' if s['tehsil'] else ''}" if len(a) else "")

st.markdown("<br>", unsafe_allow_html=True)
c23.map_section({"Christian (%)": ("rel:Christian", False, False), "Hindu, incl. scheduled castes (%)": ("rel:Hindu (incl. Scheduled Castes)", False, False),
             "Ahmadi (%)": ("rel:Ahmadi", False, False), "Urdu speakers (%)": ("lang:Urdu", False, False),
             "Punjabi speakers (%)": ("lang:Punjabi", False, False), "Sindhi speakers (%)": ("lang:Sindhi", False, False),
             "Pashto speakers (%)": ("lang:Pashto", False, False), "Saraiki speakers (%)": ("lang:Saraiki", False, False),
             "Balochi speakers (%)": ("lang:Balochi", False, False), "Brahui speakers (%)": ("lang:Brahui", False, False),
             "Hindko speakers (%)": ("lang:Hindko", False, False)}, key="rel")
comp_section(1, "Religion", "rel:", "Religion")
comp_section(2, "Mother tongue", "lang:", "Mother tongue")
section_header(3, "Nationality", f"{s['district'] or s['label']}, 2023 (published by district only)")
col1, col2 = st.columns(2)
with col1:
    d = nat[nat.Category != "Pakistani"].sort_values("num")
    if len(d):
        fig = bar_chart(d, x="num", y="Category", orientation="h", label="int", height=300)
        fig.update_traces(marker_color="#B45309")
        fig.update_xaxes(title="Residents")
        fig.update_yaxes(title="")
        chart_box(fig, f"Non-Pakistani residents: {c23.fmt_n(d.num.sum())} ({d.share.sum():.2f}% of residents)")
with col2:
    if s["level"] in ("pakistan", "provinces"):
        u = c23.composition_by_unit("nat:")
        d = u[u.Category == "Afghani"].rename(columns={"share": "value"})
        fig, note = c23.unit_bar(d, label="pct2", x_title="Afghan nationals (% of residents)", color="#B45309")
        hi, _ = c23.extremes(d)
        chart_box(fig, f"Most Afghan residents: {hi.Unit} ({hi.value:.2f}%){note}" if hi is not None else "Afghan nationals")
