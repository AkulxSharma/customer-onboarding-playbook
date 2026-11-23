"""Client health score for a commercial banking relationship book.

Standard library only. Scores each client 0 to 100 from six weighted
components and assigns a band:

    green   70 and above
    yellow  40 to 69.9
    red     below 40

The sample data in data/accounts.csv is synthetic. See README.md.

Usage:
    python3 health.py                       # ranked table, most at risk first
    python3 health.py data/accounts.csv     # same, explicit file
    python3 health.py --check               # compare scores with outcome labels
"""

import csv
import sys
from dataclasses import dataclass, field
from typing import Optional

# Component weights. Frozen before any sample data was written; see
# docs/test-plan.md. If a weight ever changes, record the old value, the new
# value and the reason in README.md.
WEIGHTS = {
    "product_adoption": 30,
    "activity": 20,
    "onboarding": 20,
    "service_load": 10,
    "sentiment": 10,
    "relationship": 10,
}

GREEN_MIN = 70.0
YELLOW_MIN = 40.0

# Day by which each of the 8 onboarding steps is due, counted from the
# onboarding start date. Matches docs/onboarding-checklist.md.
ONBOARDING_DUE_DAYS = [5, 7, 10, 14, 21, 30, 45, 90]
ONBOARDING_STEPS = len(ONBOARDING_DUE_DAYS)

# Activity scaling.
LOGINS_FOR_FULL_CREDIT = 20          # digital banking logins in 30 days
TREND_FLOOR_PCT = -50.0              # payment volume trend that earns 0
TREND_CEILING_PCT = 10.0             # payment volume trend that earns full credit

# Service load penalties (out of 10 points).
PENALTY_PER_CASE = 1.5               # per service case in the last 30 days
PENALTY_PER_COMPLAINT = 3.0          # per escalated complaint in the last 90 days

NEUTRAL_NPS = 5                      # used when the client has no NPS response

REQUIRED_COLUMNS = [
    "client_id", "segment", "annual_relationship_revenue_usd",
    "products_agreed", "products_active", "digital_logins_30d",
    "payment_volume_trend_pct", "service_cases_30d",
    "escalated_complaints_90d", "nps", "onboarding_steps_done",
    "days_since_onboarding_start", "days_to_annual_review",
    "primary_contact_active", "kyc_refresh_current", "open_fee_disputes",
]


@dataclass
class Client:
    client_id: str
    segment: str
    annual_relationship_revenue_usd: float
    products_agreed: int
    products_active: int
    digital_logins_30d: int
    payment_volume_trend_pct: float
    service_cases_30d: int
    escalated_complaints_90d: int
    nps: Optional[int]
    onboarding_steps_done: int
    days_since_onboarding_start: int
    days_to_annual_review: int
    primary_contact_active: bool
    kyc_refresh_current: bool
    open_fee_disputes: int
    outcome: Optional[str] = None          # "retained" or "attrited"
    outcome_reason: Optional[str] = None


@dataclass
class Score:
    client_id: str
    total: float
    band: str
    components: dict
    flags: list = field(default_factory=list)


def _clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def _parse_bool(text):
    value = text.strip().lower()
    if value in ("y", "yes", "true", "1"):
        return True
    if value in ("n", "no", "false", "0"):
        return False
    raise ValueError(f"not a yes/no value: {text!r}")


def _parse_optional_int(text):
    text = text.strip()
    return int(text) if text else None


def load_clients(path):
    """Read clients from a CSV file. Lines starting with '#' are comments."""
    with open(path, newline="", encoding="utf-8") as handle:
        lines = [line for line in handle if not line.lstrip().startswith("#")]
    reader = csv.DictReader(lines)
    missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"missing columns: {', '.join(missing)}")
    clients = []
    for row in reader:
        clients.append(Client(
            client_id=row["client_id"].strip(),
            segment=row["segment"].strip(),
            annual_relationship_revenue_usd=float(row["annual_relationship_revenue_usd"]),
            products_agreed=int(row["products_agreed"]),
            products_active=int(row["products_active"]),
            digital_logins_30d=int(row["digital_logins_30d"]),
            payment_volume_trend_pct=float(row["payment_volume_trend_pct"]),
            service_cases_30d=int(row["service_cases_30d"]),
            escalated_complaints_90d=int(row["escalated_complaints_90d"]),
            nps=_parse_optional_int(row["nps"]),
            onboarding_steps_done=int(row["onboarding_steps_done"]),
            days_since_onboarding_start=int(row["days_since_onboarding_start"]),
            days_to_annual_review=int(row["days_to_annual_review"]),
            primary_contact_active=_parse_bool(row["primary_contact_active"]),
            kyc_refresh_current=_parse_bool(row["kyc_refresh_current"]),
            open_fee_disputes=int(row["open_fee_disputes"]),
            outcome=(row.get("outcome") or "").strip() or None,
            outcome_reason=(row.get("outcome_reason") or "").strip() or None,
        ))
    return clients


def expected_onboarding_steps(days_since_start):
    """How many onboarding steps should be done by this day."""
    return sum(1 for due in ONBOARDING_DUE_DAYS if due <= days_since_start)


