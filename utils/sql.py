"""Reusable SQL snippets so every page computes indicators the same (weighted) way."""


def rate(cond: str, valid: str, w: str = "PERWT") -> str:
    """Weighted percentage: weight where cond & valid, divided by weight where valid."""
    return (f"100.0 * SUM(CASE WHEN ({valid}) AND ({cond}) THEN {w} ELSE 0 END) "
            f"/ NULLIF(SUM(CASE WHEN {valid} THEN {w} ELSE 0 END), 0)")


def wsum(cond: str = "TRUE", w: str = "PERWT", scale: float = 1e6) -> str:
    """Weighted count (default in millions)."""
    return f"SUM(CASE WHEN {cond} THEN {w} ELSE 0 END) / {scale}"


AGE_OK = "AGE < 999"
LIT10 = "LIT IN (1, 2) AND AGE >= 10 AND AGE < 999"   # literacy universe used everywhere (age 10+)
ADULT25 = "AGE >= 25 AND AGE < 999"
MAR15 = "MARST IN (1, 2, 3, 4) AND AGE >= 15 AND AGE < 999"  # marital universe (age 15+)
HHROW = "PERNUM = 1 AND HHWT > 0"                     # one row per household
MATRIC_PLUS = "(EDUCPK IN (310, 320) OR EDUCPK BETWEEN 410 AND 424)"

AGE_GROUP_SQL = """CASE
    WHEN AGE < 15 THEN '0–14' WHEN AGE < 25 THEN '15–24' WHEN AGE < 35 THEN '25–34'
    WHEN AGE < 45 THEN '35–44' WHEN AGE < 55 THEN '45–54' WHEN AGE < 65 THEN '55–64' ELSE '65+' END"""
AGE_GROUP_ORDER = ["0–14", "15–24", "25–34", "35–44", "45–54", "55–64", "65+"]

AGE5_SQL = """CASE WHEN AGE >= 80 THEN '80+'
    ELSE printf('%02d–%02d', CAST(FLOOR(AGE / 5) * 5 AS INT), CAST(FLOOR(AGE / 5) * 5 + 4 AS INT)) END"""
AGE5_ORDER_SQL = "LEAST(CAST(FLOOR(AGE / 5) * 5 AS INT), 80)"

BAND_SQL = """CASE WHEN AGE < 15 THEN '0–14 (Children)' WHEN AGE < 65 THEN '15–64 (Working Age)'
    ELSE '65+ (Seniors)' END"""
BAND_ORDER = ["0–14 (Children)", "15–64 (Working Age)", "65+ (Seniors)"]
