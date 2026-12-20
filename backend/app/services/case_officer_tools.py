import json
import re
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.models import Case, Document, EvidenceMatch, Merchant, Transaction
from app.services.matching_service import evaluate_document_against_transaction


class CaseOfficerToolError(ValueError):
    """Raised when an LLM tool request is invalid or outside the merchant's scope."""


CASE_OFFICER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "inspect_case",
            "description": "Retrieve the selected merchant-owned case, linked transaction, uploaded document OCR/fields, and recorded evidence matches. Call before explaining a notice or drafting a case response.",
            "parameters": {
                "type": "object",
                "properties": {
                    "case_id": {"type": "integer", "description": "Case ID; defaults to the current case."}
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_transactions",
            "description": "Search the authenticated merchant's actual transaction records. Use this for transaction references, amounts, risk flags, or payment status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Optional transaction reference substring."},
                    "amount": {"type": "number", "minimum": 0, "description": "Optional exact transaction amount in rupees."},
                    "risk_level": {
                        "type": "string",
                        "enum": ["Low Risk", "Needs Review", "High Risk"],
                    },
                    "status": {"type": "string", "description": "Optional exact transaction status."},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 10},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_missing_documents",
            "description": "Compare documents explicitly requested in the uploaded notice and case checklist against documents actually attached to the case. Report only recorded or deterministically derived gaps.",
            "parameters": {
                "type": "object",
                "properties": {
                    "case_id": {"type": "integer", "description": "Case ID; defaults to the current case."}
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compare_evidence",
            "description": "Run the backend evidence matcher for one merchant-owned uploaded document and transaction. This returns a comparison, not proof of legitimacy or a merchant-confirmed match.",
            "parameters": {
                "type": "object",
                "properties": {
                    "document_id": {"type": "integer"},
                    "transaction_ref": {"type": "string"},
                },
                "required": ["document_id", "transaction_ref"],
            },
        },
    },
]


def _case_for_merchant(
    db: Session, merchant_id: int, case_id: Optional[int], default_case_id: Optional[int]
) -> Case:
    selected_id = case_id if case_id is not None else default_case_id
    if selected_id is None:
        raise CaseOfficerToolError("No case is selected. Ask the merchant which case they mean.")
    case = (
        db.query(Case)
        .filter(Case.id == selected_id, Case.merchant_id == merchant_id)
        .first()
    )
    if not case:
        raise CaseOfficerToolError("That case is not available in this merchant account.")
    return case


def _json_list(value: Optional[str], field: str) -> list:
    try:
        parsed = json.loads(value or "[]")
    except json.JSONDecodeError as exc:
        raise CaseOfficerToolError(f"The stored {field} record could not be read.") from exc
    if not isinstance(parsed, list):
        raise CaseOfficerToolError(f"The stored {field} record is not a list.")
    return parsed


def redact_document_text(text: str) -> str:
    return re.sub(
        r"(?i)(\b(?:account|a/c)\s*(?:no\.?|number|id)?\s*[:#-]?\s*)([0-9X][0-9X -]{5,23})",
        lambda match: match.group(1) + "…" + match.group(2).strip()[-4:],
        text,
    )


def _transaction_record(transaction: Transaction) -> Dict[str, Any]:
    return {
        "source_id": f"transaction:{transaction.id}",
        "txn_ref": transaction.txn_ref,
        "timestamp": transaction.timestamp.isoformat(),
        "amount": transaction.amount,
        "status": transaction.status,
        "payment_method": transaction.payment_method,
        "risk_score": transaction.risk_score,
        "risk_level": transaction.risk_level,
        "risk_explanation": transaction.risk_explanation,
        "is_simulated": transaction.is_simulated,
    }


