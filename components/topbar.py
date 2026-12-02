"""Top bar hero banner component with Pakistan Census SVG artwork."""

import streamlit as st
import streamlit.components.v1 as components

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
    eyebrow: str = "POPULATION & HOUSING CENSUS • IPUMS MICRODATA",
) -> None:
    """Render the executive top bar hero banner."""
    html = f"""
    <style>
    .topbar-hero {{
        position: relative;
        background: linear-gradient(135deg, #01411C 0%, #064E3B 55%, #065F46 100%);
        border-radius: 16px;
        padding: 1.75rem 2rem 1.5rem 2rem;
        color: #FFFFFF;
        margin-bottom: 1rem;
        overflow: hidden;
        box-shadow: 0 8px 24px rgba(1, 65, 28, 0.14);
        font-family: sans-serif;
    }}
    .topbar-hero-bg {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        pointer-events: none;
        opacity: 0.22;
    }}
    .topbar-content {{ position: relative; z-index: 2; }}
    .topbar-eyebrow {{
        font-size: 0.72rem; letter-spacing: 0.14em; text-transform: uppercase;
        color: #A7F3D0; font-weight: 600; margin-bottom: 0.35rem;
    }}
    .topbar-title {{
        font-size: 2rem; font-weight: 800; line-height: 1.15;
        margin: 0 0 0.35rem 0; color: #FFFFFF;
    }}
    .topbar-subtitle {{ font-size: 0.9rem; color: #D1FAE5; margin-bottom: 1.25rem; }}
    .topbar-pills {{ display: flex; flex-wrap: wrap; gap: 0.75rem; }}
    .topbar-pill {{
        background: rgba(255, 255, 255, 0.1);
        backdrop-filter: blur(6px);
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-radius: 10px;
        padding: 0.55rem 0.95rem;
        min-width: 140px;
    }}
    .topbar-pill-label {{
        font-size: 0.65rem; letter-spacing: 0.08em; text-transform: uppercase;
        color: #A7F3D0; font-weight: 600;
    }}
    .topbar-pill-value {{ font-size: 0.95rem; font-weight: 700; color: #FFFFFF; margin-top: 0.1rem; }}
    </style>
    <div class="topbar-hero">
        {_CENSUS_SVG}
        <div class="topbar-content">
            <div class="topbar-eyebrow">{eyebrow}</div>
            <h1 class="topbar-title">{title}</h1>
            <div class="topbar-subtitle">{subtitle}</div>
            <div class="topbar-pills">
                <div class="topbar-pill"><div class="topbar-pill-label">CENSUS YEARS</div><div class="topbar-pill-value">1973 · 1981 · 1998</div></div>
                <div class="topbar-pill"><div class="topbar-pill-label">SAMPLE RECORDS</div><div class="topbar-pill-value">22,988,414</div></div>
                <div class="topbar-pill"><div class="topbar-pill-label">1998 WEIGHTED POP</div><div class="topbar-pill-value">~131.0 Million</div></div>
                <div class="topbar-pill"><div class="topbar-pill-label">COVERAGE</div><div class="topbar-pill-value">4 Provinces · 12 Divisions</div></div>
            </div>
        </div>
    </div>
    """
    components.html(html, height=230)
