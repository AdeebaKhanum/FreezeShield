import io
import json
from datetime import datetime
from typing import Any, Dict, List
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#0F294A")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
AMBER_BG = colors.HexColor("#FEF3C7")
AMBER_BORDER = colors.HexColor("#D97706")


def _safe_text(value: Any) -> str:
    text = "Not provided" if value is None or value == "" else str(value)
    text = (
        text.replace("₹", "INR ")
        .replace("—", "-")
        .replace("–", "-")
        .replace("’", "'")
        .replace("“", '"')
        .replace("”", '"')
    )
    return escape(text)


def build_case_file_pdf(report: Dict[str, Any]) -> bytes:
    """
    Builds a professionally formatted Case File PDF containing all 12 required sections
    plus an explicit merchant-prepared evidence disclaimer.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Freeze Shield Case File - {report.get('case_ref', '')}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "FSTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=NAVY,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "FSSubtitle",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=SLATE,
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "FSSection",
        parent=styles["Heading2"],
        fontSize=11.5,
        textColor=NAVY,
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "FSBody",
        parent=styles["Normal"],
        fontSize=9.2,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
    )
    disclaimer_style = ParagraphStyle(
        "FSDisclaimer",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#78350F"),
    )

    story: List[Any] = []

    # Header
    story.append(Paragraph("FREEZE SHIELD - MERCHANT EVIDENCE CASE FILE", title_style))
    story.append(
        Paragraph(
            f"Case Reference: <b>{_safe_text(report.get('case_ref'))}</b> &nbsp;|&nbsp; "
            f"Status: <b>{_safe_text(report.get('status'))}</b> &nbsp;|&nbsp; "
            f"Generated: {datetime.now().strftime('%d %b %Y, %H:%M IST')}",
            subtitle_style,
        )
    )

    # Disclaimer Box
    disclaimer_tbl = Table(
        [
            [
                Paragraph(
                    "<b>IMPORTANT DISCLAIMER:</b> This document is a merchant-prepared evidence summary "
                    "generated using Freeze Shield to assist with bank/authority review. It is <b>not</b> an "
                    "official bank, Paytm, or police document. Freeze Shield does not unfreeze accounts or "
                    "adjudicate investigations. Statements are traceable to uploaded documents or merchant-provided inputs.",
                    disclaimer_style,
                )
            ]
        ],
        colWidths=[174 * mm],
    )
    disclaimer_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), AMBER_BG),
                ("BOX", (0, 0), (-1, -1), 0.75, AMBER_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(disclaimer_tbl)
    story.append(Spacer(1, 6))

    def add_kv_table(title: str, rows: List[List[str]]):
        story.append(Paragraph(title, section_style))
        data = [
            [
                Paragraph(f"<b>{_safe_text(k)}</b>", body_style),
                Paragraph(_safe_text(v), body_style),
            ]
            for k, v in rows
        ]
        tbl = Table(data, colWidths=[52 * mm, 122 * mm])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(tbl)

    # 1. Merchant Details & 2. Case Reference
    m = report.get("merchant", {})
    add_kv_table(
        "1. Merchant Details & Case Reference",
        [
            ["Case Reference", report.get("case_ref", "")],
            ["Business Name", m.get("business_name", "")],
            ["Proprietor / Owner", m.get("owner_name", "")],
            ["Category & Location", f"{m.get('category', '')} — {m.get('city', '')}, {m.get('state', '')}"],
            ["Phone / Email", f"{m.get('phone', '')} | {m.get('email', '')}"],
            ["Bank & Masked A/c", f"{m.get('bank_name', '')} ({m.get('masked_bank_account', '')})"],
            ["UPI Handle", m.get("upi_id", "")],
        ],
    )

    # 3. Relevant Transaction Details
    t = report.get("transaction") or {}
    add_kv_table(
        "2. Relevant Transaction Details (Simulated Paytm-Style Record)",
        [
            ["Transaction ID", t.get("txn_ref", "Not linked")],
            ["Date & Time", str(t.get("timestamp", "N/A"))[:19]],
            ["Amount", f"INR {t.get('amount', 0):,.2f}" if t.get("amount") else "N/A"],
            ["Payer Identifier", f"{t.get('payer_name') or ''} ({t.get('payer_id', 'N/A')})"],
            ["Payment Method", t.get("payment_method", "N/A")],
        ],
    )

    # 4. Freeze Notice Information
    notice = report.get("freeze_notice") or {}
    add_kv_table(
        "3. Freeze Notice Information (Extracted from Uploaded Notice)",
        [
            ["Bank Name", notice.get("bank_name") or report.get("bank_name")],
            ["Notice Reference", notice.get("notice_ref") or report.get("notice_ref")],
            ["Masked Account", notice.get("account_identifier") or m.get("masked_bank_account")],
            ["Notice Date", notice.get("notice_date")],
            ["Amount Involved", notice.get("amount_involved") or (f"INR {report.get('freeze_amount'):,.2f}" if report.get("freeze_amount") else None)],
            ["Investigating Authority", notice.get("authority") or report.get("authority_name")],
            ["Stated Reason", notice.get("reason")],
        ],
    )

    # 5. Timeline of Events
    story.append(Paragraph("4. Timeline of Events", section_style))
    timeline = report.get("timeline", [])
    if timeline:
        tl_rows = [[
            Paragraph("<b>Timestamp</b>", body_style),
            Paragraph("<b>Actor</b>", body_style),
            Paragraph("<b>Event</b>", body_style),
        ]]
        for ev in timeline:
            sim_tag = " [DEMO]" if ev.get("is_simulated") else ""
            event_title = _safe_text(f"{ev.get('title', '')}{sim_tag}")
            tl_rows.append([
                Paragraph(_safe_text(str(ev.get("created_at", ""))[:16]), body_style),
                Paragraph(_safe_text(f"{ev.get('actor_name', '')} ({ev.get('actor_role', '')})"), body_style),
                Paragraph(
                    f"<b>{event_title}</b>: "
                    f"{_safe_text(ev.get('description', ''))}",
                    body_style,
                ),
            ])
        tl_tbl = Table(tl_rows, colWidths=[32 * mm, 42 * mm, 100 * mm])
        tl_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tl_tbl)
    else:
        story.append(Paragraph("No timeline events recorded yet.", body_style))

    # 6 & 7. Supporting Documents & Matching Results
    story.append(Paragraph("5. Supporting Documents & Transaction Matching Results", section_style))
    matches = report.get("evidence_matches", [])
    if matches:
        m_rows = [[
            Paragraph("<b>Document</b>", body_style),
            Paragraph("<b>Status</b>", body_style),
            Paragraph("<b>Score</b>", body_style),
            Paragraph("<b>Explanation</b>", body_style),
        ]]
        for em in matches:
            m_rows.append([
                Paragraph(_safe_text(em.get("document_name", "")), body_style),
                Paragraph(_safe_text(f"{em.get('match_status', '')} ({em.get('merchant_confirmed', 'pending')})"), body_style),
                Paragraph(_safe_text(f"{em.get('match_score', 0)}/100"), body_style),
                Paragraph(_safe_text(em.get("explanation", "")), body_style),
            ])
        m_tbl = Table(m_rows, colWidths=[38 * mm, 36 * mm, 18 * mm, 82 * mm])
        m_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(m_tbl)
    else:
        story.append(Paragraph("No evidence matching records available yet.", body_style))

    # 8. Missing Information
    story.append(Paragraph("6. Missing Information & Pending Items", section_style))
    missing = report.get("missing_info", [])
    if missing:
        for item in missing:
            story.append(Paragraph(f"- {_safe_text(item)}", body_style))
    elif any(not item.get("collected") for item in report.get("checklist", [])):
        story.append(Paragraph("See the checklist below for pending documents.", body_style))
    else:
        story.append(Paragraph("No critical missing items flagged.", body_style))

    # 9. Merchant Explanation
    story.append(Paragraph("7. Merchant's Explanation (Merchant-Provided)", section_style))
    story.append(Paragraph(_safe_text(report.get("merchant_explanation") or "Not yet provided by merchant."), body_style))

    # 10. AI-Generated Case Summary
    story.append(Paragraph("8. AI-Generated Case Summary (Traceable to Records)", section_style))
    story.append(Paragraph(_safe_text(report.get("ai_summary") or "Summary not yet generated."), body_style))

    # 11. Suggested Response Draft
    story.append(Paragraph("9. Suggested Bank Response Draft", section_style))
    draft_html = _safe_text(report.get("suggested_response_draft") or "Draft not yet generated.").replace("\n", "<br/>")
    story.append(Paragraph(draft_html, body_style))

    # 12. Supporting Document Checklist
    story.append(Paragraph("10. Supporting Document Checklist", section_style))
    for item in report.get("checklist", []):
        mark = "[COLLECTED]" if item.get("collected") else "[PENDING]"
        story.append(Paragraph(f"{mark} {_safe_text(item.get('label', ''))}", body_style))

    doc.build(story)
    return buffer.getvalue()
