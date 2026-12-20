import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


def _parse_amount(raw: Optional[str]) -> Optional[float]:
    if not raw:
        return None
    cleaned = re.sub(r"[^\d.]", "", str(raw).replace(",", ""))
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _parse_date(raw: Optional[str]) -> Optional[datetime]:
    if not raw:
        return None
    s = str(raw).strip()
    for fmt in (
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%d %b %Y",
        "%d %B %Y",
        "%d-%b-%Y",
        "%Y/%m/%d",
    ):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def _normalize_reference(raw: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", raw.upper())


def evaluate_document_against_transaction(
    extracted_fields: Dict[str, Optional[str]],
    ocr_text: str,
    txn: Any,
    merchant_business_name: str,
) -> Tuple[str, int, str, Dict[str, Any]]:
    """
    Compares extracted document fields against a Transaction record.
    Returns (match_status, match_score, explanation, comparison_details).
    Never claims a document proves innocence or conclusively establishes legitimacy.
    """
    score = 0
    checks: Dict[str, Any] = {}
    reasons: List[str] = []
    material_conflict = False

    doc_amount = _parse_amount(extracted_fields.get("amount") or extracted_fields.get("amount_involved"))
    doc_date = _parse_date(extracted_fields.get("date") or extracted_fields.get("notice_date"))
    doc_ref = (extracted_fields.get("transaction_ref") or "").strip().upper()
    doc_vpa = (extracted_fields.get("payer_vpa") or "").strip().lower()
    doc_customer = (extracted_fields.get("customer_name") or "").strip().lower()
    doc_merchant = (extracted_fields.get("merchant_name") or "").strip().lower()

    # 1. Transaction Reference check (strongest signal: 35 pts)
    txn_ref_upper = txn.txn_ref.upper()
    normalized_txn_ref = _normalize_reference(txn_ref_upper)
    normalized_doc_ref = _normalize_reference(doc_ref)
    reference_in_ocr = bool(
        re.search(
            rf"(?<![A-Z0-9]){re.escape(txn_ref_upper)}(?![A-Z0-9])",
            ocr_text.upper(),
        )
    )
    document_ref_matches = bool(
        normalized_doc_ref and normalized_doc_ref == normalized_txn_ref
    )
    reference_conflict = bool(doc_ref and normalized_doc_ref != normalized_txn_ref)
    if doc_ref and document_ref_matches:
        score += 35
        checks["transaction_ref"] = {
            "matched": True,
            "state": "matched",
            "doc": doc_ref or txn.txn_ref,
            "txn": txn.txn_ref,
        }
        reasons.append(f"Transaction reference {txn.txn_ref} appears in the document")
    elif doc_ref:
        checks["transaction_ref"] = {
            "matched": False,
            "state": "conflict",
            "doc": doc_ref,
            "txn": txn.txn_ref,
        }
        material_conflict = True
        reasons.append(f"Document reference '{doc_ref}' does not match {txn.txn_ref}")
        if reference_in_ocr:
            score += 30
            reasons.append(f"Transaction reference {txn.txn_ref} also appears elsewhere in document text")
    elif reference_in_ocr:
        score += 30
        checks["transaction_ref"] = {
            "matched": True,
            "state": "matched",
            "doc": txn.txn_ref,
            "txn": txn.txn_ref,
        }
        reasons.append(f"Transaction reference {txn.txn_ref} found in document text")
    else:
        checks["transaction_ref"] = {
            "matched": False,
            "state": "missing",
            "doc": None,
            "txn": txn.txn_ref,
        }
        reasons.append("No transaction reference ID extracted from document")

    reference_exact = (
        document_ref_matches or (not doc_ref and reference_in_ocr)
    ) and not reference_conflict

    # 2. Amount check (30 pts)
    amount_exact = False
    if doc_amount is not None:
        diff = abs(doc_amount - txn.amount)
        if diff <= 1.0:
            score += 30
            amount_exact = True
            checks["amount"] = {
                "matched": True,
                "state": "matched",
                "doc": doc_amount,
                "txn": txn.amount,
            }
            reasons.append(f"Amount ₹{doc_amount:,.2f} matches transaction amount ₹{txn.amount:,.2f}")
        elif diff / max(txn.amount, 1.0) <= 0.05:
            score += 18
            checks["amount"] = {
                "matched": False,
                "state": "conflict",
                "doc": doc_amount,
                "txn": txn.amount,
            }
            material_conflict = True
            reasons.append(
                f"Amount differs: document shows ₹{doc_amount:,.2f} vs transaction amount ₹{txn.amount:,.2f}"
            )
        else:
            checks["amount"] = {
                "matched": False,
                "state": "conflict",
                "doc": doc_amount,
                "txn": txn.amount,
            }
            material_conflict = True
            reasons.append(f"Amount mismatch: document shows ₹{doc_amount:,.2f} vs transaction amount ₹{txn.amount:,.2f}")
    else:
        checks["amount"] = {
            "matched": False,
            "state": "missing",
            "doc": None,
            "txn": txn.amount,
        }
        reasons.append("No monetary amount extracted from document")

    # 3. Date check (20 pts)
    date_exact = False
    date_diff = None
    txn_date = txn.timestamp.replace(tzinfo=None) if txn.timestamp.tzinfo else txn.timestamp
    if doc_date is not None:
        date_diff = abs((doc_date.date() - txn_date.date()).days)
        if date_diff == 0:
            score += 20
            date_exact = True
            checks["date"] = {
                "matched": True,
                "state": "matched",
                "doc": doc_date.strftime("%Y-%m-%d"),
                "txn": txn_date.strftime("%Y-%m-%d"),
            }
            reasons.append(f"Date {doc_date.strftime('%d %b %Y')} matches transaction date")
        elif date_diff <= 2:
            score += 10
            checks["date"] = {
                "matched": "partial",
                "state": "partial",
                "doc": doc_date.strftime("%Y-%m-%d"),
                "txn": txn_date.strftime("%Y-%m-%d"),
            }
            reasons.append(f"Date {doc_date.strftime('%d %b %Y')} is within {date_diff} day(s) of transaction")
        else:
            checks["date"] = {
                "matched": False,
                "state": "conflict",
                "doc": doc_date.strftime("%Y-%m-%d"),
                "txn": txn_date.strftime("%Y-%m-%d"),
            }
            material_conflict = True
            reasons.append(f"Date mismatch ({doc_date.strftime('%d %b %Y')} vs {txn_date.strftime('%d %b %Y')})")
    else:
        checks["date"] = {
            "matched": False,
            "state": "missing",
            "doc": None,
            "txn": txn_date.strftime("%Y-%m-%d"),
        }
        reasons.append("No date extracted from document")

    # 4. Customer / Payer & Merchant check (15 pts)
    payer_match = False
    if doc_vpa and doc_vpa == txn.payer_id.lower():
        payer_match = True
    elif doc_customer and txn.payer_name and (
        doc_customer in txn.payer_name.lower() or txn.payer_name.lower() in doc_customer
    ):
        payer_match = True
    elif txn.payer_id.lower() in ocr_text.lower():
        payer_match = True

    business_first_word = merchant_business_name.lower().split()
    merchant_match = bool(
        business_first_word
        and (
            (doc_merchant and business_first_word[0] in doc_merchant)
            or business_first_word[0] in ocr_text.lower()
        )
    )

    if payer_match:
        score += 10
        reasons.append("Payer/customer details align with transaction record")
    if merchant_match:
        score += 5
        reasons.append(f"Merchant name ({merchant_business_name}) found in document")

    checks["payer_or_customer"] = {"matched": payer_match, "state": "matched" if payer_match else "not_found"}
    checks["merchant"] = {"matched": merchant_match, "state": "matched" if merchant_match else "not_found"}

    score = min(100, score)

    if material_conflict:
        status = "Requires manual verification"
    elif reference_exact and amount_exact and (date_diff is None or date_exact):
        status = "Matched"
    elif score >= 45:
        status = "Partially matched"
    elif score >= 20:
        status = "Requires manual verification"
    else:
        status = "Unmatched"

    explanation = (
        f"{status} (comparison score {score}/100; not a probability). "
        + "; ".join(reasons)
        + ". Automated comparison only; this record is not verified until the merchant reviews it. "
        + "Record alignment does not by itself establish legal legitimacy."
    )
    return status, score, explanation, checks
