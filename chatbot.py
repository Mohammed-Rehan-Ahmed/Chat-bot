"""
chatbot.py
----------
Intent matching, number extraction, and response generation.
All logic is pure Python — no Streamlit imports, no side effects.
This makes it fully unit-testable without a running Streamlit server.
"""

import re

# ─────────────────────────────────────────────────────────────
# REGEX PATTERNS
# ─────────────────────────────────────────────────────────────

INCOME_RE = re.compile(
    r"(?:rs\.?|inr|rupees?|income\s+(?:is\s+)?|salary\s+(?:is\s+|of\s+)?)?"
    r"(\d[\d,]*(?:\.\d+)?)"
    r"(?:\s*(?:rs\.?|inr|rupees?|per\s+month|pm|\/month|\/mo))?",
    re.IGNORECASE,
)

# Keywords that signal the number is NOT an income figure
_GOAL_KEYWORDS = {
    "goal", "save for", "saving for", "want to buy", "want to save",
    "i want to", "target", "cost", "worth", "balance",
    "debt", "loan", "emi", "months", "years",
}

# ─────────────────────────────────────────────────────────────
# NUMBER EXTRACTION
# ─────────────────────────────────────────────────────────────

def extract_number(text: str, min_val: float = 0, max_val: float = 1e9) -> float | None:
    """
    Return the first plausible numeric value in *text* within [min_val, max_val].
    Returns None if no match is found.
    """
    for raw in INCOME_RE.findall(text):
        try:
            value = float(raw.replace(",", ""))
        except ValueError:
            continue
        if min_val <= value <= max_val:
            return value
    return None


def is_income_message(text: str) -> bool:
    """
    Return True when the message looks like an income declaration
    rather than a goal amount, debt balance, or other figure.
    """
    lower = text.lower()
    if any(kw in lower for kw in _GOAL_KEYWORDS):
        return False
    return extract_number(text, min_val=1_000, max_val=10_000_000) is not None


def extract_goal_params(text: str) -> tuple[float | None, int | None]:
    """
    Parse a savings-goal message.
    Returns (amount, months) — either can be None if not found.
    """
    amount = extract_number(text, min_val=100, max_val=10_000_000)

    months = None
    m_match = re.search(r"(\d+)\s*month", text, re.IGNORECASE)
    y_match = re.search(r"(\d+)\s*year",  text, re.IGNORECASE)
    if m_match:
        months = int(m_match.group(1))
    elif y_match:
        months = int(y_match.group(1)) * 12

    return amount, months


# ─────────────────────────────────────────────────────────────
# FINANCIAL FORMULAS (pure functions — easy to test)
# ─────────────────────────────────────────────────────────────

def sip_future_value(monthly: float, annual_rate_pct: float, years: int) -> float:
    """
    SIP future value using the standard formula:
    FV = P * [((1 + r)^n - 1) / r] * (1 + r)
    where r = monthly rate, n = total months.
    """
    if monthly <= 0 or years <= 0:
        return 0.0
    r = annual_rate_pct / 100 / 12
    n = years * 12
    if r == 0:
        return monthly * n
    return monthly * (((1 + r) ** n - 1) / r) * (1 + r)


def budget_split(income: float) -> dict[str, float]:
    """Return the 50/30/20 split for a given monthly income."""
    return {
        "needs":   round(income * 0.50, 2),
        "wants":   round(income * 0.30, 2),
        "savings": round(income * 0.20, 2),
    }


