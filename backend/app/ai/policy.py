"""
Company reimbursement policy rules (P1-P5) and official clarifications.
Returned verbatim by the get_policy() AI tool.
"""

POLICY_TEXT = """
=== ClaimDesk Company Reimbursement Policy ===

P1 — MEALS
Meal expenses are reimbursed up to ₹1,500 per employee per calendar expense_date.
The cap is calculated by summing all non-rejected (SUBMITTED, APPROVED, PAID) MEALS
claims for that employee on that specific date. The claim whose addition pushes the
running total above ₹1,500 is the one flagged; state the reimbursable portion.

P2 — CLIENT ENTERTAINMENT
Client entertainment is reimbursed at actual cost. P2 does NOT override P3.

P3 — ALCOHOL EXCLUSION
Alcohol is never reimbursable, including during client entertainment.
If alcohol is mentioned (e.g. "cocktails", "wine") but its cost is not itemised,
recommend NEEDS_INFO and request an itemised receipt. Do not guess the alcohol
amount; lack of itemisation is itself a violation.

P4 — RECEIPTS
A receipt is required for any expense where amount > ₹500 (strictly greater than).
An expense of exactly ₹500 does not require a receipt.

P5 — NO DUPLICATE CLAIMS
The same expense must not be claimed more than once.
Duplicate definition: same employee + same merchant + same expense_date + same amount,
regardless of description. Flag the later-submitted claim (higher id) as a duplicate
and cite the earlier claim's id and display_ref in the explanation.

=== Recommendation Logic ===
• APPROVE    — no violations found.
• NEEDS_INFO — expense is partly reimbursable or fixable with more information
               (missing receipt, unitemised alcohol, per-day meal cap excess).
• REJECT     — expense is fundamentally non-reimbursable as submitted (e.g. duplicate).

The assistant only recommends; the manager or admin decides.
"""


def get_policy_text() -> str:
    """Return the full policy text."""
    return POLICY_TEXT.strip()
