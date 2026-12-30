"""Localized A4 PDF Generator using fpdf2 supporting EN / KM / ZH (FR-040, FR-076)."""

from pathlib import Path
from typing import Any

from fpdf import FPDF

KHMER_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/khmeros/KhmerOS.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansKhmer-Regular.ttf",
    "C:/Windows/Fonts/LeelawUI.ttf",
]
CJK_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "C:/Windows/Fonts/msyh.ttc",
]


def _pick_font(candidates: list[str]) -> str | None:
    for path in candidates:
        if Path(path).exists():
            return path
    return None


def _safe_text(text: str, unicode_ready: bool) -> str:
    if unicode_ready:
        return text
    return text.encode("latin-1", errors="replace").decode("latin-1")


def build_pdf_document(
    *,
    title: str,
    subtitle: str,
    locale: str = "en",
    meta_rows: list[tuple[str, str]] | None = None,
    columns: list[str] | None = None,
    rows: list[list[Any]] | None = None,
    footer_note: str = "Mekong Pavilion Venues — Event, Meeting Room & Hall Reservation System",
) -> bytes:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    unicode_ready = False
    font_family = "Helvetica"
    if locale in ("km", "kh"):
        fp = _pick_font(KHMER_FONT_CANDIDATES)
        if fp:
            pdf.add_font("Khmer", "", fp)
            font_family = "Khmer"
            unicode_ready = True
    elif locale == "zh":
        fp = _pick_font(CJK_FONT_CANDIDATES)
        if fp:
            pdf.add_font("CJK", "", fp)
            font_family = "CJK"
            unicode_ready = True

    # Header Banner
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 28, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(font_family, size=15)
    pdf.set_xy(12, 7)
    pdf.cell(186, 8, _safe_text(title, unicode_ready), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(font_family, size=9)
    pdf.set_x(12)
    pdf.cell(186, 6, _safe_text(subtitle, unicode_ready), new_x="LMARGIN", new_y="NEXT")

    pdf.set_text_color(30, 41, 59)
    pdf.set_y(34)

    if meta_rows:
        pdf.set_font(font_family, size=9)
        for label, value in meta_rows:
            pdf.cell(52, 6, _safe_text(f"{label}:", unicode_ready))
            pdf.cell(134, 6, _safe_text(str(value), unicode_ready), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    if columns and rows is not None:
        col_w = 186 / max(1, len(columns))
        pdf.set_fill_color(241, 245, 249)
        pdf.set_font(font_family, size=8.5)
        for col in columns:
            pdf.cell(col_w, 7, _safe_text(str(col)[:24], unicode_ready), border=1, fill=True)
        pdf.ln()

        pdf.set_font(font_family, size=8)
        for r in rows[:120]:
            for cell in r:
                pdf.cell(col_w, 6.5, _safe_text(str(cell)[:28], unicode_ready), border=1)
            pdf.ln()

    pdf.ln(6)
    pdf.set_font(font_family, size=8)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(186, 5, _safe_text(footer_note, unicode_ready))

    return bytes(pdf.output())