def months_to_goal(target: float, monthly_savings: float) -> int | None:
    """Return number of months needed to reach a savings target. None if impossible."""
    if monthly_savings <= 0:
        return None
    return int(-(-target // monthly_savings))  # ceiling division


# ─────────────────────────────────────────────────────────────
# INTENT REGISTRY
# ─────────────────────────────────────────────────────────────

INTENTS: dict[str, list[str]] = {
    "budget_503020": [
        r"50.?30.?20", r"budget rule", r"how to budget",
        r"\bbudget\b", r"allocat", r"where.*money.*go", r"spend.*income",
    ],
    "emergency_fund": [
        r"emergency fund", r"rainy day", r"safety net",
        r"liquid fund", r"unexpected expense",
    ],
    "sip_compound": [
        r"\bsip\b", r"compound interest", r"compounding",
        r"wealth grow", r"invest.*monthly", r"mutual fund",
        r"long.?term invest", r"power of compound",
    ],
    "debt_payoff": [
        r"\bdebt\b", r"\bloan\b", r"\bemi\b", r"credit card.*pay",
        r"pay off", r"avalanche", r"snowball", r"interest.*debt",
    ],
    "tax_saving": [
        r"\btax\b", r"80c", r"\belss\b", r"\bnps\b", r"\bppf\b",
        r"\bhra\b", r"deduction", r"tax.?sav", r"income tax", r"section 80",
    ],
    "credit_score": [
        r"credit score", r"\bcibil\b", r"credit report",
        r"credit rating", r"improve.*credit", r"credit history",
    ],
    "goal": [
        r"\bgoal\b", r"save for", r"saving for", r"want to buy",
        r"target amount", r"how long.*save", r"saving target",
    ],
    "net_worth": [
        r"net worth", r"total assets", r"total liabilities",
        r"how rich", r"financial position",
    ],
    "expense_summary": [
        r"my expense", r"spending summary", r"where.*i.*spend",
        r"expense breakdown", r"how much.*spent",
    ],
    "greeting": [
        r"^hi$", r"^hello$", r"^hey$", r"good (morning|afternoon|evening)",
        r"^help$", r"^start$",
    ],
}


def match_intent(text: str) -> str | None:
    """
    Return the intent key for the best matching pattern in *text*.
    Returns None if no pattern matches.
    """
    lower = text.lower().strip()
    for intent_key, patterns in INTENTS.items():
        for pattern in patterns:
            if re.search(pattern, lower):
                return intent_key
    return None


# ─────────────────────────────────────────────────────────────
# RESPONSE BUILDERS
# Each function receives the shared `ctx` dict and the raw user
# message, and returns a plain string.
# ─────────────────────────────────────────────────────────────

def _resp_budget(ctx: dict, _user_text: str) -> str:
    income = ctx.get("income")
    if not income:
        return (
            "To give you a personalised 50/30/20 breakdown, I need your monthly income.\n"
            "Just type the number — e.g. '60000'."
        )
    split = budget_split(income)
    lines = [
        f"50/30/20 budget for Rs {income:,.0f}/month:\n",
        f"  NEEDS   (50%) -> Rs {split['needs']:,.0f}",
        f"    Rent, groceries, utilities, transport, insurance",
        f"  WANTS   (30%) -> Rs {split['wants']:,.0f}",
        f"    Dining, entertainment, subscriptions, shopping",
        f"  SAVINGS (20%) -> Rs {split['savings']:,.0f}",
        f"    Emergency fund first, then investments\n",
    ]
    if ctx.get("expenses"):
        total_exp = sum(e["amount"] for e in ctx["expenses"])
        lines.append(
            f"Your logged expenses this month total Rs {total_exp:,.0f}. "
            "See the Expense Tracker tab for a full breakdown."
        )
    return "\n".join(lines)


def _resp_emergency(ctx: dict, _user_text: str) -> str:
    base = (
        "Emergency fund = 3-6 months of essential expenses, kept in a "
        "savings account or liquid mutual fund — never in equities.\n\n"
        "Steps:\n"
        "1. Add up non-negotiable monthly expenses (rent + groceries + EMIs + utilities).\n"
        "2. Multiply by 3 (stable income) or 6 (variable income / dependants).\n"
        "3. Automate a fixed transfer on salary day to a separate account.\n\n"
    )
    income = ctx.get("income")
    if income:
        needs = income * 0.50
        lo, hi = needs * 3, needs * 6
        base += (
            f"Based on your income of Rs {income:,.0f}, your estimated needs "
            f"bucket is Rs {needs:,.0f}/month.\n"
            f"Emergency fund target: Rs {lo:,.0f} (3 months) to Rs {hi:,.0f} (6 months)."
        )
    else:
        base += "Share your monthly income for a personalised target range."
    return base


def _resp_sip(ctx: dict, _user_text: str) -> str:
    income = ctx.get("income")
    base = (
        "SIP (Systematic Investment Plan) invests a fixed amount monthly "
        "into a mutual fund, harnessing rupee cost averaging and compounding.\n\n"
        "Formula: FV = P x [((1 + r)^n - 1) / r] x (1 + r)\n"
        "  P = monthly amount, r = monthly rate, n = months\n\n"
    )
    if income:
        savings = income * 0.20
        fv = sip_future_value(savings, 12, 20)
        base += (
            f"Investing your full savings bucket (Rs {savings:,.0f}/month) "
            f"at 12% p.a. for 20 years grows to Rs {fv:,.0f}.\n\n"
        )
    base += "Use the SIP calculator in the sidebar to model your own numbers."
    return base


def _resp_debt(_ctx: dict, _user_text: str) -> str:
    debts = _ctx.get("debts", [])
    base = (
        "Two proven debt-payoff strategies:\n\n"
        "AVALANCHE — pay minimums on all debts, throw every extra rupee "
        "at the highest-interest debt first. Minimises total interest paid.\n\n"
        "SNOWBALL — pay minimums on all debts, throw every extra rupee "
        "at the smallest balance first. Builds momentum through quick wins.\n\n"
    )
    if debts:
        base += (
            f"You have {len(debts)} debt(s) logged. "
            "Open the Debt Payoff tab for a month-by-month schedule.\n\n"
        )
    else:
        base += "Add your debts in the Debt Payoff tab for a personalised schedule.\n\n"
    base += (
        "Golden rule: never carry a credit card balance month-to-month. "
        "Card interest rates (36-48% p.a.) will outpace any investment return."
    )
    return base


def _resp_tax(ctx: dict, _user_text: str) -> str:
    income = ctx.get("income")
    base = (
        "Key tax-saving instruments under the Indian Income Tax Act:\n\n"
        "Section 80C — Rs 1.5 lakh/year limit:\n"
        "  ELSS mutual funds (3-yr lock-in), PPF (15-yr, tax-free returns),\n"
        "  EPF, LIC premiums, home loan principal.\n\n"
        "Section 80CCD(1B) — extra Rs 50,000 in NPS (above 80C limit).\n\n"
        "Section 80D — health insurance: Rs 25,000 (Rs 50,000 for senior citizens).\n\n"
        "HRA — rent paid? Claim HRA exemption with rent receipts.\n\n"
    )
    if income:
        annual = income * 12
        base += (
            f"On Rs {income:,.0f}/month (Rs {annual:,.0f}/year), maxing "
            f"80C + 80CCD(1B) reduces taxable income by Rs 2,00,000.\n\n"
        )
    base += (
        "Old vs New regime: if total deductions exceed ~Rs 3.75 lakh, "
        "the old regime is usually more beneficial."
    )
    return base


def _resp_credit(_ctx: dict, _user_text: str) -> str:
    return (
        "CIBIL score range: 300-900. Above 750 unlocks the best loan interest rates.\n\n"
        "Score factors:\n"
        "  Payment history (35%) — never miss an EMI or credit card due date.\n"
        "  Credit utilisation (30%) — keep spending below 30% of your credit limit.\n"
        "  Credit age (15%) — do not close old cards.\n"
        "  Credit mix (10%) — a mix of secured and unsecured credit helps.\n"
        "  New inquiries (10%) — each loan application triggers a hard pull.\n\n"
        "Rebuilding a low score: pay on time for 12 consecutive months, "
        "reduce utilisation, and avoid applying for new credit."
    )


def _resp_goal(ctx: dict, user_text: str) -> str:
    amount, months = extract_goal_params(user_text)
    income = ctx.get("income")

    if amount and months:
        monthly_needed = amount / months
        lines = [f"Goal: Rs {amount:,.0f} in {months} month(s)\n",
                 f"Monthly savings required: Rs {monthly_needed:,.0f}"]
        if income:
            savings_available = income * 0.20
            shortfall = monthly_needed - savings_available
            if shortfall <= 0:
                lines.append(
                    f"Your savings bucket (Rs {savings_available:,.0f}/month) "
                    f"covers this. You will have Rs {abs(shortfall) * months:,.0f} left over."
                )
            else:
                ext_months = months_to_goal(amount, savings_available)
                lines.append(
                    f"Your savings bucket (Rs {savings_available:,.0f}/month) is "
                    f"short by Rs {shortfall:,.0f}/month.\n"
                    f"Options: extend the timeline to {ext_months} months, "
                    f"or cut wants spending by Rs {shortfall:,.0f}."
                )
        ctx.setdefault("goals", []).append({
            "name":    user_text[:40],
            "amount":  amount,
            "months":  months,
            "monthly": monthly_needed,
        })
        return "\n".join(lines)

    if amount:
        return f"Target amount: Rs {amount:,.0f}. How many months do you have to reach it?"

    return (
        "Tell me the goal amount and timeline.\n"
        "Example: 'I want to save Rs 50000 for a laptop in 5 months'"
    )


def _resp_networth(ctx: dict, _user_text: str) -> str:
    debts = ctx.get("debts", [])
    total_debt = sum(d["balance"] for d in debts)
    lines = ["Net worth snapshot:\n"]
    if debts:
        lines.append(f"Total liabilities logged: Rs {total_debt:,.0f}")
        for d in debts:
            lines.append(f"  - {d['name']}: Rs {d['balance']:,.0f} @ {d['rate']}% p.a.")
    else:
        lines.append("No debts logged yet. Add them in the Debt Payoff tab.")
    lines.append(
        "\nTo complete the picture, tell me your total savings and investments "
        "(e.g. 'I have 1,50,000 in savings and 2,00,000 in FD')."
    )
    return "\n".join(lines)


def _resp_expense_summary(ctx: dict, _user_text: str) -> str:
    expenses = ctx.get("expenses", [])
    if not expenses:
        return (
            "No expenses logged yet. Go to the Expense Tracker tab to add them. "
            "Once logged, I can give you a full spending analysis here."
        )
    total = sum(e["amount"] for e in expenses)
    by_cat: dict[str, float] = {}
    for e in expenses:
        by_cat[e["category"]] = by_cat.get(e["category"], 0) + e["amount"]

    lines = [f"Expense summary — Rs {total:,.0f} total logged:\n"]
    for cat, amt in sorted(by_cat.items(), key=lambda x: -x[1]):
        pct = amt / total * 100
        lines.append(f"  {cat:<25} Rs {amt:>8,.0f}  ({pct:.1f}%)")

    income = ctx.get("income")
    if income:
        from constants import NEEDS_CATS, WANTS_CATS
        needs_a = sum(e["amount"] for e in expenses if e["category"] in NEEDS_CATS)
        wants_a = sum(e["amount"] for e in expenses if e["category"] in WANTS_CATS)
        lines.append(f"\nActual vs 50/30/20 target on Rs {income:,.0f} income:")
        lines.append(f"  Needs  — actual Rs {needs_a:,.0f} | target Rs {income * 0.5:,.0f}")
        lines.append(f"  Wants  — actual Rs {wants_a:,.0f} | target Rs {income * 0.3:,.0f}")
    return "\n".join(lines)


def _resp_greeting(ctx: dict, _user_text: str) -> str:
    income = ctx.get("income")
    base = (
        "Hello. Here is what I can help you with:\n\n"
        "- Budget breakdown: type your income (e.g. '75000')\n"
        "- Emergency fund: ask 'how much emergency fund do I need?'\n"
        "- Savings goal: ask 'I want to save Rs 45000 in 6 months'\n"
        "- SIP projections: use the sidebar calculator or just ask\n"
        "- Debt payoff: use the Debt Payoff tab\n"
        "- Expense tracker: use the Expense Tracker tab\n"
        "- Tax saving, credit score: just ask\n\n"
    )
    if income:
        base += f"I remember your income is Rs {income:,.0f}. Ask any follow-up question."
    else:
        base += "Start by telling me your monthly income."
    return base


# Map intent keys to their response builder functions
_RESPONSE_MAP = {
    "budget_503020":   _resp_budget,
    "emergency_fund":  _resp_emergency,
    "sip_compound":    _resp_sip,
    "debt_payoff":     _resp_debt,
    "tax_saving":      _resp_tax,
    "credit_score":    _resp_credit,
    "goal":            _resp_goal,
    "net_worth":       _resp_networth,
    "expense_summary": _resp_expense_summary,
    "greeting":        _resp_greeting,
}


# ─────────────────────────────────────────────────────────────
# PUBLIC INTERFACE
# ─────────────────────────────────────────────────────────────
def generate_response(user_text: str, ctx: dict) -> tuple[str, bool]:
    """
    Main entry point for the chatbot engine.
    """
    text = user_text.strip()
    lower = text.lower()

    # 1. Savings / Goal detection (catches phrases like "save 30000 in 3 months")
    if "save" in lower or "goal" in lower or "target" in lower:
        builder = _RESPONSE_MAP.get("savings_goal") or _RESPONSE_MAP.get("goal")
        if builder:
            ctx["last_topic"] = "savings_goal"
            return builder(ctx, text), False

    # 2. Intent matching for other topics
    intent = match_intent(text)
    if intent:
        ctx["last_topic"] = intent
        builder = _RESPONSE_MAP.get(intent)
        if builder:
            return builder(ctx, text), False

    # 3. Income declaration check
    if is_income_message(text):
        income = extract_number(text, min_val=1_000, max_val=10_000_000)
        if income:
            ctx["income"] = income
            ctx["last_topic"] = "budget_503020"
            split = budget_split(income)
            lines = [
                f"Budget breakdown for Rs {income:,.0f}/month:\n",
                f"   NEEDS   (50%) -> Rs {split['needs']:,.0f}",
                f"   WANTS   (30%) -> Rs {split['wants']:,.0f}",
                f"   SAVINGS (20%) -> Rs {split['savings']:,.0f}\n",
                "The charts below show your allocation. "
                "Ask about any category, or tell me a savings goal.",
            ]
            return "\n".join(lines), True

    # 4. Context-aware follow-ups for budget topic
    if ctx.get("last_topic") == "budget_503020" and ctx.get("income"):
        income = ctx["income"]
        if "needs" in lower:
            return (
                f"Needs (50%) = Rs {income * 0.5:,.0f}/month — "
                "rent, groceries, utilities, transport, and insurance.",
                False,
            )
        if "wants" in lower:
            return (
                f"Wants (30%) = Rs {income * 0.3:,.0f}/month — "
                "dining out, entertainment, subscriptions, and shopping.",
                False,
            )
        if "savings" in lower or "invest" in lower:
            return (
                f"Savings (20%) = Rs {income * 0.2:,.0f}/month — "
                "build your emergency fund first, then start a SIP.",
                False,
            )

    # 5. Fallback
    income_hint = (
        f"I still have your income (Rs {ctx['income']:,.0f}) in memory."
        if ctx.get("income")
        else "Start by typing your monthly income (e.g. '75000')."
    )
    return (
        "I did not understand that. You can ask about:\n"
        "- Budget / 50/30/20 rule\n"
        "- Emergency fund\n"
        "- Savings goal (e.g. 'I want Rs 50000 in 4 months')\n"
        "- SIP / compound interest\n"
        "- Debt payoff\n"
        "- Tax saving / credit score\n"
        "- My expenses / net worth\n\n"
        + income_hint,
        False,
    )