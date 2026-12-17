"""Top bar hero banner component with Pakistan Census SVG artwork."""

import streamlit as st

_CENSUS_SVG = (
    '<svg class="topbar-hero-bg" viewBox="0 0 1200 220" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">'
    '<defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">'
    '<path d="M 40 0 L 0 0 0 40" fill="none" stroke="#A7F3D0" stroke-width="0.6"/></pattern></defs>'
    '<rect width="1200" height="220" fill="url(#grid)" />'
    '<g fill="#FFFFFF" opacity="0.22">'
    '<rect x="640" y="130" width="24" height="90" rx="3"/>'
    '<rect x="672" y="105" width="24" height="115" rx="3"/>'
    '<rect x="704" y="80" width="24" height="140" rx="3"/>'
    '<rect x="736" y="115" width="24" height="105" rx="3"/>'
    '<rect x="768" y="65" width="24" height="155" rx="3"/>'
    '<rect x="800" y="95" width="24" height="125" rx="3"/>'
    '<rect x="832" y="50" width="24" height="170" rx="3"/>'
    '<rect x="864" y="85" width="24" height="135" rx="3"/>'
    '</g>'
    '<g fill="#A7F3D0" opacity="0.28">'
    '<rect x="1030" y="38" width="40" height="10" rx="2"/>'
    '<rect x="1015" y="54" width="70" height="10" rx="2"/>'
    '<rect x="995" y="70" width="110" height="10" rx="2"/>'
    '<rect x="975" y="86" width="150" height="10" rx="2"/>'
    '<rect x="955" y="102" width="190" height="10" rx="2"/>'
    '<rect x="935" y="118" width="230" height="10" rx="2"/>'
    '<rect x="915" y="134" width="270" height="10" rx="2"/>'
    '</g>'
    '<path d="M 520 165 Q 640 120 760 95 T 1010 55" fill="none" stroke="#D1FAE5" stroke-width="2" stroke-dasharray="5,5"/>'
    '<circle cx="640" cy="128" r="5" fill="#FFFFFF"/><circle cx="760" cy="95" r="5" fill="#FFFFFF"/><circle cx="910" cy="70" r="5" fill="#FFFFFF"/>'
    '</svg>'
)


def render_topbar(
    title: str = "Pakistan Census Dashboard",
    subtitle: str = "Harmonized Population & Housing Microdata across 1973, 1981 & 1998",
    eyebrow: str = "GALLUP PAKISTAN • CENSUS MICRODATA ANALYSIS (IPUMS-INTERNATIONAL)",
    compact: bool = True,
    chips: list[str] | None = None,
    foot: str | None = None,
) -> None:
    """Top banner. compact=True (default) gives a slim header for inner pages; False gives the full hero."""
    from ui.brand import logo_img
    logo = logo_img(cls="topbar-logo")
    foot = foot or ("* 1973 = Housing, Economic &amp; Demographic Survey sample from the 1972 census round. "
            "Sample excludes FATA, Gilgit-Baltistan and AJK; Islamabad is included in Punjab. "
            "2017 &amp; 2023 = official PBS census tables for the same territory.")
    if compact and chips:
        body = '<div class="topbar-meta">' + "".join(f'<div class="topbar-chip">{c}</div>' for c in chips) + "</div>"
    elif compact:
        body = f"""
        <div class="topbar-chip">Sample 1973* · 1981 · 1998</div>
        <div class="topbar-chip">Official 2017 · 2023</div>
        <div class="topbar-chip">22,988,414 sample records</div>
        <div class="topbar-chip">1998 weighted pop ~131.0M</div>
        <div class="topbar-chip">4 provinces · 12 divisions</div>"""
        body = f'<div class="topbar-meta">{body}</div>'
    else:
        body = """
        <div class="topbar-pills">
            <div class="topbar-pill"><div class="topbar-pill-label">CENSUS YEARS</div><div class="topbar-pill-value">1973* · 1981 · 1998 · 2017 · 2023</div></div>
            <div class="topbar-pill"><div class="topbar-pill-label">SAMPLE RECORDS</div><div class="topbar-pill-value">22,988,414</div></div>
            <div class="topbar-pill"><div class="topbar-pill-label">1998 WEIGHTED POP</div><div class="topbar-pill-value">~131.0 Million</div></div>
            <div class="topbar-pill"><div class="topbar-pill-label">OFFICIAL 2023 POP</div><div class="topbar-pill-value">241.5 Million</div></div>
            <div class="topbar-pill"><div class="topbar-pill-label">COVERAGE</div><div class="topbar-pill-value">4 Provinces · 12 Divisions</div></div>
        </div>"""
    html = f"""
    <div class="topbar-hero{' compact' if compact else ''}">
        {_CENSUS_SVG}
        <div class="topbar-content">
            <div class="topbar-row">
                <div>
                    <div class="topbar-eyebrow">{eyebrow}</div>
                    <div class="topbar-title">{title}</div>
                    <div class="topbar-subtitle">{subtitle}</div>
                </div>
                {logo}
            </div>
            {body}
            <div class="topbar-foot">{foot}</div>
        </div>
    </div>
    """
    # Rendered inline (not in a fixed-height iframe) so the banner grows with its content.
    flat = "\n".join(line.strip() for line in html.splitlines() if line.strip())
    st.markdown(flat, unsafe_allow_html=True)
    sel = st.session_state.get("_district_banner")
    if sel:
        yrs = ", ".join(str(y) for y in sel["years"])
        teh = st.session_state.get("_pbs_tehsil")
        if teh:
            off = (f"Official bars show <b>2023 for tehsil {teh}</b> ({sel['pbs_district']}); 1973–1998 stay at district "
                   "level and 2017 is not available by tehsil. Five-year age groups and marital status are published "
                   "by district only, so those use the district's 2023 values.")
        elif sel["pbs_district"]:
            off = f"2017/2023 bars show the PBS district <b>{sel['pbs_district']}</b>."
        else:
            off = "This old district has no 2017/2023 equivalent, so official bars are hidden."
        if not sel.get("sample"):
            off = ("This district was created after 1998, so the 1973–1998 sample charts are empty; only the "
                   "official 2017/2023 figures are shown. " + off)
        st.markdown(
            f'<div class="filter-note"><b>District filter: {sel["district"]}</b> — every chart below shows this district only '
            f'(census years with data: {yrs}). {off} Districts are matched by name, not boundaries, and small districts '
            f'have few sample records, so detailed breakdowns can be noisy. Choose “All districts” in the sidebar to reset.</div>',
            unsafe_allow_html=True)