def component_fractions(c):
    """Each component as a fraction from 0 to 1, plus any flags raised."""
    flags = []

    if c.products_agreed > 0:
        product_adoption = _clamp(c.products_active / c.products_agreed)
    else:
        product_adoption = 0.0
        flags.append("no products agreed")

    login_part = _clamp(c.digital_logins_30d / LOGINS_FOR_FULL_CREDIT)
    trend_part = _clamp(
        (c.payment_volume_trend_pct - TREND_FLOOR_PCT)
        / (TREND_CEILING_PCT - TREND_FLOOR_PCT)
    )
    activity = (login_part + trend_part) / 2

    expected = expected_onboarding_steps(c.days_since_onboarding_start)
    if expected == 0:
        onboarding = 1.0
    else:
        onboarding = _clamp(c.onboarding_steps_done / expected)
    if c.onboarding_steps_done < expected:
        flags.append(f"onboarding behind ({c.onboarding_steps_done}/{expected} due steps)")

    penalty = (PENALTY_PER_CASE * c.service_cases_30d
               + PENALTY_PER_COMPLAINT * c.escalated_complaints_90d)
    service_load = _clamp((10 - penalty) / 10)

    if c.nps is None:
        sentiment = NEUTRAL_NPS / 10
        flags.append("NPS missing (scored neutral)")
    else:
        sentiment = _clamp(c.nps / 10)

    relationship = (
        (0.5 if c.primary_contact_active else 0.0)
        + (0.3 if c.kyc_refresh_current else 0.0)
        + (0.2 if c.open_fee_disputes == 0 else 0.0)
    )
    if not c.primary_contact_active:
        flags.append("primary contact gone")
    if not c.kyc_refresh_current:
        flags.append("KYC refresh overdue")
    if c.open_fee_disputes:
        flags.append(f"{c.open_fee_disputes} open fee dispute(s)")

    fractions = {
        "product_adoption": product_adoption,
        "activity": activity,
        "onboarding": onboarding,
        "service_load": service_load,
        "sentiment": sentiment,
        "relationship": relationship,
    }
    return fractions, flags


def band_for(total):
    if total >= GREEN_MIN:
        return "green"
    if total >= YELLOW_MIN:
        return "yellow"
    return "red"


def score_client(c):
    fractions, flags = component_fractions(c)
    components = {name: round(WEIGHTS[name] * frac, 2) for name, frac in fractions.items()}
    total = round(sum(WEIGHTS[name] * frac for name, frac in fractions.items()), 1)
    total = _clamp(total, 0.0, 100.0)
    band = band_for(total)
    if band == "yellow" and c.days_to_annual_review <= 90:
        flags.append("yellow with review inside 90 days: run churn-risk workflow")
    return Score(c.client_id, total, band, components, flags)


def rank(clients):
    """Scores sorted from most at risk to least."""
    return sorted((score_client(c) for c in clients), key=lambda s: (s.total, s.client_id))


def evaluate(clients):
    """Compare scores with outcome labels. 'At risk' means red or yellow."""
    scores = {s.client_id: s for s in (score_client(c) for c in clients)}
    attrited = [c for c in clients if c.outcome == "attrited"]
    retained = [c for c in clients if c.outcome == "retained"]
    attrited_flagged = [c for c in attrited if scores[c.client_id].band != "green"]
    retained_green = [c for c in retained if scores[c.client_id].band == "green"]
    misses = (
        [(c, scores[c.client_id], "attrited but scored green") for c in attrited
         if scores[c.client_id].band == "green"]
        + [(c, scores[c.client_id], "retained but scored " + scores[c.client_id].band)
           for c in retained if scores[c.client_id].band != "green"]
    )

    def mean(items):
        return round(sum(scores[c.client_id].total for c in items) / len(items), 1) if items else None

    return {
        "attrited": len(attrited),
        "retained": len(retained),
        "attrited_flagged": len(attrited_flagged),
        "retained_green": len(retained_green),
        "mean_score_attrited": mean(attrited),
        "mean_score_retained": mean(retained),
        "misses": misses,
    }


def _print_table(scores):
    print(f"{'rank':>4}  {'client':<8} {'score':>5}  {'band':<6}  flags")
    for i, s in enumerate(scores, 1):
        print(f"{i:>4}  {s.client_id:<8} {s.total:>5.1f}  {s.band:<6}  {'; '.join(s.flags)}")


def _print_check(clients):
    result = evaluate(clients)
    a, r = result["attrited"], result["retained"]
    print(f"attrited clients scored red or yellow: {result['attrited_flagged']} of {a}")
    print(f"retained clients scored green:         {result['retained_green']} of {r}")
    print(f"mean score, attrited: {result['mean_score_attrited']}")
    print(f"mean score, retained: {result['mean_score_retained']}")
    print(f"misses: {len(result['misses'])}")
    for c, s, why in result["misses"]:
        print(f"  {c.client_id} score {s.total} ({s.band}): {why}. Label reason: {c.outcome_reason}")


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    path = args[0] if args else "data/accounts.csv"
    clients = load_clients(path)
    if "--check" in argv:
        _print_check(clients)
    else:
        _print_table(rank(clients))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
