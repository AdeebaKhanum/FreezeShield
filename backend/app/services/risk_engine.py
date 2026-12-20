from dataclasses import dataclass
from datetime import datetime
from typing import List


@dataclass
class RiskFactor:
    factor: str
    points: int
    detail: str


@dataclass
class RiskAssessmentResult:
    score: int
    risk_level: str  # Low Risk | Needs Review | High Risk
    factors: List[RiskFactor]
    explanation: str


def assess_transaction_risk(
    amount: float,
    avg_ticket_size: float,
    is_first_time_payer: bool,
    refund_count_30d: int,
    cashback_request_flag: bool,
    txns_in_last_hour: int,
    timestamp: datetime,
) -> RiskAssessmentResult:
    """
    Explainable rule-based risk scoring engine (0-100).
    Designed so an ML scorer can be plugged in alongside these rules later.
    Never labels a transaction as confirmed fraud.
    """
    score = 5  # baseline transaction score
    factors: List[RiskFactor] = []

    baseline = max(avg_ticket_size, 100.0)
    ratio = amount / baseline

    if ratio >= 10.0:
        pts = 35
        score += pts
        factors.append(
            RiskFactor(
                factor="Unusually Large Amount",
                points=pts,
                detail=f"Amount (₹{amount:,.2f}) is {ratio:.1f}x higher than merchant's typical ticket size (₹{baseline:,.2f}).",
            )
        )
    elif ratio >= 5.0:
        pts = 22
        score += pts
        factors.append(
            RiskFactor(
                factor="Elevated Transaction Amount",
                points=pts,
                detail=f"Amount (₹{amount:,.2f}) is {ratio:.1f}x higher than merchant's average ticket size (₹{baseline:,.2f}).",
            )
        )
    elif ratio >= 3.0:
        pts = 12
        score += pts
        factors.append(
            RiskFactor(
                factor="Above-Average Amount",
                points=pts,
                detail=f"Amount (₹{amount:,.2f}) is {ratio:.1f}x the typical store bill.",
            )
        )

    if is_first_time_payer:
        pts = 15
        score += pts
        factors.append(
            RiskFactor(
                factor="First-Time Payer",
                points=pts,
                detail="Payer VPA/identifier has no prior completed payment history with this merchant.",
            )
        )

    if refund_count_30d >= 3:
        pts = 25
        score += pts
        factors.append(
            RiskFactor(
                factor="Repeated Refunds (30d)",
                points=pts,
                detail=f"Payer has {refund_count_30d} refund/dispute events recorded in the last 30 days.",
            )
        )
    elif refund_count_30d >= 1:
        pts = 10
        score += pts
        factors.append(
            RiskFactor(
                factor="Prior Refund Activity",
                points=pts,
                detail=f"Payer has {refund_count_30d} prior refund event(s) in the last 30 days.",
            )
        )

    if cashback_request_flag:
        pts = 20
        score += pts
        factors.append(
            RiskFactor(
                factor="Suspicious Cash-Back / Split Request",
                points=pts,
                detail="Transaction flagged for unusual cash-back or off-bill transfer pattern.",
            )
        )

    if txns_in_last_hour >= 5:
        pts = 18
        score += pts
        factors.append(
            RiskFactor(
                factor="Unusual Transaction Velocity",
                points=pts,
                detail=f"{txns_in_last_hour} transactions occurred within a single hour, above normal store pace.",
            )
        )
    elif txns_in_last_hour >= 3:
        pts = 8
        score += pts
        factors.append(
            RiskFactor(
                factor="Moderate Velocity Spike",
                points=pts,
                detail=f"{txns_in_last_hour} rapid transactions observed in the last hour.",
            )
        )

    # Off-hours check (11 PM to 5 AM IST) for grocery store pattern deviation
    hour = timestamp.hour
    if hour >= 23 or hour < 5:
        pts = 12
        score += pts
        factors.append(
            RiskFactor(
                factor="Off-Hours Pattern Deviation",
                points=pts,
                detail=f"Transaction occurred at {timestamp.strftime('%H:%M')} outside normal daytime shop hours.",
            )
        )

    score = min(100, max(0, score))

    if score >= 70:
        risk_level = "High Risk"
    elif score >= 35:
        risk_level = "Needs Review"
    else:
        risk_level = "Low Risk"

    if not factors:
        explanation = (
            f"Normal transaction pattern (score {score}/100). "
            "Amount, payer history, and timing align with regular store activity."
        )
    else:
        reasons = "; ".join(f"{f.factor} (+{f.points})" for f in factors)
        explanation = (
            f"Classified as {risk_level} (score {score}/100) — not confirmed fraud. "
            f"Contributing factors: {reasons}."
        )

    return RiskAssessmentResult(
        score=score,
        risk_level=risk_level,
        factors=factors,
        explanation=explanation,
    )
