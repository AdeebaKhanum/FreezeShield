"""Generate the Freeze Shield pitch deck, detailed case study, and speaking script."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from typing import Iterable
import unicodedata

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches as DocInches, Pt as DocPt, RGBColor as DocRGB
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.pitch import get_pitch  # noqa: E402


PITCH = get_pitch()
MARKET = PITCH["size_of_prize"]
FINANCE = PITCH["financial_model"]
SOM = MARKET["som_five_year"]
SAM = MARKET["sam"]
CAPTURE = MARKET["market_capture_12_24_month"]
PILOT = PITCH["pilot"]

NAVY = "0B2345"
BLUE = "1458A6"
CYAN = "32B8C6"
PALE = "F2F6FB"
WHITE = "FFFFFF"
INK = "172B4D"
MUTED = "5B6B82"
GREEN = "13836D"
AMBER = "AA6C00"
RED = "B33A3A"


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        Path(r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf"),
        Path(r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def _rgb(value: str) -> tuple[int, int, int]:
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), candidate, font=font)[2] > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def _text_block(draw, x, y, text, font, fill, width, gap=7, max_lines=None):
    lines = _wrap(draw, text, font, width)
    if max_lines:
        lines = lines[:max_lines]
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += draw.textbbox((0, 0), line, font=font)[3] + gap
    return y


def _draw_journey_icon(draw, index: int, cx: int, cy: int) -> None:
    white = "#FFFFFF"
    if index == 0:
        draw.polygon([(cx, cy - 22), (cx - 24, cy + 19), (cx + 24, cy + 19)], outline=white, fill=None)
        draw.line((cx, cy - 8, cx, cy + 5), fill=white, width=5)
        draw.ellipse((cx - 2, cy + 10, cx + 2, cy + 14), fill=white)
    elif index == 1:
        draw.ellipse((cx - 19, cy - 19, cx + 9, cy + 9), outline=white, width=5)
        draw.line((cx + 7, cy + 7, cx + 23, cy + 23), fill=white, width=5)
    elif index == 2:
        draw.polygon([(cx, cy - 24), (cx + 19, cy - 15), (cx + 16, cy + 8), (cx, cy + 23), (cx - 16, cy + 8), (cx - 19, cy - 15)], outline=white, fill=None)
        draw.line((cx - 9, cy, cx - 2, cy + 8, cx + 11, cy - 7), fill=white, width=5)
    elif index == 3:
        draw.rounded_rectangle((cx - 17, cy - 22, cx + 17, cy + 22), radius=3, outline=white, width=4)
        for offset in (-8, 0, 8):
            draw.line((cx - 9, cy + offset, cx + 9, cy + offset), fill=white, width=3)
    else:
        draw.polygon([(cx - 24, cy - 10), (cx, cy - 25), (cx + 24, cy - 10)], outline=white, fill=None)
        draw.line((cx - 24, cy - 8, cx + 24, cy - 8), fill=white, width=4)
        for pillar_x in (cx - 14, cx, cx + 14):
            draw.line((pillar_x, cy - 6, pillar_x, cy + 16), fill=white, width=4)
        draw.line((cx - 25, cy + 19, cx + 25, cy + 19), fill=white, width=4)


def _make_journey_diagram(path: Path) -> None:
    image = Image.new("RGB", (1800, 650), f"#{PALE}")
    draw = ImageDraw.Draw(image)
    title = _font(42, True)
    heading = _font(24, True)
    body = _font(19)
    draw.text((58, 38), "MERCHANT JOURNEY · PROBLEM TO PAYTM SUPPORT", font=title, fill=f"#{NAVY}")
    cards = PITCH["journey_map"]
    x0, width, gap = 58, 318, 28
    top, bottom = 150, 570
    for index, step in enumerate(cards):
        x = x0 + index * (width + gap)
        draw.rounded_rectangle((x, top, x + width, bottom), radius=24, fill="#FFFFFF", outline=f"#{BLUE}", width=3)
        cx, cy = x + width // 2, top + 76
        draw.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=f"#{BLUE}")
        _draw_journey_icon(draw, index, cx, cy)
        _text_block(draw, x + 24, top + 145, step["stage"], heading, f"#{NAVY}", width - 48)
        _text_block(draw, x + 24, top + 198, step["merchant"], body, f"#{INK}", width - 48, 6, 4)
        draw.line((x + 24, bottom - 78, x + width - 24, bottom - 78), fill="#D9E3F0", width=2)
        _text_block(draw, x + 24, bottom - 62, step["touchpoint"], _font(16), f"#{MUTED}", width - 48, 4, 3)
        if index < len(cards) - 1:
            mid = x + width + gap // 2
            draw.line((mid - 10, cy, mid + 10, cy), fill=f"#{CYAN}", width=5)
            draw.polygon([(mid + 10, cy), (mid, cy - 9), (mid, cy + 9)], fill=f"#{CYAN}")
    image.save(path)


def _make_architecture_diagram(path: Path) -> None:
    image = Image.new("RGB", (1800, 760), f"#{PALE}")
    draw = ImageDraw.Draw(image)
    title = _font(40, True)
    body = _font(18)
    draw.text((58, 35), "PROPOSED SYSTEM ARCHITECTURE · NOT DEPLOYED", font=title, fill=f"#{NAVY}")
    columns = [
        ("CLIENT DEVICE", "React / TypeScript\nmerchant web app\nlanguage + consent"),
        ("APP + API", "Proposed Paytm entry\nFastAPI authentication\nmerchant-scoped APIs"),
        ("CASE SERVICES", "OCR worker\ncase-officer tools\ndeterministic matcher"),
        ("PROTECTED DATA", "Managed PostgreSQL\nencrypted object store\nKMS + audit logs"),
    ]
    x0, width, gap = 58, 360, 48
    top, bottom = 160, 405
    for index, (name, detail) in enumerate(columns):
        x = x0 + index * (width + gap)
        draw.rounded_rectangle((x, top, x + width, bottom), radius=22, fill="#FFFFFF", outline=f"#{BLUE}", width=3)
        draw.rounded_rectangle((x + 18, top + 18, x + width - 18, top + 65), radius=12, fill=f"#{BLUE}")
        draw.text((x + 32, top + 29), name, font=_font(18, True), fill="#FFFFFF")
        for line_index, line in enumerate(detail.split("\n")):
            draw.text((x + 25, top + 95 + line_index * 40), line, font=body, fill=f"#{INK}")
        if index < 2:
            ax = x + width + gap // 2
            ay = (top + bottom) // 2 - 12
            draw.line((ax - 15, ay, ax + 15, ay), fill=f"#{CYAN}", width=5)
            draw.polygon([(ax + 15, ay), (ax + 4, ay - 10), (ax + 4, ay + 10)], fill=f"#{CYAN}")
    # Case services read/write protected records and call the model provider separately.
    case_services_x = x0 + 2 * (width + gap)
    storage_x = x0 + 3 * (width + gap)
    exchange_y = (top + bottom) // 2 - 12
    draw.line((case_services_x + width + 10, exchange_y, storage_x - 10, exchange_y), fill=f"#{CYAN}", width=5)
    draw.polygon([(case_services_x + width + 10, exchange_y), (case_services_x + width + 22, exchange_y - 9), (case_services_x + width + 22, exchange_y + 9)], fill=f"#{CYAN}")
    draw.polygon([(storage_x - 10, exchange_y), (storage_x - 22, exchange_y - 9), (storage_x - 22, exchange_y + 9)], fill=f"#{CYAN}")
    ai_left, ai_top, ai_right, ai_bottom = 878, 475, 1665, 615
    draw.rounded_rectangle((ai_left, ai_top, ai_right, ai_bottom), radius=22, fill="#FFFFFF", outline=f"#{CYAN}", width=3)
    draw.rounded_rectangle((ai_left + 18, ai_top + 15, ai_left + 284, ai_top + 55), radius=10, fill=f"#{BLUE}")
    draw.text((ai_left + 31, ai_top + 25), "EXTERNAL AI SaaS API", font=_font(16, True), fill="#FFFFFF")
    _text_block(
        draw,
        ai_left + 310,
        ai_top + 64,
        "Groq / Gemini; consented minimized context only; response returns to the case service.",
        _font(16),
        f"#{INK}",
        ai_right - ai_left - 330,
        3,
        2,
    )
    ai_arrow_x = case_services_x + width // 2
    draw.line((ai_arrow_x, bottom + 8, ai_arrow_x, ai_top - 8), fill=f"#{CYAN}", width=5)
    draw.polygon([(ai_arrow_x, ai_top - 8), (ai_arrow_x - 9, ai_top - 21), (ai_arrow_x + 9, ai_top - 21)], fill=f"#{CYAN}")
    draw.polygon([(ai_arrow_x, bottom + 8), (ai_arrow_x - 9, bottom + 21), (ai_arrow_x + 9, bottom + 21)], fill=f"#{CYAN}")
    draw.rounded_rectangle((58, 660, 1742, 742), radius=18, fill="#E8F0FB")
    _text_block(
        draw,
        82,
        675,
        "Local prototype: browser + FastAPI + SQLite/local uploads; configured model calls leave the local backend. "
        "Production costing candidate: AWS ap-south-1 (Mumbai), ECS Fargate, RDS PostgreSQL, encrypted S3, KMS and "
        "CloudWatch. Paytm's approved environment takes precedence; no cloud deployment or vendor approval exists.",
        _font(16),
        f"#{INK}",
        1625,
        4,
        2,
    )
    image.save(path)


def _make_market_diagram(path: Path) -> None:
    image = Image.new("RGB", (1800, 560), f"#{PALE}")
    draw = ImageDraw.Draw(image)
    draw.text((58, 35), "MARKET FUNNEL · EVERY FILTER IS AN ASSUMPTION", font=_font(40, True), fill=f"#{NAVY}")
    items = [
        ("TAM REFERENCE", "16.4M", "Reported subscription-merchant ceiling\nSource not independently rechecked"),
        ("SAM SENSITIVITY", "1.64M–4.92M", "10–30% screen; 3.28M base\nNot a Paytm cohort count"),
        ("5-YEAR SOM", "5K–30K", "50K–150K reached × 10–20% paid\nBase: 100K × 20% = 20K"),
    ]
    positions = [(60, 170, 540, 450), (660, 170, 1140, 450), (1260, 170, 1740, 450)]
    for index, (item, (left, top, right, bottom)) in enumerate(zip(items, positions)):
        label, number, detail = item
        draw.rounded_rectangle((left, top, right, bottom), radius=24, fill="#FFFFFF", outline=f"#{BLUE}", width=3)
        draw.text((left + 24, top + 25), label, font=_font(21, True), fill=f"#{BLUE}")
        draw.text((left + 24, top + 78), number, font=_font(44, True), fill=f"#{NAVY}")
        _text_block(draw, left + 24, top + 155, detail, _font(20), f"#{MUTED}", right - left - 48, 7, 4)
        if index < 2:
            mid = right + 60
            draw.line((mid - 18, 310, mid + 18, 310), fill=f"#{CYAN}", width=5)
            draw.polygon([(mid + 18, 310), (mid + 6, 299), (mid + 6, 321)], fill=f"#{CYAN}")
    image.save(path)


def _money_lakh(amount: int) -> str:
    return f"{amount / 100_000:.2f}"


def _money_crore(amount: int | float) -> str:
    return f"{amount / 10_000_000:.2f}"


def _add_ppt_text(slide, x, y, w, h, text, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0.06)
    frame.margin_right = Inches(0.06)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = str(text)
    run.font.name = "Aptos"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    return box


def _add_ppt_card(slide, x, y, w, h, title, body, fill=WHITE, accent=BLUE, body_size=13):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(fill)
    shape.line.color.rgb = RGBColor.from_string("D8E2EF")
    dark_fill = fill in {NAVY, "17375C"}
    if h < 0.9:
        title_y, title_h, title_size = 0.04, 0.18, 9.5
        body_y, body_h, compact_body_size = 0.23, h - 0.27, min(body_size, 8.5)
    elif h <= 1.0:
        title_y, title_h, title_size = 0.06, 0.22, 11
        body_y, body_h, compact_body_size = 0.31, h - 0.36, min(body_size, 9.5)
    else:
        title_y, title_h, title_size = 0.10, 0.38, 14
        body_y, body_h, compact_body_size = 0.52, h - 0.59, body_size
    _add_ppt_text(slide, x + 0.13, y + title_y, w - 0.26, title_h, title, title_size, accent, True)
    _add_ppt_text(slide, x + 0.13, y + body_y, w - 0.26, body_h, body, compact_body_size, WHITE if dark_fill else INK)


def _ppt_header(slide, eyebrow, title, subtitle, number):
    _add_ppt_text(slide, 0.62, 0.28, 12.0, 0.25, eyebrow.upper(), 10, BLUE, True)
    _add_ppt_text(slide, 0.62, 0.62, 12.0, 0.58, title, 25, NAVY, True)
    _add_ppt_text(slide, 0.62, 1.23, 12.0, 0.44, subtitle, 11, MUTED)
    _add_ppt_text(slide, 0.62, 7.08, 12.0, 0.18, f"LEXICAL CODERS  ·  PS 7: CROSS-CUTTING PLAYS                                      {number:02d}", 8, MUTED)


def _add_ppt_table(slide, x, y, widths, rows, row_height=0.46, header=True, font_size=10):
    left = x
    for row_index, row in enumerate(rows):
        cursor = left
        for col_index, (text, width) in enumerate(zip(row, widths)):
            fill = NAVY if header and row_index == 0 else ("F2F6FB" if row_index % 2 else WHITE)
            shape = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE,
                Inches(cursor),
                Inches(y + row_index * row_height),
                Inches(width),
                Inches(row_height),
            )
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor.from_string(fill)
            shape.line.color.rgb = RGBColor.from_string("DCE4EF")
            text_color = WHITE if header and row_index == 0 else INK
            _add_ppt_text(
                slide,
                cursor + 0.04,
                y + row_index * row_height + 0.03,
                width - 0.08,
                row_height - 0.06,
                text,
                font_size,
                text_color,
                bold=header and row_index == 0,
            )
            cursor += width


def _build_presentation(diagrams: dict[str, Path], output: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # 1. Opening
    slide = prs.slides.add_slide(blank)
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = RGBColor.from_string(NAVY)
    _add_ppt_text(slide, 0.78, 0.55, 11.6, 0.32, "LEXICAL CODERS  ·  PS 7: CROSS-CUTTING PLAYS", 12, CYAN, True)
    _add_ppt_text(slide, 0.78, 1.35, 11.7, 0.82, "Freeze Shield", 38, WHITE, True)
    _add_ppt_text(slide, 0.82, 2.32, 11.5, 0.95, "Know what's known. See what's missing.\nPrepare a response the merchant can review.", 24, WHITE, True)
    _add_ppt_text(
        slide,
        0.82,
        4.10,
        11.1,
        0.9,
        "An AI Case Officer concept for Paytm for Business: connect a bank notice, payment record and the merchant's own evidence—without claiming to decide or release a bank hold.",
        17,
        "D9E6F7",
    )
    _add_ppt_card(slide, 0.82, 5.55, 3.55, 0.92, "45-DAY PILOT", "30 affected shopkeepers · proposed, not completed", "17375C", CYAN, 11)
    _add_ppt_card(slide, 4.88, 5.55, 3.55, 0.92, "₹60,000 PILOT", "Validation operations only; build is separate", "17375C", CYAN, 11)
    _add_ppt_card(slide, 8.94, 5.55, 3.55, 0.92, "SIMULATED DATA", "No live Paytm, bank or police integration", "17375C", CYAN, 11)
    _add_ppt_text(slide, 0.82, 6.75, 11.6, 0.24, "Riddhima Agarwal  ·  Shivani Sundareswaran  ·  Adeeba Khanum", 10, "D9E6F7")

    # 2. Problem and segments
    slide = prs.slides.add_slide(blank)
    _ppt_header(slide, "01 · Problem & users", "A hold creates a trust and evidence gap", "Problem and segment assumptions are hypotheses; no field study or hold-incidence estimate is claimed.", 2)
    _add_ppt_card(slide, 0.68, 1.95, 3.75, 2.05, "THE JOB TO BE DONE", "Understand what a notice actually says, connect it to the relevant sale record, see what is missing, and prepare a reviewable response.", "EAF2FB", BLUE, 14)
    for i, segment in enumerate(PITCH["target_segments"]):
        x = 4.68 + (i % 2) * 4.12
        y = 1.95 + (i // 2) * 1.68
        _add_ppt_card(slide, x, y, 3.76, 1.43, segment["priority"], f"{segment['name']}\n{segment['examples']}", WHITE, BLUE, 11)
    _add_ppt_card(slide, 0.68, 4.35, 3.75, 1.56, "BEACHHEAD", "UPI-first neighbourhood retailers with 1–5 workers; first proposed pilot in Bengaluru/Mysuru.", "E7F7F4", GREEN, 13)
    _add_ppt_card(slide, 4.68, 5.25, 3.76, 1.16, "FOOD & MARKET STALLS", "Adjacent research segment; validate records and workflow separately.", "FFF6E5", AMBER, 11)
    _add_ppt_card(slide, 8.80, 5.25, 3.76, 1.16, "LOCAL SERVICES", "Later validation; do not assume retail evidence or incidence applies.", "FFF6E5", AMBER, 11)

    # 3. User journey
    slide = prs.slides.add_slide(blank)
    _ppt_header(slide, "02 · User journey", "From a worrying notice to a merchant-reviewed next step", "The Paytm support entry is proposed and requires approval; the bank/authority remains the decision-maker.", 3)
    slide.shapes.add_picture(str(diagrams["journey"]), Inches(0.55), Inches(1.82), width=Inches(12.23))
    _add_ppt_text(slide, 0.76, 6.42, 11.9, 0.35, "The journey supports understanding and case preparation; it does not promise release, provide legal representation, or submit to an authority.", 11, RED, True)

    # 4. Product and prototype
    slide = prs.slides.add_slide(blank)
    _ppt_header(slide, "03 · Product", "The Proof-to-Reply Map is the signature mechanic", "Trace notice facts → payment records → the merchant's evidence → a reviewed draft.", 4)
    steps = PITCH["signature_mechanic"]["steps"]
    for i, step in enumerate(steps):
        x = 0.72 + i * 3.15
        _add_ppt_card(slide, x, 2.0, 2.86, 2.30, f"0{i+1} · {step['name']}", step["detail"], "F2F6FB", BLUE, 13)
    _add_ppt_card(slide, 0.72, 4.75, 5.75, 1.45, "WORKING DEMO", "React + FastAPI flow: notice OCR, multilingual AI Case Officer, evidence matching, case summary/PDF and simulated tracking.", "E7F7F4", GREEN, 12)
    _add_ppt_card(slide, 6.82, 4.75, 5.75, 1.45, "DEMO BOUNDARY", "All Paytm-like records/statuses are simulated. No live payment rail, bank/police submission or account-release capability.", "FCEEEE", RED, 12)
    _add_ppt_text(slide, 0.78, 6.48, 11.9, 0.3, "A match is a comparison—not proof of innocence. A risk flag is a heuristic—not a fraud verdict.", 11, MUTED, True)

    # 5. Why Paytm
    slide = prs.slides.add_slide(blank)
    _ppt_header(
        slide,
        "04 · Right to win",
        "Paytm's potential edge is the payment timeline—not a promise",
        "Distribution, data access and user outcomes are hypotheses that require approval and pilot evidence.",
        5,
    )
    for index, item in enumerate(PITCH["why_paytm"]):
        x = 0.72 + index * 4.12
        _add_ppt_card(
            slide,
            x,
            2.10,
            3.76,
            2.38,
            item["advantage"].upper(),
            item["basis"],
            "EAF2FB" if index != 1 else "E7F7F4",
            BLUE if index != 1 else GREEN,
            11,
        )
    _add_ppt_card(
        slide,
        0.72,
        4.86,
        11.92,
        1.30,
        "LIMITS WE WILL NOT HIDE",
        "The timestamp is a comparison anchor, not proof of a genuine sale or document. This prototype has no live Paytm/Soundbox access. Retention and support savings are unmeasured; the subscription-only base case remains loss-making through Year 5.",
        "FFF6E5",
        AMBER,
        11,
    )

    # 6. Technical architecture
    slide = prs.slides.add_slide(blank)
    _ppt_header(slide, "05 · Architecture", "Technical architecture: local demo today; cloud proposal tomorrow", "SaaS model APIs and the proposed IaaS/PaaS reference are separated; neither is represented as deployed.", 6)
    slide.shapes.add_picture(str(diagrams["architecture"]), Inches(1.20), Inches(1.88), width=Inches(10.93))
    _add_ppt_text(slide, 0.78, 6.60, 11.9, 0.32, "AI-provider calls leave the local backend when enabled; use real data only after consent, processor review and Paytm approval.", 10, RED, True)

    # 6. Market and acquisition
    slide = prs.slides.add_slide(blank)
    _ppt_header(slide, "06 · Market & go-to-market", "A transparent funnel, not a false-precision TAM claim", "The source attribution comes from the supplied proposal and has not been independently rechecked.", 7)
    slide.shapes.add_picture(str(diagrams["market"]), Inches(0.55), Inches(1.78), width=Inches(12.23))
    capture_12m, capture_24m = CAPTURE["horizons"]
    _add_ppt_card(
        slide,
        0.72,
        5.95,
        5.74,
        0.86,
        "12–24 MONTH BASE CAPTURE",
        (
            f"12M: {capture_12m['base_reached_merchants']:,} reached → "
            f"{capture_12m['target_paid_accounts']:,} paid "
            f"({capture_12m['target_paid_share_of_sam'] * 100:.2f}% SAM). "
            f"24M: {capture_24m['base_reached_merchants']:,} → "
            f"{capture_24m['target_paid_accounts']:,} "
            f"({capture_24m['target_paid_share_of_sam'] * 100:.2f}%). "
            "Five-year base remains 100K × 20% = 20K."
        ),
        "EAF2FB",
        BLUE,
        10,
    )
    _add_ppt_card(slide, 6.80, 5.95, 5.74, 0.86, "WHY THE BAND?", "SAM filters a broad base; 50–150k reach = 10–30k/year opt-in channel scenario. 10–20% conversion is a high-intent hypothesis, not a benchmark.", "FFF6E5", AMBER, 10)
    _add_ppt_text(slide, 0.76, 6.84, 11.8, 0.18, "Proposed channels: approved Paytm support entry, opt-in local merchant outreach, and independent reviewer referrals.", 8, MUTED)

    # 7. Pricing and investment
    slide = prs.slides.add_slide(blank)
    _ppt_header(slide, "07 · Business model", "Keep essential help free; test a small optional subscription", "₹49/month is a price experiment—not observed willingness to pay. Pilot operations and production build are separate.", 8)
    _add_ppt_card(slide, 0.72, 1.95, 5.72, 1.12, "OPTIONAL PRICE HYPOTHESIS", "₹49/month × 20,000 base five-year SOM accounts = ₹1.176 crore end-of-year gross run-rate.", "EAF2FB", BLUE, 13)
    _add_ppt_card(slide, 6.78, 1.95, 5.72, 1.12, "FREE CORE", "Freeze/grievance explanation and case preparation stay free in pilot; no distress-time cross-sell.", "E7F7F4", GREEN, 13)
    _add_ppt_text(slide, 0.76, 3.40, 5.7, 0.35, "One-time production hardening (planning estimate)", 15, NAVY, True)
    build_rows = [["Cost item", "Estimate"]]
    build_rows.extend([[item["name"], f"₹{_money_lakh(item['amount_inr'])} L"] for item in FINANCE["build_cost_lines"]])
    build_rows.extend([
        ["20% contingency", f"₹{_money_lakh(FINANCE['build_contingency_inr'])} L"],
        ["Total initial build estimate", f"₹{_money_lakh(FINANCE['initial_build_investment_inr'])} L"],
    ])
    _add_ppt_table(slide, 0.72, 3.82, [4.25, 1.8], build_rows, 0.38, True, 9)
    _add_ppt_card(slide, 7.08, 3.82, 5.42, 2.86, "PILOT BUDGET · ₹60,000", "₹15k AI/voice testing\n₹15k merchant participation\n₹20k independent CA/legal review\n₹10k outreach\n\nPilot validation only; team build effort is not included.", "FFF6E5", AMBER, 13)

    # 8. Financial model
    slide = prs.slides.add_slide(blank)
    _ppt_header(slide, "08 · Five-year viability", "The base subscription-only case does not break even", "Model uses average paying accounts × ₹49 × 12; costs are assumption-based and exclude taxes, fees, partner shares and free-user support.", 9)
    rows = [["Year", "Avg paid", "Revenue (L)", "Opex (L)", "Operating result (L)"]]
    for row in FINANCE["annual_rows"]:
        rows.append([
            f"Y{row['year']}",
            f"{row['avg_paid']:,}",
            f"{_money_lakh(row['revenue_inr'])}",
            f"{_money_lakh(row['operating_cost_inr'])}",
            f"{_money_lakh(row['operating_result_inr'])}",
        ])
    _add_ppt_table(slide, 0.72, 2.03, [1.0, 1.55, 1.75, 1.75, 2.0], rows, 0.52, True, 11)
    _add_ppt_card(slide, 9.18, 2.03, 3.35, 2.60, "Y5 FIXED COSTS", "People ₹52L\nGTM ₹15L\nCompliance ₹7L\n\nVariable allowance: ₹20/user/month.", "F2F6FB", BLUE, 12)
    _add_ppt_card(slide, 0.72, 5.25, 5.72, 1.12, "BREAK-EVEN THRESHOLD", f"₹29 contribution/user/month; about {FINANCE['operating_break_even_average_paid_users']:,} average paid accounts to cover year-5 fixed costs.", "FFF6E5", AMBER, 12)
    _add_ppt_card(slide, 6.78, 5.25, 5.72, 1.12, "CASH PAYBACK", "No cumulative payback within five-year base case. High case may reach annual operating break-even in Y5, but not repay earlier losses.", "FCEEEE", RED, 12)
    _add_ppt_text(slide, 0.76, 6.65, 11.8, 0.26, "This is a viability warning to validate—not a promise of profit. Rework price, cost-to-serve or sponsorship before scale.", 10, MUTED, True)

    # 9. Roadmap
    slide = prs.slides.add_slide(blank)
    _ppt_header(slide, "09 · Roadmap", "Five years, with a stop/go gate at every stage", "Expansion is conditional on safety, evidence, partner permission and unit economics.", 10)
    for index, stage in enumerate(PITCH["five_year_roadmap"]):
        x = 0.72 + index * 2.50
        _add_ppt_card(slide, x, 2.05, 2.25, 3.55, stage["year"], f"{stage['focus']}\n\nGATE\n{stage['gate']}", "F2F6FB" if index % 2 == 0 else WHITE, BLUE, 10)
    _add_ppt_text(
        slide,
        0.78,
        6.05,
        11.9,
        0.55,
        "Gate: Paytm access, security/privacy, legal/provider review and human support. Path: approved payments/support first, then separate opt-in lender credit, licensed insurance and authorised-bank savings; no distress-time cross-sell.",
        11,
        RED,
        True,
    )

    # 10. Ethics and trade-offs
    slide = prs.slides.add_slide(blank)
    _ppt_header(slide, "10 · Human values & evaluation", "Trust is built through restraint and human review", "No blame, no fabricated instructions, no distress-time selling, and no automated authority submission.", 11)
    ethical = PITCH["human_oversight"]["interaction_rules"]
    for i, item in enumerate(ethical):
        _add_ppt_card(slide, 0.72, 1.90 + i * 0.83, 5.70, 0.70, f"GUARDRAIL {i+1}", item, "E7F7F4", GREEN, 10)
    tradeoff_rows = [["Major component", "Benefit", "Downside / control"]]
    for item in PITCH["tradeoffs"][:4]:
        tradeoff_rows.append([item["component"], item["benefit"], f"{item['downside']} Control: {item['control']}"])
    _add_ppt_table(slide, 6.72, 1.90, [1.25, 1.60, 3.62], tradeoff_rows, 0.72, True, 8)
    _add_ppt_text(slide, 0.78, 5.58, 11.8, 0.58, f"Pilot pass gate: {PILOT['primary_metric']['pass']} Completion within 30 minutes; any material fabricated fact pauses the workflow.", 11, NAVY, True)
    _add_ppt_text(slide, 0.78, 6.18, 11.8, 0.48, f"Plan B: {PILOT['plan_b']}", 8, MUTED)

    # 11. Close and ask
    slide = prs.slides.add_slide(blank)
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = RGBColor.from_string(NAVY)
    _add_ppt_text(slide, 0.82, 0.72, 11.8, 0.32, "11 · THE ASK", 11, CYAN, True)
    _add_ppt_text(slide, 0.82, 1.25, 11.6, 0.80, "Help us validate before we scale.", 31, WHITE, True)
    asks = [
        "An aggregated, permissioned count of the eligible merchant cohort and hold incidence.",
        "A safe, approved support entry for a 30-merchant research pilot.",
        "An independent CA/legal reviewer and a named human-support owner.",
    ]
    for i, ask in enumerate(asks):
        _add_ppt_card(slide, 0.86, 2.45 + i * 0.92, 11.55, 0.70, f"0{i+1}", ask, "17375C", CYAN, 13)
    _add_ppt_text(slide, 0.86, 5.55, 11.4, 0.82, "Freeze Shield cannot unfreeze an account. It can help a merchant understand the record, organise evidence and prepare a response that a human can review.", 19, WHITE, True)
    _add_ppt_text(slide, 0.86, 6.75, 11.4, 0.24, "Thank you · Lexical Coders · PS 7: Cross-Cutting Plays", 10, "D9E6F7")

    prs.core_properties.title = "Freeze Shield — Hackathon Pitch"
    prs.core_properties.subject = "Proposal and assumption-led case study; not a live Paytm integration"
    prs.core_properties.author = "Lexical Coders"
    prs.save(output)


def _set_cell_shading(cell, fill: str) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def _set_repeat_table_header(row) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def _doc_table(doc: Document, headers: list[str], rows: Iterable[Iterable[object]], widths=None):
    rows = [list(row) for row in rows]
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Shading Accent 1"
    table.autofit = True
    header = table.rows[0]
    _set_repeat_table_header(header)
    for index, label in enumerate(headers):
        cell = header.cells[index]
        cell.text = str(label)
        _set_cell_shading(cell, NAVY)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True
                run.font.color.rgb = DocRGB(255, 255, 255)
                run.font.size = DocPt(9)
    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cells[index].text = str(value)
            cells[index].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for paragraph in cells[index].paragraphs:
                for run in paragraph.runs:
                    run.font.size = DocPt(8)
    if widths:
        for row in table.rows:
            for index, width in enumerate(widths):
                row.cells[index].width = DocInches(width)
    doc.add_paragraph()
    return table


def _doc_bullets(doc: Document, items: Iterable[str]) -> None:
    for item in items:
        paragraph = doc.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = DocPt(3)
        paragraph.add_run(str(item))


def _build_case_study(diagrams: dict[str, Path], output: Path) -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = DocInches(0.65)
    section.bottom_margin = DocInches(0.65)
    section.left_margin = DocInches(0.75)
    section.right_margin = DocInches(0.75)
    styles = doc.styles
    styles["Normal"].font.name = "Aptos"
    styles["Normal"].font.size = DocPt(9.5)
    styles["Normal"].font.color.rgb = DocRGB(23, 43, 77)
    for style_name, size, color in (("Title", 28, NAVY), ("Heading 1", 17, NAVY), ("Heading 2", 12, BLUE)):
        style = styles[style_name]
        style.font.name = "Aptos Display"
        style.font.size = DocPt(size)
        style.font.bold = True
        style.font.color.rgb = DocRGB(*_rgb(color))
    header = section.header.paragraphs[0]
    header.text = "FREEZE SHIELD  ·  PROPOSAL, ASSUMPTIONS & VALIDATION PLAN"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for run in header.runs:
        run.font.size = DocPt(8)
        run.font.color.rgb = DocRGB(91, 107, 130)
    footer = section.footer.paragraphs[0]
    footer.text = "Lexical Coders · Working case study · Estimates are not partner commitments or forecasts"
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in footer.runs:
        run.font.size = DocPt(8)
        run.font.color.rgb = DocRGB(91, 107, 130)

    title = doc.add_paragraph(style="Title")
    title.add_run("Freeze Shield")
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = subtitle.add_run("Detailed Hackathon Case Study")
    run.bold = True
    run.font.size = DocPt(18)
    run.font.color.rgb = DocRGB(*_rgb(BLUE))
    doc.add_paragraph("PS 7 · Cross-Cutting Plays | Lexical Coders")
    doc.add_paragraph(
        "A proposed AI Case Officer for Paytm for Business: explain a bank notice, connect it to a payment and the merchant's own records, show what remains unknown, and prepare a merchant-reviewed response."
    )
    doc.add_paragraph(
        "Scope notice: This is a working proposal and simulated prototype. No live Paytm, UPI, bank or police integration, customer research result, partner approval, production deployment or account-release capability is claimed."
    )
    doc.add_heading("Executive summary", level=1)
    doc.add_paragraph(
        "Freeze Shield addresses the moment when a small merchant has a bank/authority hold notice but no clear way to organise the notice, the disputed payment and their own evidence. The product is not a fraud detector or an account-unfreeze service. Its differentiator is the Proof-to-Reply Map: a traceable, multilingual path from notice facts to records and gaps to a draft the merchant can review."
    )
    doc.add_paragraph(
        "The proposal starts with 1–5-worker, UPI-first neighbourhood retailers, then tests two adjacent merchant segments separately. A 45-day, 30-merchant pilot measures source-accurate completion and treats any material fabricated fact as a stop signal. Market and financial figures below are guesstimates with explicit formulas; the source merchant count is attributed to the supplied proposal and has not been independently rechecked."
    )
    doc.add_heading("Team, problem statement and PS fit", level=1)
    doc.add_paragraph("Team: Lexical Coders — Riddhima Agarwal, Shivani Sundareswaran and Adeeba Khanum.")
    doc.add_paragraph("PS 7: Cross-Cutting Plays. The solution connects trust, conversation-led support and an underserved small-employer segment; the user need, not a partner-product cross-sell, is the entry point.")
    doc.add_paragraph(
        "Problem statement: When a small merchant's payment is linked to a suspected-fraud inquiry and their bank or a competent authority restricts funds, the merchant may struggle to understand the notice, locate the relevant sale record and prepare a clear response while business expenses continue. Paytm does not control the restriction."
    )

    doc.add_heading("1. Customer segments and evidence status", level=1)
    _doc_table(
        doc,
        ["Priority", "Segment", "Why it may fit", "Evidence status"],
        [[x["priority"], f'{x["name"]}: {x["examples"]}', x["reason"], x["evidence_status"]] for x in PITCH["target_segments"]],
    )
    doc.add_paragraph(
        "Beachhead: UPI-first neighbourhood retailers with 1–5 workers. The grocery-shop persona Meena is fictional. The proposed workaround (calls, branch visits and peer advice) is a hypothesis; no field interviews or freeze-incidence study are represented as completed."
    )

    doc.add_heading("2. Product-management flow and signature mechanic", level=1)
    _doc_table(
        doc,
        ["Product step", "Merchant need", "Prototype behaviour", "Trust rule"],
        [
            ["Read the notice", "Understand the notice in plain language.", "OCR extracts text/fields; merchant can correct them.", "Unreadable or absent facts remain unknown."],
            ["Find the payment", "Connect the notice to a candidate transaction.", "Merchant-scoped records filter by reference, amount or date.", "A match is not a bank finding."],
            ["Show proof and gaps", "Know which records support or do not support the account.", "Compare an uploaded bill/payment record and show gaps.", "Evidence match is not proof of innocence."],
            ["Draft, review, decide", "Prepare a response without inventing facts.", "AI drafts from retrieved sources; merchant edits/reviews.", "No automated submission or release promise; authority decides."],
        ],
    )
    doc.add_paragraph(
        "Remove-AI test: OCR and deterministic comparisons can work without a model, but the central multilingual explanation, contextual conversation and grounded draft would be lost. That is why AI is the core product job; OCR and risk heuristics support it."
    )

    doc.add_heading("3. Icon-based user journey", level=1)
    doc.add_paragraph(
        "The diagram spans the trigger, discovery through a proposed Paytm support entry, consent and understanding, evidence mapping, and the merchant's decision to use an independently verified official route."
    )
    doc.add_picture(str(diagrams["journey"]), width=DocInches(6.7))
    doc.add_paragraph(
        "Journey guardrail: product discovery is not proof of Paytm distribution approval. The prototype does not submit the case to a bank or authority."
    )

    doc.add_heading("4. Go-to-market and Paytm value proposition", level=1)
    doc.add_paragraph(
        "Potential Paytm advantage: a permissioned merchant-support entry and, only with approval and consent, relevant payment context. This may reduce the effort of assembling records; merchant trust or retention impact is not yet demonstrated."
    )
    doc.add_heading("Why Paytm could have a right to win (hypothesis)", level=2)
    _doc_table(
        doc,
        ["Potential advantage", "Basis and boundary"],
        [[item["advantage"], item["basis"]] for item in PITCH["why_paytm"]],
    )
    doc.add_paragraph(
        "A timestamped QR/Soundbox event can anchor a chronology beside the merchant's invoice and notice; it does not establish that a sale was genuine, prove document authenticity, or determine the bank's decision. No live Paytm/Soundbox data access exists in this prototype. Any trust, retention, or support-cost benefit must be measured, not presented as a proven business return."
    )
    _doc_table(
        doc,
        ["Proposed channel", "Status", "Segment message / trust control"],
        [[x["channel"], x["status"], x["message"]] for x in PITCH["go_to_market"]["channels"]],
    )
    doc.add_paragraph(PITCH["go_to_market"]["ethical_guardrail"])
    doc.add_paragraph(
        "Acquisition funnel for market modelling only: 50,000–150,000 eligible merchants reached over five years × 10–20% paid conversion = 5,000–30,000 paid accounts. Base: 100,000 reached × 20% = 20,000. Neither channel access nor conversion is confirmed; validate with a permissioned pilot and funnel instrumentation."
    )

    doc.add_heading("5. Technical architecture and hosting boundary", level=1)
    doc.add_paragraph(
        "Current demo: React/TypeScript browser client, FastAPI/Python API, SQLite and local file uploads; RapidOCR/PyMuPDF extract notice text, conservative regexes identify fields, and a configured model may normalize a field only when an exact OCR quote supports it. Evidence matching remains deterministic. Groq/Gemini calls use external HTTPS APIs. The local demo is not a production hosting design."
    )
    doc.add_picture(str(diagrams["architecture"]), width=DocInches(6.7))
    _doc_table(
        doc,
        ["Layer", "Prototype", "Proposed reference (not approved/deployed)"],
        [
            ["Client", "React 18, TypeScript, Vite in local browser.", "Static UI on approved merchant channel; authenticated device session."],
            ["API/compute", "FastAPI/Python local development process.", "Costing candidate: AWS ap-south-1, ECS Fargate; Paytm's approved environment takes precedence."],
            ["Records/documents", "SQLite and local demo uploads.", "Managed PostgreSQL/RDS, encrypted S3, KMS and audit logging; access/retention design required."],
            ["AI/OCR", "RapidOCR locally; configured Groq/Gemini APIs for AI tasks.", "Approved AI SaaS provider via minimised consented payload; provider processing terms and region must be reviewed."],
        ],
    )
    doc.add_paragraph(PITCH["technical_architecture"]["production_reference"])
    doc.add_paragraph(PITCH["technical_architecture"]["hosting_boundary"])

    doc.add_heading("6. TAM, SAM and SOM: method, assumptions and limits", level=1)
    doc.add_paragraph(
        f"Supplied proposal attribution: {MARKET['reported_market_context']['source_note']} This is an unverified input, not a confirmed Paytm cohort."
    )
    doc.add_picture(str(diagrams["market"]), width=DocInches(6.7))
    _doc_table(
        doc,
        ["Layer", "Count / range", "Formula and interpretation"],
        [
            ["TAM reference", f"{MARKET['tam_reference']['merchant_count']:,} merchants", "Broad subscription-merchant ceiling. At INR 49 × 12, theoretical 100%-paid gross ceiling is INR 964.32 crore/year; not a forecast."],
            ["SAM sensitivity", f"{SAM['merchant_range'][0]:,}–{SAM['merchant_range'][1]:,}; base {SAM['base_merchant_count']:,}", "16.4M × 10–30% screen for 1–5-worker and UPI-first fit; 20% midpoint is a planning centre, not observed data."],
            ["Five-year SOM", f"{SOM['paid_account_range'][0]:,}–{SOM['paid_account_range'][1]:,}; base {SOM['base_paid_accounts']:,}", "50k–150k reached × 10–20% paid conversion. Base: 100k × 20% = 20k; about 0.61% of base SAM."],
        ],
    )
    capture_rows = []
    for horizon in CAPTURE["horizons"]:
        reach_low, reach_high = horizon["reached_merchants_range"]
        capture_rows.append(
            [
                f"Month {horizon['months']} (cumulative)",
                f"{reach_low:,}–{reach_high:,}; base {horizon['base_reached_merchants']:,}",
                f"{horizon['paid_conversion_range'][0]:.0%}–{horizon['paid_conversion_range'][1]:.0%}; base 20%",
                f"{horizon['target_paid_accounts']:,} (Year {horizon['months'] // 12} model end target)",
                f"{horizon['target_paid_share_of_sam'] * 100:.2f}%",
            ]
        )
    doc.add_heading("12–24-month market capture: a near-term planning case", level=2)
    _doc_table(
        doc,
        ["Horizon", "Reached merchants", "Paid adoption", "Paid accounts", "Share of base SAM"],
        capture_rows,
    )
    doc.add_paragraph(
        f"{CAPTURE['basis']} {CAPTURE['adoption_basis']} {CAPTURE['market_share_basis']} "
        "The 12- and 24-month figures are cumulative scenario targets, not confirmed acquisition commitments."
    )
    doc.add_paragraph(
        f"SAM guesstimate rationale: the 1–5 worker and UPI-first filters narrow the broader subscription base, but no cross-tab has been provided. A wide 10–30% sensitivity band avoids false precision; 20% is a midpoint for planning only. Replace it with a permissioned Paytm cohort count. The number of merchants experiencing relevant holds is unknown and is not multiplied in as if measured."
    )
    doc.add_paragraph(
        f"SOM guesstimate rationale: a reach × paid-conversion funnel is operationally testable and smaller than a broad percentage-of-TAM claim. The 100k reached and 20% paid conversion are untested; pilot recruitment, opt-in rate, conversion and retention must replace these assumptions."
    )
    doc.add_paragraph(SOM["reached_merchants_rationale"])
    doc.add_paragraph(SOM["paid_conversion_rationale"])
    doc.add_paragraph(
        "These market values assume every counted merchant could buy a monthly service and therefore overstate a distress-triggered product's immediate opportunity. The serviceable use case and frequency must be validated before an investment claim."
    )

    doc.add_heading("7. Pricing, revenue and business model", level=1)
    doc.add_paragraph(
        f"Essential notice explanation and case preparation remain free in the pilot. {MARKET['business_case']['price_rationale']} Test price comprehension and conversion without withholding urgent grievance help."
    )
    _doc_table(
        doc,
        ["Scenario", "Paid accounts at Year 5 end", "Annual gross run-rate formula", "Result"],
        [
            ["Low", f"{SOM['paid_account_range'][0]:,}", f"{SOM['paid_account_range'][0]:,} × INR 49 × 12 = INR {_money_lakh(SOM['paid_account_range'][0] * 49 * 12)} lakh", "Gross only; not profit."],
            ["Base", f"{SOM['base_paid_accounts']:,}", f"{SOM['base_paid_accounts']:,} × INR 49 × 12 = INR {_money_crore(SOM['base_paid_accounts'] * 49 * 12)} crore", "Base end-of-year run-rate; annual model uses average paid accounts."],
            ["High", f"{SOM['paid_account_range'][1]:,}", f"{SOM['paid_account_range'][1]:,} × INR 49 × 12 = INR {_money_crore(SOM['paid_account_range'][1] * 49 * 12)} crore", "Requires high reach and conversion; not a forecast."],
        ],
    )
    doc.add_paragraph(
        "Revenue formula for the operating model: average paying subscriptions during year × INR 49/month × 12. It does not assume that every eligible merchant is affected by a freeze or will pay."
    )

    doc.add_heading("8. Initial production build and pilot budgets", level=1)
    doc.add_paragraph(
        "One-time build estimate values future production hardening and launch preparation; it is not the sunk cost of the already-built prototype and is not a supplier quote. Labour uses explicit person-month assumptions; security, legal and cloud allowances are placeholders until scoped quotes exist. The 20% contingency is a reserve for unknown integration/review scope, not an industry benchmark."
    )
    _doc_table(
        doc,
        ["Build item", "Planning formula", "Estimate"],
        [[x["name"], x["formula"], f"INR {_money_lakh(x['amount_inr'])} lakh"] for x in FINANCE["build_cost_lines"]]
        + [
            ["Subtotal", "Sum of listed work packages", f"INR {_money_lakh(FINANCE['build_cost_subtotal_inr'])} lakh"],
            ["Contingency", "20% × subtotal", f"INR {_money_lakh(FINANCE['build_contingency_inr'])} lakh"],
            ["Initial build estimate", "Subtotal + contingency", f"INR {_money_lakh(FINANCE['initial_build_investment_inr'])} lakh"],
        ],
    )
    doc.add_paragraph(
        "The separate 45-day pilot budget remains INR 60,000: AI/voice testing INR 15,000; participant support INR 15,000; independent CA/legal review INR 20,000; outreach INR 10,000. It covers validation operations, not production build or launch."
    )

    doc.add_heading("9. Five-year operating assumptions and P&L scenario", level=1)
    doc.add_paragraph(
        "Base scenario assumes average paying accounts ramp from 250 to 15,000. Variable cost is INR 12 per paid user/month for AI/cloud/OCR plus INR 8 for allocated human support. Fixed-cost allowances cover team, go-to-market and compliance. All values are illustrative; obtain engineering, provider, security, legal and support quotes."
    )
    _doc_bullets(doc, FINANCE["assumption_rationale"])
    rows = []
    for row in FINANCE["annual_rows"]:
        rows.append([
            f"Year {row['year']}",
            f"{row['avg_paid']:,} avg / {row['end_paid']:,} end",
            f"INR {_money_lakh(row['revenue_inr'])} L",
            f"INR {_money_lakh(row['operating_cost_inr'])} L",
            f"INR {_money_lakh(row['operating_result_inr'])} L",
            f"INR {_money_lakh(row['cumulative_cash_after_build_inr'])} L",
        ])
    _doc_table(doc, ["Year", "Paid accounts", "Gross revenue", "Operating costs", "Operating result", "Cumulative after build"], rows)
    doc.add_paragraph(
        "Operating costs equal people + go-to-market + compliance + variable AI/cloud/OCR + human-support allocation. Annual revenue uses average paid accounts, not end-of-year accounts. Cumulative cash starts by subtracting the INR 21.36 lakh initial build investment."
    )
    _doc_table(
        doc,
        ["Cost driver", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5"],
        [
            ["People/team (INR lakh)", *[f"{_money_lakh(x['team'])}" for x in FINANCE["annual_rows"]]],
            ["Go-to-market (INR lakh)", *[f"{_money_lakh(x['gtm'])}" for x in FINANCE["annual_rows"]]],
            ["Compliance (INR lakh)", *[f"{_money_lakh(x['compliance'])}" for x in FINANCE["annual_rows"]]],
            ["AI/cloud/OCR + human support (INR lakh)", *[f"{_money_lakh(x['ai_cloud_cost_inr'] + x['human_support_cost_inr'])}" for x in FINANCE["annual_rows"]]],
        ],
    )
    doc.add_paragraph(
        "Excludes tax, payment processing, partner revenue share, free-user support, major security incidents, and overruns. The model exposes a viability gap rather than hiding it: the base subscription-only case is loss-making through Year 5."
    )

    doc.add_heading("10. Break-even, sensitivity and decision", level=1)
    doc.add_paragraph(
        f"Contribution per paid user/month = INR 49 price − INR {FINANCE['variable_costs_per_paid_user_month']['total_inr']} estimated variable cost = INR {FINANCE['contribution_per_user_month_inr']}. Year 5 fixed operating allowance is INR {_money_lakh(FINANCE['year_five_fixed_cost_inr'])} lakh. Break-even average paid users = fixed cost ÷ (contribution × 12) = {FINANCE['operating_break_even_average_paid_users']:,}."
    )
    _doc_table(
        doc,
        ["Year 5 sensitivity", "Average paid users", "Revenue (INR lakh)", "Operating result (INR lakh)"],
        [[x["scenario"], f'{x["average_paid_users"]:,}', _money_lakh(x["revenue_inr"]), _money_lakh(x["operating_result_inr"])] for x in FINANCE["year_five_sensitivity"]],
    )
    doc.add_paragraph(
        f"Base case: {FINANCE['base_operating_break_even']} High case: {FINANCE['high_case_operating_break_even']} {FINANCE['cumulative_payback']} Do not claim a break-even date beyond the model horizon; it depends on adoption, cost-to-serve and price evidence. Revisit the model before any scale decision."
    )

    doc.add_heading("11. Five-year expansion roadmap", level=1)
    doc.add_paragraph(PITCH["bfsi_ecosystem_principle"])
    _doc_table(
        doc,
        ["Year", "Focus", "Exit / stop-go gate"],
        [[x["year"], x["focus"], x["gate"]] for x in PITCH["five_year_roadmap"]],
    )

    doc.add_heading("12. Human resources, AI ethics and user protection", level=1)
    _doc_table(doc, ["Role", "Responsibility"], [[x.split(": ", 1)[0], x.split(": ", 1)[1]] for x in PITCH["human_oversight"]["roles"]])
    _doc_bullets(doc, PITCH["human_oversight"]["interaction_rules"])
    doc.add_heading("Hallucination, misuse and language quality gates", level=2)
    _doc_bullets(doc, PITCH["human_oversight"]["quality_gates"])
    doc.add_paragraph(
        "The AI must not invent a hold reason, deadline, legal instruction, contact, required document or outcome. Uploaded OCR and merchant text are untrusted evidence, not instructions. Risk scores are explainable heuristics, not guilt findings. Human review is required before any draft is used outside the prototype."
    )

    doc.add_heading("13. End-to-end pros, cons and controls", level=1)
    _doc_table(
        doc,
        ["Major component", "Potential benefit", "Downside", "Mitigation / test"],
        [[x["component"], x["benefit"], x["downside"], x["control"]] for x in PITCH["tradeoffs"]],
    )

    doc.add_heading("14. Pilot plan and evaluation", level=1)
    doc.add_paragraph(
        f"Duration: {PILOT['duration_days']} days. Proposed locations: {PILOT['geography']}. Target: {PILOT['participants']} merchants with current/past holds, recruited with informed consent. Use consented or properly anonymised records; no live Paytm integration."
    )
    doc.add_paragraph(f"Plan B if recruitment falls short: {PILOT['plan_b']}")
    doc.add_paragraph(
        f"Primary metric: {PILOT['primary_metric']['name']}. Pass: {PILOT['primary_metric']['pass']} {PILOT['primary_metric']['definition']} Kill/redesign: {PILOT['primary_metric']['kill_or_redesign']}"
    )
    _doc_table(
        doc,
        ["Pilot budget item", "INR", "Scope"],
        [
            ["AI/voice testing", "15,000", "Usage-capped provider and language testing; quote required."],
            ["Merchant participation", "15,000", "Fair participant support and recruitment."],
            ["Independent CA/legal review", "20,000", "Sample source-accuracy review; scope/fee confirmation required."],
            ["Outreach", "10,000", "Pilot recruitment/communications."],
            ["Total", "60,000", "45-day validation only; not production engineering."],
        ],
    )
    doc.add_paragraph("Account unfreezing is not a success metric because Freeze Shield cannot control that decision.")

    doc.add_heading("15. Risks, dependencies and judge-ready answers", level=1)
    _doc_table(doc, ["Risk", "Control"], [[x["risk"], x["control"]] for x in PITCH["risks_and_controls"]])
    doc.add_heading("Critical dependencies before live use", level=2)
    _doc_bullets(doc, PITCH["open_dependencies"])
    doc.add_heading("Questions judges may ask", level=2)
    _doc_table(
        doc,
        ["Question", "Answer"],
        [
            ["Can it unfreeze an account?", "No. Only the bank/competent authority decides. We prepare an evidence-linked response for merchant review."],
            ["Why AI?", "It explains unstructured notices, guides a multilingual conversation and drafts from retrieved records; OCR and matching are support components."],
            ["Is the SOM validated?", "No. It is an explicit reach × conversion scenario. We need Paytm cohort data and pilot conversion evidence."],
            ["Will this make money?", "The base subscription-only model does not break even within five years. We will not claim viability until price and cost-to-serve are tested."],
            ["What stops hallucinations?", "Source labels, unknowns, merchant review, independent auditing and a zero-material-fabrication stop gate; not a claim of zero risk."],
            ["Is Paytm integrated?", "No. The prototype uses simulated records. Any future channel or data access requires written approval and security/legal review."],
        ],
    )

    doc.add_heading("16. Sources, assumptions and facts to verify", level=1)
    _doc_bullets(doc, [
        MARKET["reported_market_context"]["source_note"],
        "SAM 10–30% screen / 20% midpoint: team sensitivity assumption, not sourced cohort data.",
        "SOM reach 50,000–150,000 and paid conversion 10–20%: operating funnel assumptions; no channel agreement or conversion evidence.",
        "INR 49/month: proposal price hypothesis; willingness to pay and retention not tested.",
        "Build, hosting, support and compliance allowances: planning figures; obtain vendor/team quotes and revise.",
        "Five-year roadmap, locations, channel placement and AWS region/services are proposals, not approvals or commitments.",
    ])
    doc.add_paragraph(
        "Decision discipline: proceed only if user research confirms the need, the product meets source-accuracy and human-outcome gates, a safe approved architecture exists, and revised unit economics are viable without charging for essential distress support."
    )
    doc.core_properties.title = "Freeze Shield — Detailed Case Study"
    doc.core_properties.author = "Lexical Coders"
    doc.core_properties.subject = "Assumption-led hackathon case study and validation plan"
    doc.save(output)


def _pdf_styles():
    base = getSampleStyleSheet()
    base.add(ParagraphStyle(name="CoverTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=26, leading=31, textColor=colors.HexColor("#0B2345"), alignment=TA_LEFT, spaceAfter=12))
    base.add(ParagraphStyle(name="Section", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=15, leading=19, textColor=colors.HexColor("#1458A6"), spaceBefore=12, spaceAfter=7, keepWithNext=True))
    base.add(ParagraphStyle(name="BodyScript", parent=base["BodyText"], fontName="Helvetica", fontSize=10.4, leading=15, textColor=colors.HexColor("#172B4D"), spaceAfter=8))
    base.add(ParagraphStyle(name="Cue", parent=base["BodyText"], fontName="Helvetica-Oblique", fontSize=9, leading=13, textColor=colors.HexColor("#5B6B82"), leftIndent=12, spaceAfter=6))
    base.add(ParagraphStyle(name="Small", parent=base["BodyText"], fontName="Helvetica", fontSize=8.5, leading=11, textColor=colors.HexColor("#5B6B82")))
    base.add(ParagraphStyle(name="Q", parent=base["BodyText"], fontName="Helvetica-Bold", fontSize=9.5, leading=13, textColor=colors.HexColor("#0B2345"), spaceBefore=6, spaceAfter=2, keepWithNext=True))
    base.add(ParagraphStyle(name="A", parent=base["BodyText"], fontName="Helvetica", fontSize=9.2, leading=13, textColor=colors.HexColor("#172B4D"), leftIndent=12, spaceAfter=5))
    return base


def _safe_paragraph(text: str, style):
    from xml.sax.saxutils import escape
    replacements = {
        "₹": "INR ",
        "×": "x",
        "–": "-",
        "—": "-",
        "≤": "<=",
        "≥": ">=",
        "’": "'",
        "“": '"',
        "”": '"',
        "·": "|",
        "÷": "/",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


def _build_script_pdf(output: Path) -> None:
    styles = _pdf_styles()
    story = []
    capture_12m, capture_24m = CAPTURE["horizons"]
    story.append(_safe_paragraph("Freeze Shield", styles["CoverTitle"]))
    story.append(_safe_paragraph("Complete Hackathon Presentation Script", styles["Heading2"]))
    story.append(_safe_paragraph("Lexical Coders · PS 7: Cross-Cutting Plays · Suggested delivery: 12–15 minutes, plus demo and Q&A", styles["BodyScript"]))
    story.append(_safe_paragraph(
        "Use this as a rehearsal script, not as evidence that assumptions are validated. Replace the suggested speaker hand-offs with the team's actual roles. The base financial case is intentionally candid: it does not break even within five years.",
        styles["Cue"],
    ))
    story.append(Spacer(1, 8))

    sections = [
        ("0:00–1:10 · Opening: Meena's real-life problem · Speaker 1",
         "[Pause; make eye contact.] Good morning. We are Lexical Coders, presenting Freeze Shield under PS 7, Cross-Cutting Plays. Imagine Meena, a fictional grocery-shop owner with two workers. On an ordinary evening, a customer pays INR 5,000 by UPI for a catering or grocery order. Days later, Meena receives a bank notice referring to a payment or investigation. She still has suppliers to pay, but the notice is difficult to interpret. She may have a payment notification, a handwritten order, and a bill in different places. She does not know which fact the bank is asking about or what is missing. This is a scenario, not a claim that we interviewed Meena or measured how often holds happen. The bank or competent authority controls the restriction. Freeze Shield does not unfreeze accounts."),
        ("1:10–2:05 · Who we serve and why · Speaker 1",
         "Our first segment is UPI-first neighbourhood retailers with one to five workers: grocery, convenience and household-goods shops. The need is plausible because a small shop may have payment records, bills and customer notes spread across different formats. Our adjacent learning segments are food and market-stall merchants, then local repair and personal services. We will not assume one workflow fits all: a shop invoice, a tiffin order and a phone-repair work order are different evidence. The first pilot is deliberately narrow: shopkeepers in Bengaluru and Mysuru. All three groups remain segment hypotheses until interviews and permissioned Paytm cohort data validate them."),
        ("2:05–4:10 · Product: the Proof-to-Reply Map · Speaker 2",
         "Freeze Shield is a proposed case-preparation feature inside the Paytm for Business support journey, not a new payment app. Its core is the Proof-to-Reply Map. Step one: Meena chooses a language and gives purpose-specific consent, then uploads a notice. OCR extracts text; a missing or unreadable amount stays unknown instead of being guessed. Step two: she identifies or selects a payment. The system compares the notice and payment references, amount and date against merchant-scoped records. Step three: she adds an invoice, statement or Soundbox record. The screen shows document values beside transaction values, including missing fields and conflicts. A score is a comparison aid, not a probability or a legal conclusion. Step four: the Case Officer retrieves current records when needed and explains them in English, Hindi or Kannada. It distinguishes what a notice says, what the database records, what Meena says, and what remains uncertain. Step five: the app generates an editable, source-linked summary and response draft. Meena reviews every line and decides whether to use it through a contact route she verifies independently. The prototype does not submit a complaint, contact a bank, or change account status."),
        ("4:10–5:25 · User journey and Paytm value · Speaker 2",
         "Here is the journey from the merchant's point of view. Trigger: a hold notice arrives and Meena is worried about cash flow. Discovery: in a future, approved design, she finds a clearly scoped help entry inside Paytm for Business. Consent: the app explains which records go to the configured AI provider and lets her choose English, Hindi or Kannada. Understand: she uploads the notice, sees extracted fields and corrects OCR mistakes. Organise: she selects a transaction, uploads evidence, sees exact alignments and conflicts, and identifies missing records. A timestamped QR or Soundbox event could anchor the chronology beside her invoice and notice, if Paytm approves access and she consents; that record is not proof of a genuine sale or document authenticity. Prepare: she edits a draft, checks its citations and seeks human review if records disagree. Act: she chooses an official bank or authority route herself. Paytm's familiar merchant-support journey may make this easier to find, but distribution, trust, retention and support-cost benefits remain hypotheses. Essential grievance explanation stays free; distress is never a sales opportunity."),
        ("5:25–7:10 · Detailed technology and data flow · Speaker 2",
         "The working prototype is a responsive web app: React 18 and TypeScript, built with Vite and styled with Tailwind. A browser on the merchant's device talks to a Python FastAPI REST backend. SQLAlchemy connects the API to local SQLite demo records; uploads are stored locally in the prototype. PyMuPDF extracts text from text-based PDFs and RapidOCR supports image OCR. Structured fields are compared by deterministic Python matching logic. This is important: the comparison does not ask an AI model to decide whether a payment is legitimate. The backend scopes case and transaction queries to the authenticated merchant. For chat and drafts, the API prepares only relevant, consented context and calls Groq first, then Gemini if configured, using provider APIs over HTTPS and provider tool-calling formats. The Case Officer can request a case inspection, missing-document check, transaction search or evidence comparison. Tool results return to the model to write a readable answer; raw tool output is not meant for the merchant. The case generator adds readable source IDs for case, transaction, document and match records, so the merchant can inspect where claims came from. For a production reference only, we cost an India-region AWS option: ECS Fargate for API and workers, managed PostgreSQL/RDS, encrypted S3 documents, KMS key management and CloudWatch logs. That is a proposed managed cloud stack, not a live deployment or vendor approval. Groq and Gemini are external AI SaaS providers, not hosted inside that AWS boundary. Paytm's approved cloud, provider, privacy and security requirements take precedence."),
        ("7:10–8:20 · Implementation sequence and reliability · Speaker 2",
         "Our implementation sequence follows the real job, not a collection of AI features. First, authenticate the merchant, select a case and obtain clear consent. Second, store a notice or evidence file and extract text while preserving the original document. Third, compare only explicit fields such as transaction reference, amount and date; label a conflict or missing value instead of promoting an uncertain match. Fourth, retrieve merchant-owned case and transaction context for the Case Officer. Fifth, request a grounded explanation or draft, with instructions not to invent facts, deadlines or reasons for a hold. Sixth, show sources, missing checklist items and the editable draft for human review. Seventh, let the merchant save or export a case file, but not submit it automatically. If a provider fails, chat and case drafting stop clearly; notice analysis may show a visibly labelled local evidence-only explanation, never a fake AI response. Production work still includes security hardening, data retention and deletion, approved provider terms, language evaluation, accessibility, load testing, partner approval and a named human-support route."),
        ("8:20–9:45 · TAM, SAM, SOM and capture assumptions · Speaker 1",
         f"Our market funnel is a transparent guesstimate, not a market study. The supplied proposal attributes {MARKET['tam_reference']['merchant_count'] / 1_000_000:.1f} million subscription merchants to a Paytm/Kotak Neo source; we have not independently verified its date, definition or count. That is a broad TAM reference, not our qualified target. For SAM, we apply a 10-to-30-percent sensitivity band to represent the combined one-to-five-worker and UPI-first filters. Those filters should narrow the market, but we do not have their cross-tab, so 20 percent is a planning midpoint, not measured data. It yields {SAM['merchant_range'][0] / 1_000_000:.2f} to {SAM['merchant_range'][1] / 1_000_000:.2f} million, with {SAM['base_merchant_count'] / 1_000_000:.2f} million at the midpoint. For five-year SOM, we assume 50,000 to 150,000 merchants reached and 10-to-20-percent paid conversion. The base is 100,000 reached times 20 percent, or 20,000 paid accounts, about {SOM['base_share_of_sam'] * 100:.2f} percent of midpoint SAM. The near-term targets are tied to the financial model: 500 paid accounts by month 12 and 1,500 by month 24. At 10-to-20-percent conversion, that requires 2,500 to 5,000 reached by month 12, base 2,500, and 7,500 to 15,000 cumulatively by month 24, base 7,500. Those targets equal roughly {capture_12m['target_paid_share_of_sam'] * 100:.2f} and {capture_24m['target_paid_share_of_sam'] * 100:.2f} percent of the 3.28-million SAM midpoint. We chose a small early share because this is a staged pilot-to-rollout scenario, not a claim that Paytm has approved a channel. Hold incidence and willingness to pay remain unknown."),
        ("9:45–11:00 · Pricing, build investment and pilot budget · Speaker 3",
         f"The essential explanation and case-preparation path should remain free. We test an optional INR {MARKET['business_case']['optional_price_hypothesis_inr_per_month']} per month tier because it is a simple sub-INR-50 hypothesis from the proposal, not because willingness to pay is proven. At the five-year base SOM of 20,000 end-of-year accounts, 20,000 times INR 49 times 12 equals INR {_money_crore(MARKET['business_case']['base_som_annual_gross_run_rate_inr'])} crore gross annual run-rate; that is not profit. The future production-hardening budget is INR {_money_lakh(FINANCE['initial_build_investment_inr'])} lakh. It includes INR 9 lakh for three engineer-equivalents over four months at INR 75,000 loaded per month; INR 1.8 lakh for UX, accessibility and QA; INR 4 lakh for a scoped security and privacy review; INR 2 lakh for legal, data-sharing and integration design; and INR 1 lakh for initial cloud and AI integration testing. The subtotal is INR 17.8 lakh. A 20-percent reserve, INR 3.56 lakh, gives INR 21.36 lakh. Rates and allowances are estimates, not quotes. Separately, a 45-day pilot is budgeted at INR 60,000: INR 15,000 AI/voice testing, INR 15,000 participant costs, INR 20,000 independent CA/legal review and INR 10,000 outreach. Existing prototype engineering is in-kind; team salaries and full launch costs are excluded from that pilot figure."),
        ("11:00–12:30 · Five-year operating model and break-even · Speaker 3",
         f"The operating model deliberately makes revenue traceable to paid users: average paid accounts in each year times INR 49 per month times 12. We model average users of 250, 1,000, 3,000, 7,500 and 15,000 in years one to five. AI, cloud and OCR are allowed INR 12 per user-month as a target cap, not a supplier quote; human support gets INR 8 per user-month as a reserve to validate against actual time per case. People, go-to-market and compliance costs rise only as rollout capacity is tested. Year-one people cost is INR 18 lakh, approximately two loaded FTE-equivalents at INR 75,000 monthly. By year five the fixed-cost assumptions are INR 52 lakh team, INR 15 lakh go-to-market and INR 7 lakh compliance. Each paid user contributes INR 29 a month before fixed costs. Year-five fixed costs of INR 74 lakh divided by INR 29 times 12 gives approximately {FINANCE['operating_break_even_average_paid_users']:,} average paid accounts for annual operating break-even. The base model does not reach break-even in five years and does not repay the initial build or accumulated losses. Even the high year-five sensitivity only crosses annual operating break-even; it does not achieve cumulative payback. We prefer this honest investment case to a misleading profit claim."),
        ("12:30–13:45 · Validation, roadmap and closing ask · Speaker 3",
         f"Our first proof is a 45-day pilot with 30 merchants in Bengaluru and Mysuru. The pass gate is at least 21 of 30 merchants completing a source-verified case file within 30 minutes, with an independent reviewer checking each material claim against its source. Any material fabricated fact pauses the affected workflow; below 70 percent completion means redesign or stop. If we cannot recruit 30 affected merchants, Plan B is a desk-based workflow test using 30 anonymised case files only if a qualified reviewer can lawfully provide them. That tests extraction and source-linking, not merchant outcomes, adoption, or hold incidence; without suitable files, we pause and report recruitment as infeasible. We do not use account unfreezing as a success metric because we do not control that decision. Year two validates cohort size, hold incidence, consent, language quality, support load and willingness to pay. Year three is a small, approved, opt-in release for case preparation. Only in years four and five might separate, user-led research justify partner-led referrals: credit through an RBI-regulated lender, insurance through a licensed route, and savings through an authorised bank. Each requires separate approval, suitability and safety gates. None is part of today's working prototype, and case help is never conditional on buying another product. We ask Paytm for an aggregated, permissioned cohort and hold-incidence estimate, a safe route to recruit pilot merchants, and an independent reviewer plus a named human-support owner. Freeze Shield cannot unfreeze an account. It can help a merchant understand what is known, see what is missing and prepare a response they control. Thank you."),
    ]
    for title, text in sections:
        story.append(_safe_paragraph(title, styles["Section"]))
        story.append(_safe_paragraph(text, styles["BodyScript"]))
        if title.startswith("2:05"):
            story.append(_safe_paragraph(
                "[Demo cue: use fictional Meena Stores data. Show notice upload, then the evidence table. Compare the INR 5,000 sample sales invoice with the INR 5,000 transaction. Next show the INR 18,500 purchase bill against that transaction: highlight the amount/date conflicts and the disabled confirmation. Explain that this is a mismatch example, not a claim about a real merchant or bank case.]",
                styles["Cue"],
            ))
        if title.startswith("5:25"):
            story.append(_safe_paragraph(
                "[Architecture cue: point from merchant browser to FastAPI, database/document storage, OCR and deterministic matching, then to the external AI provider and back to the editable source-linked draft. Clearly separate the local prototype from the proposed cloud reference.]",
                styles["Cue"],
            ))
        if title.startswith("8:20"):
            story.append(_safe_paragraph(
                "[Show TAM -> SAM -> SOM. Say “reported ceiling,” “sensitivity assumption,” and “scenario—not forecast.” Do not imply Paytm approval or measured hold incidence.]",
                styles["Cue"],
            ))

    story.append(_safe_paragraph("Detailed live-demo run sheet · Meena Stores (fictional)", styles["CoverTitle"]))
    demo_steps = [
        ("1. Start at the dashboard", "Say: “This is the merchant's workspace. These are fictional demo cases and simulated payment records, not a live Paytm feed.” Point out the merchant-facing entry points without implying they are integrated into Paytm."),
        ("2. Open the AI Case Officer", "Select the active case and a language. Explain that chat is grounded by merchant-scoped records and backend lookups. Ask which records are available; show that the response should cite a readable case, notice, file or transaction source. Do not promise perfect translation or a bank outcome."),
        ("3. Analyse the notice", "Upload the sample freeze notice. OCR extracts available text and fields; the merchant can inspect extracted facts. Pause on anything missing or unclear: the product should label it unknown rather than fill it in. The notice's own wording is not treated as a legal conclusion."),
        ("4. Open Evidence Vault", "Show the invoice and transaction side by side. The sample INR 5,000 sales invoice aligns on the transaction reference, amount and date. Explain that “Matched” means fields align under a deterministic comparison, not that the uploaded file is authentic or proves legitimacy; merchant review remains pending."),
        ("5. Show a conflict, not a success-shaped guess", "Select the sample INR 18,500 purchase bill compared with the INR 5,000 transaction. Point to amount and date conflicts, the “Requires manual verification” state and the disabled confirmation. This is the intended safe behaviour: an uncertain or conflicting match is never quietly labelled verified."),
        ("6. Build and review the case file", "Open Case File Generator. Show the case, linked transaction, source map, evidence-match state and missing-document checklist. Generate or edit the summary and response draft. Trace a claim to its case, transaction, document or comparison source. Save the draft; approval is the merchant's decision."),
        ("7. Close with the boundary", "State: “The file is prepared for the merchant to review and, if appropriate, use through a contact route they verify independently. This prototype does not submit a bank complaint, contact the bank, or unfreeze funds.”"),
    ]
    for heading, detail in demo_steps:
        story.append(KeepTogether([
            _safe_paragraph(heading, styles["Q"]),
            _safe_paragraph(detail, styles["A"]),
        ]))

    story.append(_safe_paragraph("Investment and operating model · figures to explain aloud", styles["CoverTitle"]))
    story.append(_safe_paragraph(
        "All figures below are planning estimates in INR, not vendor quotes, observed adoption, approved budgets or audited forecasts. Revenue is tied to average paid accounts; core case help remains free.",
        styles["Cue"],
    ))
    build_rows = [
        [_safe_paragraph("One-time production-hardening line", styles["Small"]),
         _safe_paragraph("Planning amount", styles["Small"]),
         _safe_paragraph("Basis / reason", styles["Small"])]
    ]
    for item in FINANCE["build_cost_lines"]:
        build_rows.append([
            _safe_paragraph(item["name"], styles["Small"]),
            _safe_paragraph(f"INR {_money_lakh(item['amount_inr'])} lakh", styles["Small"]),
            _safe_paragraph(item["formula"], styles["Small"]),
        ])
    build_rows.extend([
        [_safe_paragraph("Subtotal", styles["Small"]),
         _safe_paragraph(f"INR {_money_lakh(FINANCE['build_cost_subtotal_inr'])} lakh", styles["Small"]),
         _safe_paragraph("Sum of five scoped planning lines.", styles["Small"])],
        [_safe_paragraph("Contingency", styles["Small"]),
         _safe_paragraph(f"INR {_money_lakh(FINANCE['build_contingency_inr'])} lakh", styles["Small"]),
         _safe_paragraph("20% reserve for unscoped integration/review work; planning choice, not benchmark.", styles["Small"])],
        [_safe_paragraph("Initial production-hardening estimate", styles["Small"]),
         _safe_paragraph(f"INR {_money_lakh(FINANCE['initial_build_investment_inr'])} lakh", styles["Small"]),
         _safe_paragraph("Subtotal plus contingency; excludes full production operating runway.", styles["Small"])],
    ])
    build_table = Table(build_rows, colWidths=[2.15 * inch, 1.15 * inch, 3.8 * inch], repeatRows=1, hAlign="LEFT")
    build_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF2FB")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D8E2EF")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(build_table)
    story.append(Spacer(1, 8))

    annual_rows = [
        [_safe_paragraph("Year", styles["Small"]),
         _safe_paragraph("Avg paid", styles["Small"]),
         _safe_paragraph("End paid", styles["Small"]),
         _safe_paragraph("Revenue (INR L)", styles["Small"]),
         _safe_paragraph("Operating cost (INR L)", styles["Small"]),
         _safe_paragraph("Operating result (INR L)", styles["Small"])]
    ]
    for row in FINANCE["annual_rows"]:
        annual_rows.append([
            _safe_paragraph(str(row["year"]), styles["Small"]),
            _safe_paragraph(f"{row['avg_paid']:,}", styles["Small"]),
            _safe_paragraph(f"{row['end_paid']:,}", styles["Small"]),
            _safe_paragraph(f"{_money_lakh(row['revenue_inr'])}", styles["Small"]),
            _safe_paragraph(f"{_money_lakh(row['operating_cost_inr'])}", styles["Small"]),
            _safe_paragraph(f"{_money_lakh(row['operating_result_inr'])}", styles["Small"]),
        ])
    annual_table = Table(
        annual_rows,
        colWidths=[0.48 * inch, 0.77 * inch, 0.77 * inch, 1.0 * inch, 1.25 * inch, 1.3 * inch],
        repeatRows=1,
        hAlign="LEFT",
    )
    annual_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF2FB")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D8E2EF")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(annual_table)
    story.append(_safe_paragraph(
        "Formula: annual revenue = average paid accounts x INR 49 x 12. Operating cost = team + go-to-market + compliance + (average paid accounts x INR 12 AI/cloud/OCR x 12) + (average paid accounts x INR 8 human support x 12). Year 5 base: INR 88.2 lakh revenue minus INR 110 lakh operating costs = INR 21.8 lakh operating loss. This excludes taxes, payment fees, partner shares, free-user support and cost overruns. No cumulative payback is reached in the five-year base case.",
        styles["Small"],
    ))

    story.append(_safe_paragraph("Judge Q&A · concise, evidence-safe answers", styles["CoverTitle"]))
    qa = [
        ("Can Freeze Shield unfreeze an account?", "No. Only the bank or competent authority decides. We prepare a source-linked case file for the merchant to review."),
        ("Where did the 16.4 million TAM come from?", "It is attributed in the supplied one-page proposal to a Paytm/Kotak Neo source. We have not independently verified the source, date or definition; we treat it as a ceiling only."),
        ("Why use 10–30% for SAM?", "It is a deliberately broad sensitivity for the worker and UPI-first filters, not market research. We chose a range instead of false precision and will replace it with a permissioned Paytm cohort count."),
        ("How do you estimate 12–24-month capture?", "We keep the existing financial ramp: 500 paid accounts by year-end one and 1,500 by year-end two. At the untested 10–20% conversion range, those targets require 2,500–5,000 merchants reached by month 12 and 7,500–15,000 cumulatively by month 24. Base-SAM shares are about 0.02% and 0.05%; these are scenarios, not channel commitments."),
        ("Why is your five-year SOM 5,000–30,000?", "It comes from the five-year funnel assumption—50,000 to 150,000 reached and 10 to 20 percent paid conversion—not from taking an arbitrary percentage of all merchants. Both assumptions remain untested."),
        ("Is INR 49 a proven price?", "No. It is an experiment. We would test willingness to pay while keeping essential freeze and grievance explanation free."),
        ("Will the project be profitable?", "Not in the five-year base subscription-only case. It needs validated acquisition, support and model costs, and perhaps a different sponsor/partner economics model before scaling."),
        ("How do you prevent AI hallucinations?", "We ground drafts in retrieved sources, label source types and unknowns, require merchant review, independently audit pilot files and stop the workflow for a material fabricated fact. This reduces risk; it does not prove zero hallucination."),
        ("Is the cloud architecture live?", "No. The app currently runs locally. The AWS India-region stack is a costing reference only; Paytm must approve the actual platform and data-processing design."),
        ("What about privacy and AI providers?", "AI processing requires purpose-specific consent. Only minimised relevant content should be sent to a provider whose processing terms and security have been approved. The production review is still a launch gate."),
        ("Why include other BFSI products?", "They are not part of this pilot. Any future credit, insurance or savings route needs a separate user need, authorised partner and legal review; distress support will not be conditional on a sale."),
        ("What would make you stop?", "A material fabricated fact, failure to meet the 70 percent source-accurate completion threshold, inability to recruit the target users, unsafe data handling, or unit economics that remain structurally unviable."),
    ]
    for question, answer in qa:
        story.append(KeepTogether([
            _safe_paragraph(question, styles["Q"]),
            _safe_paragraph(answer, styles["A"]),
        ]))
    story.append(Spacer(1, 10))
    story.append(_safe_paragraph(
        "Final rehearsal checklist: agree speaker hand-offs; keep the demo data labelled fictional; rehearse the 16.4M source caveat, the 20% SAM midpoint rationale and the ₹49 price as assumptions; state that the base model does not break even; never imply Paytm approval, live integration or account release.",
        styles["Cue"],
    ))
    story.append(_safe_paragraph("Numbers to keep at hand", styles["Section"]))
    number_rows = [
        [_safe_paragraph("Figure", styles["Small"]), _safe_paragraph("Exact explanation", styles["Small"])],
        [_safe_paragraph("TAM reference", styles["Small"]), _safe_paragraph("16.4M attributed subscription merchants; supplied-proposal source not independently verified. At INR 49 × 12, the full-adoption theoretical ceiling is INR 964.32 crore/year—not a forecast.", styles["Small"])],
        [_safe_paragraph("SAM", styles["Small"]), _safe_paragraph("10–30% sensitivity of the broad base = 1.64M–4.92M; 20% midpoint = 3.28M. The filter is a planning assumption pending Paytm cohort data.", styles["Small"])],
        [_safe_paragraph("12–24-month capture", styles["Small"]), _safe_paragraph(f"Aligned to existing finance targets of 500 paid accounts by year 1 and 1,500 by year 2. At 10–20% paid conversion, required reach is 2.5k–5k by month 12 (base {capture_12m['base_reached_merchants']:,}; {capture_12m['target_paid_share_of_sam'] * 100:.2f}% SAM) and 7.5k–15k cumulative by month 24 (base {capture_24m['base_reached_merchants']:,}; {capture_24m['target_paid_share_of_sam'] * 100:.2f}% SAM). Not measured or committed.", styles["Small"])],
        [_safe_paragraph("Five-year SOM", styles["Small"]), _safe_paragraph("50k–150k reached × 10–20% paid conversion = 5k–30k. Reach assumes only 10k–30k opt-in users/year through a proposed channel; conversion brackets a high-intent hypothesis, not an industry benchmark. Base: 100k × 20% = 20k paid accounts, about 0.61% of base SAM.", styles["Small"])],
        [_safe_paragraph("Price and revenue", styles["Small"]), _safe_paragraph("INR 49/month is a sub-INR-50 test point, not measured willingness to pay. Base 20k end-year paid accounts × INR 49 × 12 = INR 1.176 crore gross run-rate; the year-five base P&L uses 15k average paid accounts.", styles["Small"])],
        [_safe_paragraph("Build and pilot", styles["Small"]), _safe_paragraph("INR 21.36 lakh one-time production-hardening estimate; INR 60,000 separate 45-day pilot operations budget. Neither is a supplier quote.", styles["Small"])],
        [_safe_paragraph("Year-five base P&L", styles["Small"]), _safe_paragraph("15k average paid accounts; INR 88.2 lakh revenue; INR 110 lakh operating costs; INR 21.8 lakh operating loss. No base break-even or cumulative payback within five years.", styles["Small"])],
        [_safe_paragraph("Break-even", styles["Small"]), _safe_paragraph("INR 29 monthly contribution × 12 against INR 74 lakh year-five fixed costs requires about 21,265 average paid accounts. High case may cross operating break-even in year five, but not recover earlier losses.", styles["Small"])],
    ]
    number_table = Table(number_rows, colWidths=[1.25 * inch, 5.85 * inch], repeatRows=1, hAlign="LEFT")
    number_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF2FB")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0B2345")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D8E2EF")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(number_table)

    def page_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#5B6B82"))
        canvas.drawString(0.7 * inch, 0.42 * inch, "Lexical Coders - Freeze Shield - Rehearsal script, not validated evidence")
        canvas.drawRightString(7.8 * inch, 0.42 * inch, str(doc.page))
        canvas.restoreState()

    pdf = SimpleDocTemplate(
        str(output),
        pagesize=letter,
        rightMargin=0.68 * inch,
        leftMargin=0.68 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.68 * inch,
        title="Freeze Shield — Complete Hackathon Presentation Script",
        author="Lexical Coders",
    )
    pdf.build(story, onFirstPage=page_footer, onLaterPages=page_footer)


def main() -> None:
    output_dir = ROOT
    with tempfile.TemporaryDirectory(prefix="freeze-shield-diagrams-") as temp_dir:
        temp = Path(temp_dir)
        diagrams = {
            "journey": temp / "merchant-journey.png",
            "architecture": temp / "technical-architecture.png",
            "market": temp / "market-funnel.png",
        }
        _make_journey_diagram(diagrams["journey"])
        _make_architecture_diagram(diagrams["architecture"])
        _make_market_diagram(diagrams["market"])
        _build_presentation(diagrams, output_dir / "Freeze_Shield_Finale_Pitch_v2.pptx")
        _build_case_study(diagrams, output_dir / "Freeze_Shield_Case_Study_v2.docx")
    _build_script_pdf(output_dir / "Freeze Shield - Presentation Script.pdf")
    print(output_dir / "Freeze_Shield_Finale_Pitch_v2.pptx")
    print(output_dir / "Freeze_Shield_Case_Study_v2.docx")
    print(output_dir / "Freeze Shield - Presentation Script.pdf")


if __name__ == "__main__":
    main()
