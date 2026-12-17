"""Reusable KPI cards and caveat/info banner components."""

import streamlit as st


def _auto_delta(value: str) -> str:
    """For 'a → b' values, return a small ▲/▼ change pill (points for %, otherwise same unit)."""
    import re
    if "→" not in str(value):
        return ""
    left, right = str(value).split("→", 1)
    a = re.search(r"-?\d+(?:\.\d+)?", left.replace(",", ""))
    b = re.search(r"-?\d+(?:\.\d+)?", right.replace(",", ""))
    if not a or not b:
        return ""
    d = float(b.group()) - float(a.group())
    if abs(d) < 1e-9:
        return '<div class="kpi-delta up">● no change</div>'
    unit = " pts" if "%" in str(value) else ("M" if "M" in right else "")
    dec = 1 if abs(d) < 100 else 0
    arrow, cls = ("▲", "up") if d > 0 else ("▼", "down")
    return f'<div class="kpi-delta {cls}">{arrow} {d:+.{dec}f}{unit}</div>'


def kpi_card(label: str, value: str, sub: str = "") -> None:
    import re as _re
    value = _re.sub(r"\bnan\b", "n/a", str(value)); sub = _re.sub(r"\bnan\b", "n/a", str(sub))
    """Render a styled KPI card; 'a → b' values get an automatic change pill."""
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    long_cls = " kpi-value-long" if len(str(value)) > 16 else ""
    delta = _auto_delta(value)
    st.markdown(
        f'<div class="kpi-card" title="{label}: {value}"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value{long_cls}">{value}</div>{delta}{sub_html}</div>',
        unsafe_allow_html=True,
    )


def section_header(num, title: str, desc: str = "") -> None:
    """Numbered section heading shown above each row of charts (num may also be a short text such as 'Map')."""
    d = f'<div class="section-desc">{desc}</div>' if desc else ""
    badge = f"{num:02d}" if isinstance(num, int) else str(num)
    st.markdown(
        f'<div class="section-head"><div class="section-num">{badge}</div>'
        f'<div><div class="section-title">{title}</div>{d}</div></div>',
        unsafe_allow_html=True,
    )


def caveat_banner(text: str) -> None:
    """Render an emerald info/caveat banner."""
    st.markdown(f'<div class="caveat-banner">{text}</div>', unsafe_allow_html=True)


def warning_banner(text: str) -> None:
    """Render an amber warning banner."""
    st.markdown(f'<div class="warning-banner">{text}</div>', unsafe_allow_html=True)


def year_filter_note(mode: str, detail: str = "") -> None:
    """Explain how the sidebar Year filter behaves on this page.

    mode: "snapshot" (only single-year charts follow it), "fixed" (page holds fixed years),
          "ignored" (comparison page) or "none" (no filters apply).
    """
    sel = st.session_state.get("filter_year", "All Years")
    if mode == "snapshot":
        yr = "1998 (latest)" if sel == "All Years" else sel
        text = (f"📅 <b>Year filter:</b> single-year charts (year shown in the title{', e.g. ' + detail if detail else ''}) "
                f"show <b>{yr}</b>. Trend charts show every census: 1973, 1981, 1998 (sample) and 2017, 2023 (official PBS tables).")
    elif mode == "fixed":
        text = f"📅 <b>Year filter not used on this page:</b> {detail}"
    elif mode == "ignored":
        text = f"📅 <b>Year filter not used on this page:</b> {detail}"
    else:
        text = f"📅 <b>Sidebar filters not used on this page:</b> {detail}"
    st.markdown(f'<div class="filter-note">{text}</div>', unsafe_allow_html=True)
