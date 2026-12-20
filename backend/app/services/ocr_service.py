import io
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import fitz  # PyMuPDF
from PIL import Image

from app.core.security import mask_account_number

logger = logging.getLogger(__name__)

_rapid_ocr_instance = None


def _get_rapid_ocr():
    global _rapid_ocr_instance
    if _rapid_ocr_instance is None:
        try:
            from rapidocr_onnxruntime import RapidOCR

            _rapid_ocr_instance = RapidOCR()
        except Exception as exc:
            logger.warning("RapidOCR unavailable: %s", exc)
            _rapid_ocr_instance = False
    return _rapid_ocr_instance if _rapid_ocr_instance is not False else None


def _ocr_image_bytes_with_confidence(
    image_bytes: bytes,
) -> Tuple[str, str, List[Tuple[str, Optional[float]]]]:
    ocr = _get_rapid_ocr()
    if ocr is not None:
        try:
            img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            result, _ = ocr(img)
            if result:
                lines = []
                for item in result:
                    if len(item) < 2 or not item[1]:
                        continue
                    try:
                        confidence = float(item[2])
                    except (IndexError, TypeError, ValueError):
                        confidence = None
                    if confidence is not None:
                        confidence = max(0.0, min(1.0, confidence))
                    lines.append((str(item[1]), confidence))
                return "\n".join(line for line, _ in lines), "rapidocr-onnxruntime", lines
            return "", "rapidocr-onnxruntime", []
        except Exception as exc:
            logger.warning("RapidOCR failed on image: %s", exc)

    return "", "none", []


def _ocr_image_bytes(image_bytes: bytes) -> Tuple[str, str]:
    text, engine, _ = _ocr_image_bytes_with_confidence(image_bytes)
    return text, engine


def extract_document_text(
    file_path: Path, mime_type: str
) -> Tuple[str, str, List[Tuple[str, Optional[float]]]]:
    """
    Extract text from PDF (PyMuPDF + RapidOCR fallback for scanned pages),
    images (RapidOCR), or plain text files.
    Returns extracted text, engine name, and source-line confidence.
    """
    suffix = file_path.suffix.lower()

    if suffix == ".txt" or mime_type.startswith("text/"):
        text = file_path.read_text(encoding="utf-8", errors="replace")
        text = text.strip()
        return text, "plain-text", [(line, 1.0) for line in text.splitlines() if line.strip()]

    if suffix == ".pdf" or mime_type == "application/pdf":
        text_parts: List[str] = []
        source_lines: List[Tuple[str, Optional[float]]] = []
        engine_used = "pymupdf"
        try:
            with fitz.open(str(file_path)) as doc:
                for page in doc:
                    page_text = (page.get_text("text") or "").strip()
                    if len(page_text) >= 25:
                        text_parts.append(page_text)
                        source_lines.extend(
                            (line, 1.0) for line in page_text.splitlines() if line.strip()
                        )
                    else:
                        # Scanned/image-only PDF page -> render to PNG & run RapidOCR
                        pix = page.get_pixmap(dpi=200)
                        ocr_txt, ocr_eng, ocr_lines = _ocr_image_bytes_with_confidence(
                            pix.tobytes("png")
                        )
                        if ocr_txt:
                            text_parts.append(ocr_txt)
                            source_lines.extend(ocr_lines)
                            engine_used = f"pymupdf+{ocr_eng}"
        except Exception as exc:
            logger.error("PDF extraction failed for %s: %s", file_path, exc)
            return "", "pymupdf-error", []
        return "\n\n".join(text_parts).strip(), engine_used, source_lines

    if suffix in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff") or mime_type.startswith("image/"):
        raw = file_path.read_bytes()
        text, eng, source_lines = _ocr_image_bytes_with_confidence(raw)
        return text.strip(), eng, source_lines

    return "", "unsupported", []


def extract_text_from_file(file_path: Path, mime_type: str) -> Tuple[str, str]:
    text, engine, _ = extract_document_text(file_path, mime_type)
    return text, engine


@dataclass
class ExtractedFieldsResult:
    fields: Dict[str, Optional[str]] = field(default_factory=dict)
    masked_keys: List[str] = field(default_factory=list)
    missing_fields: List[str] = field(default_factory=list)
    confidences: Dict[str, float] = field(default_factory=dict)


def _first_match(pattern: str, text: str, flags: int = re.IGNORECASE) -> Optional[str]:
    m = re.search(pattern, text, flags)
    if m:
        val = m.group(1).strip()
        return val if val else None
    return None