def _inspect_case(db: Session, case: Case) -> Dict[str, Any]:
    docs = (
        db.query(Document)
        .filter(Document.case_id == case.id, Document.merchant_id == case.merchant_id)
        .order_by(Document.uploaded_at.desc())
        .limit(12)
        .all()
    )
    matches = (
        db.query(EvidenceMatch)
        .filter(EvidenceMatch.case_id == case.id)
        .order_by(EvidenceMatch.updated_at.desc())
        .limit(20)
        .all()
    )
    result: Dict[str, Any] = {
        "case": {
            "source_id": f"case:{case.id}",
            "case_ref": case.case_ref,
            "title": case.title,
            "status": case.status,
            "bank_name": case.bank_name,
            "notice_ref": case.notice_ref,
            "freeze_amount": case.freeze_amount,
            "authority_name": case.authority_name,
            "merchant_explanation": case.merchant_explanation,
            "recorded_missing_info": _json_list(case.missing_info_json, "missing-document"),
        },
        "linked_transaction": _transaction_record(case.transaction) if case.transaction else None,
        "documents": [
            {
                "source_id": f"document:{doc.id}",
                "filename": doc.original_filename,
                "type": doc.doc_type,
                "ocr_engine": doc.ocr_engine,
                "uploaded_at": doc.uploaded_at.isoformat(),
                "extracted_fields": {
                    field.field_name: field.field_value
                    for field in doc.extracted_fields
                    if field.field_value
                },
                "ocr_text": redact_document_text(doc.ocr_text[:3500]),
            }
            for doc in docs
        ],
        "evidence_matches": [
            {
                "source_id": f"evidence_match:{match.id}",
                "document_id": match.document_id,
                "document_name": match.document.original_filename,
                "transaction_ref": match.transaction.txn_ref,
                "match_status": match.match_status,
                "match_score": match.match_score,
                "explanation": match.explanation,
                "merchant_confirmed": match.merchant_confirmed,
                "comparison_details": json.loads(match.comparison_details_json or "{}"),
            }
            for match in matches
        ],
    }
    return result


