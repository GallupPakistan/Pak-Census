"""Gallup Pakistan brand assets (logo as inline base64 so it works in HTML blocks)."""

import base64
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
GOLD = "#F7B11B"


@lru_cache(maxsize=4)
def logo_b64(name: str = "gallup_logo.png") -> str:
    p = ASSETS / name
    return base64.b64encode(p.read_bytes()).decode() if p.exists() else ""


def logo_img(name: str = "gallup_logo.png", cls: str = "", alt: str = "Gallup Pakistan") -> str:
    b64 = logo_b64(name)
    return f'<img class="{cls}" src="data:image/png;base64,{b64}" alt="{alt}"/>' if b64 else ""