def _normalize_for_match(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def estimate_field_confidence(
    field_name: str,
    value: Optional[str],
    source_lines: Optional[List[Tuple[str, Optional[float]]]],
) -> float:
    if not value:
        return 0.0
    expected = _normalize_for_match(value)
    if field_name == "account_identifier":
        expected = re.sub(r"\D", "", value)[-4:]
    if not expected:
        return 0.0

    matching_scores = []
    for line, score in source_lines or []:
        normalized_line = _normalize_for_match(line)
        matched = expected in normalized_line
        if not matched and field_name == "amount_involved":
            digits = re.sub(r"\D", "", value)
            matched = bool(digits and digits in re.sub(r"\D", "", line))
        if matched:
            matching_scores.append(1.0 if score is None else score)
    if matching_scores:
        return sum(matching_scores) / len(matching_scores)
    return 0.0


def extract_structured_fields(
    text: str,
    doc_type: str,
    source_lines: Optional[List[Tuple[str, Optional[float]]]] = None,
) -> ExtractedFieldsResult:
    """
    Deterministic regex/heuristic field extraction.
    Never fabricates missing fields: returns None for anything not found.
    """
    if doc_type == "freeze_notice":
        bank_name = _first_match(
            r"(?im)^\s*(?:Bank\s*Name|Issued\s*By)\s*[:\-]\s*([^\n\r]+)", text
        )
        if not bank_name:
            m = re.search(
                r"(?im)^\s*([A-Z][A-Za-z&.\s]{1,55}?\b(?:Payments Bank|Co-operative Bank|Bank))\s*(?:[-|:]|$)",
                text,
            )
            bank_name = m.group(1).strip() if m else None

        notice_ref = _first_match(
            r"(?:Notice\s*(?:No|Number|Ref(?:erence)?)|Ref(?:erence)?\s*(?:No|Number|ID)|Case\s*(?:No|ID))\.?\s*[:#.\-]?\s*([A-Z0-9][A-Z0-9\-\/ \t]+)",
            text,
        )
        if notice_ref:
            notice_ref = re.sub(r"\s+", "", notice_ref)
        raw_acct = _first_match(
            r"(?:Account\s*(?:No|Number|ID)|A/c\s*(?:No)?)\s*[:\-]\s*([X0-9\-\s]{6,24})",
            text,
        )
        masked_acct = mask_account_number(raw_acct) if raw_acct else None

        notice_date = _first_match(
            r"(?:Notice\s*Date|Date\s*of\s*Notice|Date|Dated)\s*[:\-]\s*([0-9]{1,2}[\/\-\s][A-Za-z0-9]{2,9}[\/\-\s][0-9]{2,4}|[0-9]{4}-[0-9]{2}-[0-9]{2})",
            text,
        )
        amount_involved = _first_match(
            r"(?:Disputed\s*Amount|Lien\s*Amount|Hold\s*Amount|Amount\s*Involved|Amount)\s*[:\-]?\s*(?:INR|Rs\.?|₹)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
            text,
        )
        if amount_involved:
            amount_involved = f"₹{amount_involved}"

        txn_ref = _first_match(
            r"(?:Transaction\s*(?:ID|Ref(?:erence)?)|UTR\s*(?:No)?|UPI\s*Ref(?:erence)?|RRN)\s*[:#.\-]?\s*([A-Z0-9][A-Z0-9\- \t]+)",
            text,
        )
        if txn_ref:
            txn_ref = re.sub(r"\s+", "", txn_ref)
        authority = _first_match(
            r"(?:Investigating\s*(?:Agency|Authority)|Authority|Police\s*Station|Cyber\s*Cell|Complainant\s*Agency)\s*[.:#\-]?\s*([^\n\r]+)",
            text,
        )
        reason = _first_match(
            r"(?:Reason(?:\s*for\s*(?:Hold|Freeze))?|Grounds|Subject)\s*[:\-]\s*([^\n\r]+)",
            text,
        )
        required_docs = _first_match(
            r"(?:Required\s*Documents|Documents\s*Required|Please\s*Submit)\s*[:.:#\-]?[ \t]*([^\n\r]+)",
            text,
        )
        contact_instructions = _first_match(
            r"(?:Contact(?:\s*Details|\s*Instructions)?|Response\s*Instructions|Reply\s*To|Email)\s*[:.:#\-]?\s*([^\n\r]+)",
            text,
        )

        fields = {
            "bank_name": bank_name,
            "notice_ref": notice_ref,
            "account_identifier": masked_acct,
            "notice_date": notice_date,
            "amount_involved": amount_involved,
            "transaction_ref": txn_ref,
            "authority": authority,
            "reason": reason,
            "required_documents": required_docs,
            "contact_instructions": contact_instructions,
        }
        missing = [k for k, v in fields.items() if not v]
        return ExtractedFieldsResult(
            fields=fields,
            masked_keys=["account_identifier"] if masked_acct else [],
            missing_fields=missing,
            confidences={
                key: estimate_field_confidence(key, value, source_lines)
                for key, value in fields.items()
            },
        )

    if doc_type == "merchant_kyc":
        doc_label_parts = []
        if re.search(r"\baadhaar\b|\baadhar\b|\buidai\b", text, re.IGNORECASE):
            doc_label_parts.append("Aadhaar")
        if re.search(r"\bpan\b|\bincome\s*tax\b|\bpermanent\s*account\b", text, re.IGNORECASE):
            doc_label_parts.append("PAN")
        if re.search(r"\bshop\s*act\b|\btrade\s*licen[cs]e\b|\bgumastha\b|\budyam\b", text, re.IGNORECASE):
            doc_label_parts.append("Shop Act / Udyam")
        if re.search(r"\bgstin\b|\bgst\b", text, re.IGNORECASE):
            doc_label_parts.append("GST")

        raw_pan = _first_match(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b", text.upper())
        masked_pan = f"XXXXX{raw_pan[5:]}" if raw_pan else None

        raw_aadhaar = _first_match(
            r"\b([0-9X*]{4}[\s\-]?[0-9X*]{4}[\s\-]?[0-9]{4})\b", text.upper()
        )
        masked_aadhaar = None
        if raw_aadhaar:
            digits_only = re.sub(r"[^0-9X*]", "", raw_aadhaar)
            if len(digits_only) == 12 and digits_only[-4:].isdigit():
                masked_aadhaar = f"XXXX-XXXX-{digits_only[-4:]}"

        gstin = _first_match(
            r"\b([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z])\b", text.upper()
        )
        holder_name = _first_match(
            r"(?im)^\s*(?:Name|Card\s*Holder|Proprietor(?:\s*Name)?|Applicant\s*Name)\s*[:\-]\s*([^\n\r]+)",
            text,
        )
        business_name = _first_match(
            r"(?im)^\s*(?:Business\s*Name|Trade\s*Name|Shop\s*Name|Legal\s*Name|Firm\s*Name)\s*[:\-]\s*([^\n\r]+)",
            text,
        )
        fields = {
            "kyc_document_type": " / ".join(doc_label_parts) if doc_label_parts else None,
            "pan_number": masked_pan,
            "aadhaar_number": masked_aadhaar,
            "gstin": gstin,
            "holder_name": holder_name,
            "business_name": business_name,
        }
        masked_keys = [k for k in ("pan_number", "aadhaar_number") if fields.get(k)]
        missing = [k for k, v in fields.items() if not v]
        return ExtractedFieldsResult(
            fields=fields,
            masked_keys=masked_keys,
            missing_fields=missing,
            confidences={
                key: estimate_field_confidence(key, value, source_lines)
                for key, value in fields.items()
            },
        )

    # Evidence documents (sales_invoice, purchase_bill, upi_statement, payment_screenshot, soundbox_record)
    invoice_no = _first_match(
        r"(?:Invoice\s*(?:No|Number|#)|Bill\s*(?:No|Number)|Receipt\s*(?:No|#)|Record\s*ID)\s*[:\-]\s*([A-Z0-9\-\/]+)",
        text,
    )
    doc_date = _first_match(
        r"(?:Invoice\s*Date|Bill\s*Date|Date|Timestamp)\s*[:\-]\s*([0-9]{1,2}[\/\-\s][A-Za-z0-9]{2,9}[\/\-\s][0-9]{2,4}|[0-9]{4}-[0-9]{2}-[0-9]{2})",
        text,
    )
    amount = _first_match(
        r"(?:Total\s*Amount|Grand\s*Total|Amount\s*Paid|Received|Amount)\s*[:\-]?\s*(?:INR|Rs\.?|₹)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
        text,
    )
    if not amount:
        # fallback: look for ₹5,000 or Rs. 5000
        amount = _first_match(r"(?:₹|Rs\.?|INR)\s*([0-9,]+(?:\.[0-9]{1,2})?)", text)

    txn_ref = _first_match(
        r"(?:Transaction\s*(?:ID|Ref(?:erence)?)|UPI\s*Ref(?:erence)?|UTR|RRN|Txn\s*ID)\s*[:\-]\s*([A-Z0-9\-]+)",
        text,
    )
    customer_name = _first_match(
        r"(?:Customer\s*(?:Name)?|Billed\s*To|Payer(?:\s*Name)?|Buyer)\s*[:\-]\s*([^\n\r]+)",
        text,
    )
    payer_vpa = _first_match(r"\b([a-zA-Z0-9.\-_]+@[a-zA-Z0-9]+)\b", text)
    merchant_name = _first_match(
        r"(?:Merchant(?:\s*Name)?|Seller|Store|From)\s*[:\-]\s*([^\n\r]+)", text
    )

    fields = {
        "document_number": invoice_no,
        "date": doc_date,
        "amount": f"₹{amount}" if amount else None,
        "transaction_ref": txn_ref,
        "customer_name": customer_name,
        "payer_vpa": payer_vpa,
        "merchant_name": merchant_name,
    }
    missing = [k for k, v in fields.items() if not v]
    return ExtractedFieldsResult(
        fields=fields,
        masked_keys=[],
        missing_fields=missing,
        confidences={
            key: estimate_field_confidence(key, value, source_lines)
            for key, value in fields.items()
        },
    )