def _search_transactions(
    db: Session, merchant_id: int, arguments: Dict[str, Any]
) -> Dict[str, Any]:
    query = arguments.get("query")
    risk_level = arguments.get("risk_level")
    status = arguments.get("status")
    amount = arguments.get("amount")
    limit = arguments.get("limit", 8)
    if query is not None and not isinstance(query, str):
        raise CaseOfficerToolError("Transaction query must be text.")
    if risk_level is not None and risk_level not in {"Low Risk", "Needs Review", "High Risk"}:
        raise CaseOfficerToolError("Unknown transaction risk level.")
    if status is not None and not isinstance(status, str):
        raise CaseOfficerToolError("Transaction status must be text.")
    if amount is not None and (
        isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount < 0
    ):
        raise CaseOfficerToolError("Transaction amount must be a non-negative number.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10:
        raise CaseOfficerToolError("Transaction result limit must be between 1 and 10.")

    q = db.query(Transaction).filter(Transaction.merchant_id == merchant_id)
    if query and query.strip():
        q = q.filter(Transaction.txn_ref.ilike(f"%{query.strip()}%"))
    if risk_level:
        q = q.filter(Transaction.risk_level == risk_level)
    if status:
        q = q.filter(Transaction.status.ilike(status.strip()))
    if amount is not None:
        q = q.filter(Transaction.amount == amount)
    records = (
        q.order_by(Transaction.timestamp.desc())
        .limit(limit)
        .all()
    )
    return {
        "source": "merchant_transaction_records",
        "result_count": len(records),
        "transactions": [_transaction_record(transaction) for transaction in records],
    }


def _requested_document_gaps(case: Case, docs: list) -> list:
    fields = [
        field.field_value
        for doc in docs
        if doc.doc_type == "freeze_notice"
        for field in doc.extracted_fields
        if field.field_name == "required_documents" and field.field_value
    ]
    requested_text = " ".join(fields)
    requirements = [
        item.strip(" .;:-")
        for item in re.split(r"[,;\n]+", requested_text)
        if item.strip(" .;:-")
    ]
    uploaded_types = {doc.doc_type for doc in docs}
    gaps = []
    for requirement in requirements:
        normalized = requirement.lower()
        assessed = True
        if re.search(r"\binvoice\b|\bbill\b|\breceipt\b", normalized):
            satisfied = bool(uploaded_types & {"sales_invoice", "purchase_bill"})
        elif re.search(r"\bkyc\b|\bpan\b|\baadhaar\b|\bidentity\b", normalized):
            satisfied = bool(uploaded_types & {"merchant_kyc", "kyc"})
        elif "bank statement" in normalized:
            satisfied = "bank_statement" in uploaded_types
        elif re.search(r"\bsoundbox\b|\bpayment proof\b|\bupi\b", normalized):
            satisfied = bool(uploaded_types & {"upi_statement", "soundbox_record", "payment_screenshot"})
        elif re.search(r"\bnotice\b", normalized):
            satisfied = "freeze_notice" in uploaded_types
        elif re.search(r"\bwritten explanation\b|\bmerchant explanation\b", normalized):
            satisfied = bool(case.merchant_explanation and case.merchant_explanation.strip())
        else:
            satisfied = None
            assessed = False
        gaps.append(
            {
                "requirement_from_notice": requirement,
                "satisfied_by_case_records": satisfied,
                "assessment": "assessed" if assessed else "not_assessed",
            }
        )
    return gaps


def _list_missing_documents(db: Session, case: Case) -> Dict[str, Any]:
    docs = (
        db.query(Document)
        .filter(Document.case_id == case.id, Document.merchant_id == case.merchant_id)
        .all()
    )
    return {
        "source_id": f"case:{case.id}",
        "case_ref": case.case_ref,
        "recorded_missing_info": _json_list(case.missing_info_json, "missing-document"),
        "uploaded_document_types": sorted({doc.doc_type for doc in docs}),
        "notice_requirements": _requested_document_gaps(case, docs),
    }


def _compare_evidence(
    db: Session, merchant: Merchant, arguments: Dict[str, Any]
) -> Dict[str, Any]:
    document_id = arguments.get("document_id")
    transaction_ref = arguments.get("transaction_ref")
    if isinstance(document_id, bool) or not isinstance(document_id, int):
        raise CaseOfficerToolError("A valid uploaded document ID is required.")
    if not isinstance(transaction_ref, str) or not transaction_ref.strip():
        raise CaseOfficerToolError("A transaction reference is required.")

    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.merchant_id == merchant.id)
        .first()
    )
    transaction = (
        db.query(Transaction)
        .filter(
            Transaction.txn_ref == transaction_ref.strip(),
            Transaction.merchant_id == merchant.id,
        )
        .first()
    )
    if not document or not transaction:
        raise CaseOfficerToolError("The document or transaction is not available in this merchant account.")
    fields = {field.field_name: field.field_value for field in document.extracted_fields}
    status, score, explanation, details = evaluate_document_against_transaction(
        fields,
        document.ocr_text,
        transaction,
        merchant.business_name,
    )
    prior = (
        db.query(EvidenceMatch)
        .filter(
            EvidenceMatch.document_id == document.id,
            EvidenceMatch.transaction_id == transaction.id,
        )
        .order_by(EvidenceMatch.updated_at.desc())
        .first()
    )
    return {
        "document_source_id": f"document:{document.id}",
        "transaction_source_id": f"transaction:{transaction.id}",
        "document_name": document.original_filename,
        "transaction_ref": transaction.txn_ref,
        "calculated_match": {
            "status": status,
            "score": score,
            "explanation": explanation,
            "comparison_details": details,
        },
        "previously_recorded_match": (
            {
                "source_id": f"evidence_match:{prior.id}",
                "status": prior.match_status,
                "merchant_confirmed": prior.merchant_confirmed,
            }
            if prior
            else None
        ),
        "notice": "Backend comparison only; this does not prove a transaction's legal legitimacy.",
    }


def execute_case_officer_tool(
    name: str,
    arguments: Dict[str, Any],
    db: Session,
    merchant: Merchant,
    default_case_id: Optional[int],
) -> Dict[str, Any]:
    if not isinstance(arguments, dict):
        raise CaseOfficerToolError("Tool arguments must be a JSON object.")

    requested_case_id = arguments.get("case_id")
    if requested_case_id is not None and (
        isinstance(requested_case_id, bool) or not isinstance(requested_case_id, int)
    ):
        raise CaseOfficerToolError("Case ID must be an integer.")

    if name == "search_transactions":
        return _search_transactions(db, merchant.id, arguments)
    if name == "inspect_case":
        case = _case_for_merchant(
            db, merchant.id, arguments.get("case_id"), default_case_id
        )
        return _inspect_case(db, case)
    if name == "list_missing_documents":
        case = _case_for_merchant(
            db, merchant.id, arguments.get("case_id"), default_case_id
        )
        return _list_missing_documents(db, case)
    if name == "compare_evidence":
        return _compare_evidence(db, merchant, arguments)
    raise CaseOfficerToolError(f"Unknown case officer tool: {name}")
