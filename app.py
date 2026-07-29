import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import re
import json
from datetime import datetime

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Personal Finance Assistant",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# GLOBAL STYLES
# ─────────────────────────────────────────────
st.markdown("""
<style>
html, body, [data-testid="stAppViewContainer"] {
    background-color: #0f1117;
    color: #e8e8e8;
    font-family: 'Inter', 'Helvetica Neue', sans-serif;
}
[data-testid="stSidebar"] {
    background-color: #161b27;
    border-right: 1px solid #2a2f3e;
}
[data-testid="stChatMessage"] {
    background-color: #1a1f2e;
    border-radius: 8px;
    border: 1px solid #2a2f3e;
    margin-bottom: 8px;
}
[data-testid="metric-container"] {
    background-color: #1a1f2e;
    border: 1px solid #2a2f3e;
    border-radius: 8px;
    padding: 12px;
}
.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
    background-color: #161b27;
    border-radius: 8px;
    padding: 4px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 6px;
    color: #9aa0b4;
    font-size: 13px;
    font-weight: 500;
}
.stTabs [aria-selected="true"] {
    background-color: #2563eb !important;
    color: #ffffff !important;
}
.stButton > button {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    font-weight: 500;
    transition: background 0.2s;
}
.stButton > button:hover {
    background-color: #1d4ed8;
    color: #ffffff;
}
.stNumberInput input, .stTextInput input {
    background-color: #1a1f2e;
    color: #e8e8e8;
    border-color: #2a2f3e;
}
#MainMenu, footer, header {visibility: hidden;}
.section-heading {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #5b6380;
    margin: 16px 0 8px 0;
}
.alert-box {
    background-color: #1e2a1e;
    border: 1px solid #2d6a2d;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 8px 0;
    color: #86efac;
    font-size: 13px;
}
.warn-box {
    background-color: #2a1e1e;
    border: 1px solid #6a2d2d;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 8px 0;
    color: #fca5a5;
    font-size: 13px;
}
.info-box {
    background-color: #1a1f2e;
    border: 1px solid #2563eb;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 8px 0;
    color: #93c5fd;
    font-size: 13px;
}
table {width:100%; border-collapse:collapse; font-size:13px;}
th {background:#1a1f2e; color:#9aa0b4; padding:8px 12px; text-align:left; border-bottom:1px solid #2a2f3e;}
td {padding:8px 12px; border-bottom:1px solid #1e2335; color:#e8e8e8;}
tr:hover td {background:#1e2335;}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────
CHART_BG    = "#0f1117"
CHART_PAPER = "#0f1117"
CHART_FONT  = "#9aa0b4"
PALETTE     = ["#2563eb", "#7c3aed", "#059669", "#d97706", "#dc2626", "#0891b2"]

EXPENSE_CATEGORIES = [
    "Rent / Housing",
    "Groceries",
    "Utilities",
    "Transport",
    "Insurance / EMI",
    "Dining Out",
    "Entertainment",
    "Shopping",
    "Subscriptions",
    "Healthcare",
    "Education",
    "Miscellaneous",
]

NEEDS_CATS  = {"Rent / Housing", "Groceries", "Utilities", "Transport", "Insurance / EMI", "Healthcare"}
WANTS_CATS  = {"Dining Out", "Entertainment", "Shopping", "Subscriptions"}
SAVINGS_CATS = {"Education", "Miscellaneous"}

# ─────────────────────────────────────────────
# SESSION STATE INIT
# ─────────────────────────────────────────────
def _init_state():
    defaults = {
        "messages": [
            {
                "role": "assistant",
                "content": (
                    "Hello. I am your Personal Finance Assistant.\n\n"
                    "I track context across our conversation, so feel free to ask "
                    "follow-up questions.\n\n"
                    "What I can help with:\n"
                    "- Budget breakdown (type your income, e.g. '75000')\n"
                    "- Emergency fund planning\n"
                    "- Savings goal calculator\n"
                    "- SIP and compound interest\n"
                    "- Debt payoff strategies and calculator\n"
                    "- Tax saving (80C, NPS, PPF)\n"
                    "- Credit score improvement\n\n"
                    "Use the tabs above to access the Expense Tracker, "
                    "Goal Planner, and Debt Payoff Calculator."
                ),
            }
        ],
        "context": {
            "income": None,
            "expenses": [],
            "goals": [],
            "debts": [],
            "last_topic": None,
            "awaiting": None,
        },
        "show_sip": False,
        "show_lump": False,
        "sip_params": None,
        "lump_params": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()
ctx = st.session_state.context  # shorthand alias


# ─────────────────────────────────────────────
# CHATBOT ENGINE — MULTI-TURN AWARE
# ─────────────────────────────────────────────

INCOME_RE = re.compile(
    r"(?:rs\.?|inr|rupees?|income\s+(?:is\s+)?|salary\s+(?:is\s+|of\s+)?)?"
    r"(\d[\d,]*(?:\.\d+)?)"
    r"(?:\s*(?:rs\.?|inr|rupees?|per\s+month|pm|\/month|\/mo))?",
    re.IGNORECASE,
)

def extract_number(text: str, min_val=0, max_val=1e9):
    for raw in INCOME_RE.findall(text):
        v = float(raw.replace(",", ""))
        if min_val <= v <= max_val:
            return v
    return None

INTENTS = {
    "budget_503020": {
        "patterns": [r"50.?30.?20", r"budget rule", r"how to budget",
                     r"\bbudget\b", r"allocat", r"where.*money.*go", r"spend.*income"],
        "response": lambda ctx: _budget_response(ctx),
    },
    "emergency_fund": {
        "patterns": [r"emergency fund", r"rainy day", r"safety net",
                     r"liquid fund", r"unexpected expense"],
        "response": lambda ctx: _emergency_response(ctx),
    },
    "sip_compound": {
        "patterns": [r"\bsip\b", r"compound interest", r"compounding",
                     r"wealth grow", r"invest.*monthly", r"mutual fund",
                     r"long.?term invest", r"power of compound"],
        "response": lambda ctx: (
            "SIP (Systematic Investment Plan) invests a fixed amount monthly into "
            "a mutual fund — harnessing rupee cost averaging and compounding.\n\n"
            "Formula: FV = P x [((1 + r)^n - 1) / r] x (1 + r)\n"
            "  P = monthly amount, r = monthly rate, n = months\n\n"
            + (f"On your income of Rs {ctx['income']:,.0f}, investing the full savings "
               f"bucket (Rs {ctx['income']*0.20:,.0f}/month) at 12% for 20 years "
               f"grows to Rs {_sip_fv(ctx['income']*0.20, 12, 20):,.0f}.\n\n"
               if ctx.get("income") else "") +
            "Use the SIP calculator in the sidebar to model your own numbers."
        ),
    },
    "debt_payoff": {
        "patterns": [r"\bdebt\b", r"\bloan\b", r"\bemi\b", r"credit card.*pay",
                     r"pay off", r"avalanche", r"snowball", r"interest.*debt"],
        "response": lambda ctx: (
            "Two proven debt-payoff strategies:\n\n"
            "AVALANCHE — pay minimums on all, throw extra money at the "
            "highest-interest debt first. Minimises total interest paid.\n\n"
            "SNOWBALL — pay minimums on all, throw extra money at the "
            "smallest balance first. Builds momentum through quick wins.\n\n"
            + (f"You have {len(ctx['debts'])} debt(s) logged. "
               "Open the Debt Payoff tab for a full month-by-month schedule.\n\n"
               if ctx.get("debts") else
               "Add your debts in the Debt Payoff tab for a personalised schedule.\n\n") +
            "Golden rule: never carry a credit card balance. "
            "Card rates of 36-48% p.a. will outpace any investment return."
        ),
    },
    "tax_saving": {
        "patterns": [r"\btax\b", r"80c", r"\belss\b", r"\bnps\b", r"\bppf\b",
                     r"\bhra\b", r"deduction", r"tax.?sav", r"income tax", r"section 80"],
        "response": lambda ctx: (
            "Key tax-saving instruments (Indian IT Act):\n\n"
            "Section 80C — Rs 1.5 lakh/year limit:\n"
            "  ELSS mutual funds (3-yr lock-in), PPF (15-yr, tax-free), "
            "EPF, LIC premiums, home loan principal.\n\n"
            "Section 80CCD(1B) — extra Rs 50,000 in NPS (above 80C limit).\n\n"
            "Section 80D — health insurance: Rs 25,000 (Rs 50,000 for seniors).\n\n"
            "HRA — rent paid? Claim HRA exemption with rent receipts.\n\n"
            + (f"On your income of Rs {ctx['income']:,.0f}/month "
               f"(Rs {ctx['income']*12:,.0f}/year), maxing 80C + 80CCD1B "
               f"saves Rs 2 lakh in taxable income.\n\n"
               if ctx.get("income") else "") +
            "Old vs New regime: if total deductions exceed ~Rs 3.75 lakh, "
            "old regime is usually better."
        ),
    },
    "credit_score": {
        "patterns": [r"credit score", r"\bcibil\b", r"credit report",
                     r"credit rating", r"improve.*credit", r"credit history"],
        "response": lambda ctx: (
            "CIBIL score: 300-900. Above 750 unlocks best loan rates.\n\n"
            "Score factors:\n"
            "  Payment history (35%) — never miss an EMI or card due date.\n"
            "  Credit utilisation (30%) — keep spending below 30% of your limit.\n"
            "  Credit age (15%) — do not close old cards.\n"
            "  Credit mix (10%) — secured + unsecured credit helps.\n"
            "  New inquiries (10%) — each loan application triggers a hard pull.\n\n"
            "Rebuilding: pay on time for 12 months, cut utilisation, freeze new credit."
        ),
    },
    "goal": {
        "patterns": [r"\bgoal\b", r"save for", r"saving for", r"want to buy",
                     r"target amount", r"how long.*save", r"saving target"],
        "response": lambda ctx: _goal_response(ctx),
    },
    "net_worth": {
        "patterns": [r"net worth", r"total assets", r"total liabilities",
                     r"how rich", r"financial position"],
        "response": lambda ctx: _networth_response(ctx),
    },
    "expense_summary": {
        "patterns": [r"my expense", r"spending summary", r"where.*i.*spend",
                     r"expense breakdown", r"how much.*spent"],
        "response": lambda ctx: _expense_summary_response(ctx),
    },
    "greeting": {
        "patterns": [r"^hi$", r"^hello$", r"^hey$", r"good (morning|afternoon|evening)",
                     r"^help$", r"^start$"],
        "response": lambda ctx: (
            "Hello! Here is what I can do:\n\n"
            "- Budget breakdown: type your income (e.g. '75000')\n"
            "- Emergency fund: ask 'how much emergency fund do I need?'\n"
            "- Savings goals: ask 'I want to save for a laptop worth 45000 in 6 months'\n"
            "- SIP projections: sidebar calculator or just ask\n"
            "- Debt payoff: use the Debt Payoff tab\n"
            "- Expense tracker: use the Expense Tracker tab\n"
            "- Tax saving, credit score: just ask\n\n"
            + (f"I remember your income is Rs {ctx['income']:,.0f}. "
               "Ask any follow-up question."
               if ctx.get("income") else
               "Start by telling me your monthly income.")
        ),
    },
}

# ── Context-aware response helpers ──────────────────────────────────

def _sip_fv(monthly, annual_rate, years):
    r = annual_rate / 100 / 12
    n = years * 12
    if r == 0:
        return monthly * n
    return monthly * (((1 + r) ** n - 1) / r) * (1 + r)

def _budget_response(ctx):
    income = ctx.get("income")
    if not income:
        return (
            "To give you a personalised 50/30/20 breakdown, I need your monthly income.\n"
            "Just type the number — e.g. '60000'."
        )
    needs, wants, savings = income * 0.50, income * 0.30, income * 0.20
    lines = [
        f"50/30/20 budget for Rs {income:,.0f}/month:\n",
        f"  NEEDS   (50%) -> Rs {needs:,.0f}",
        f"    Rent, groceries, utilities, transport, insurance",
        f"  WANTS   (30%) -> Rs {wants:,.0f}",
        f"    Dining, entertainment, subscriptions, shopping",
        f"  SAVINGS (20%) -> Rs {savings:,.0f}",
        f"    Emergency fund first, then investments\n",
    ]
    if ctx.get("expenses"):
        total_exp = sum(e["amount"] for e in ctx["expenses"])
        lines.append(f"Your logged expenses this month: Rs {total_exp:,.0f}. "
                     "See the Expense Tracker tab for a full breakdown.")
    return "\n".join(lines)

def _emergency_response(ctx):
    income = ctx.get("income")
    base = (
        "Emergency fund = 3-6 months of essential expenses, kept in a "
        "savings account or liquid mutual fund — never in equities.\n\n"
        "Steps:\n"
        "1. Add up non-negotiable monthly expenses: rent + groceries + EMIs + utilities.\n"
        "2. Multiply by 3 (stable income) or 6 (variable income / dependants).\n"
        "3. Automate a fixed transfer to a separate account on salary day.\n\n"
    )
    if income:
        needs = income * 0.50
        lo, hi = needs * 3, needs * 6
        base += (
            f"Based on your income of Rs {income:,.0f}, your needs bucket is "
            f"~Rs {needs:,.0f}/month.\n"
            f"Target range: Rs {lo:,.0f} (3 months) to Rs {hi:,.0f} (6 months)."
        )
    else:
        base += "Share your monthly income for a personalised target range."
    return base

def _goal_response(ctx):
    # Try to extract goal amount and timeline from last user message
    # This is called after ctx is updated, so we look at the last user message
    msgs = st.session_state.get("messages", [])
    user_msgs = [m["content"] for m in msgs if m["role"] == "user"]
    last = user_msgs[-1] if user_msgs else ""

    amount = extract_number(last, 1000, 10_000_000)
    months = None
    month_match = re.search(r"(\d+)\s*month", last, re.IGNORECASE)
    year_match  = re.search(r"(\d+)\s*year",  last, re.IGNORECASE)
    if month_match:
        months = int(month_match.group(1))
    elif year_match:
        months = int(year_match.group(1)) * 12

    income = ctx.get("income")

    if amount and months:
        monthly_needed = amount / months
        lines = [
            f"Goal: Rs {amount:,.0f} in {months} month(s)\n",
            f"Monthly savings required: Rs {monthly_needed:,.0f}",
        ]
        if income:
            savings_available = income * 0.20
            shortfall = monthly_needed - savings_available
            if shortfall <= 0:
                lines.append(
                    f"Your savings bucket (Rs {savings_available:,.0f}/month) "
                    f"covers this comfortably. You will have "
                    f"Rs {abs(shortfall)*months:,.0f} left over."
                )
            else:
                lines.append(
                    f"Your savings bucket (Rs {savings_available:,.0f}/month) "
                    f"is short by Rs {shortfall:,.0f}/month.\n"
                    f"Options: extend the timeline to "
                    f"{int(amount / savings_available) + 1} months, "
                    f"or reduce wants spending by Rs {shortfall:,.0f}."
                )
        # Log goal
        ctx["goals"].append({"name": last[:40], "amount": amount, "months": months,
                              "monthly": monthly_needed})
        return "\n".join(lines)

    if amount:
        lines = [f"Target amount: Rs {amount:,.0f}. How many months do you have?"]
        return "\n".join(lines)

    return (
        "Tell me the goal amount and timeline.\n"
        "Example: 'I want to save Rs 50000 for a laptop in 5 months'"
    )

def _networth_response(ctx):
    debts = ctx.get("debts", [])
    total_debt = sum(d["balance"] for d in debts)
    lines = ["Net worth snapshot:\n"]
    if not debts and not ctx.get("income"):
        return (
            "To estimate your net worth, add your debts in the Debt Payoff tab "
            "and tell me your savings / assets.\n"
            "Example: 'I have 50000 in savings and 200000 in FD'"
        )
    if debts:
        lines.append(f"Total liabilities logged: Rs {total_debt:,.0f}")
        for d in debts:
            lines.append(f"  - {d['name']}: Rs {d['balance']:,.0f} @ {d['rate']}% p.a.")
    else:
        lines.append("No debts logged yet. Add them in the Debt Payoff tab.")
    lines.append("\nAdd your assets (savings, FD, investments) in the chat to "
                 "complete the picture.")
    return "\n".join(lines)

def _expense_summary_response(ctx):
    expenses = ctx.get("expenses", [])
    if not expenses:
        return ("No expenses logged yet. Go to the Expense Tracker tab to add them. "
                "I will then give you an analysis here.")
    total = sum(e["amount"] for e in expenses)
    by_cat = {}
    for e in expenses:
        by_cat[e["category"]] = by_cat.get(e["category"], 0) + e["amount"]
    lines = [f"Expense summary — Rs {total:,.0f} total logged:\n"]
    for cat, amt in sorted(by_cat.items(), key=lambda x: -x[1]):
        pct = amt / total * 100
        lines.append(f"  {cat:<25} Rs {amt:>8,.0f}  ({pct:.1f}%)")
    if ctx.get("income"):
        income = ctx["income"]
        needs_total = sum(e["amount"] for e in expenses if e["category"] in NEEDS_CATS)
        wants_total = sum(e["amount"] for e in expenses if e["category"] in WANTS_CATS)
        lines.append(f"\nActual vs 50/30/20 target on Rs {income:,.0f} income:")
        lines.append(f"  Needs  — actual Rs {needs_total:,.0f} | target Rs {income*0.5:,.0f}")
        lines.append(f"  Wants  — actual Rs {wants_total:,.0f} | target Rs {income*0.3:,.0f}")
    return "\n".join(lines)

# ── Core intent router ───────────────────────────────────────────────

def generate_response(user_text: str):
    """Return (response_str, did_extract_income)."""
    global ctx

    # 1. Check for income figure
    income = extract_number(user_text, 1000, 10_000_000)
    if income and not any(kw in user_text.lower() for kw in
                          ["goal", "save for", "target", "buy", "cost", "worth",
                           "balance", "debt", "loan", "emi", "months", "years"]):
        ctx["income"] = income
        ctx["last_topic"] = "budget_503020"
        needs, wants, savings = income * 0.50, income * 0.30, income * 0.20
        lines = [
            f"Budget breakdown for Rs {income:,.0f}/month:\n",
            f"  NEEDS   (50%) -> Rs {needs:,.0f}",
            f"  WANTS   (30%) -> Rs {wants:,.0f}",
            f"  SAVINGS (20%) -> Rs {savings:,.0f}\n",
            "The charts below show your allocation. "
            "Ask me about any category, or tell me your savings goal."
        ]
        return "\n".join(lines), True

    # 2. Intent matching
    lower = user_text.lower().strip()
    for intent_key, data in INTENTS.items():
        for pattern in data["patterns"]:
            if re.search(pattern, lower):
                ctx["last_topic"] = intent_key
                resp = data["response"]
                result = resp(ctx) if callable(resp) else resp
                return result, False

    # 3. Context-aware follow-up
    last_topic = ctx.get("last_topic")
    if last_topic == "budget_503020" and income is None:
        follow_ups = {
            "needs": f"Needs (50%) = Rs {ctx['income']*0.5:,.0f} — covers rent, food, utilities, transport, insurance."
                     if ctx.get("income") else "Tell me your income for a breakdown.",
            "wants": f"Wants (30%) = Rs {ctx['income']*0.3:,.0f} — dining, entertainment, shopping."
                     if ctx.get("income") else "Tell me your income first.",
            "savings": f"Savings (20%) = Rs {ctx['income']*0.2:,.0f} — emergency fund first, then SIP."
                       if ctx.get("income") else "Tell me your income first.",
        }
        for kw, reply in follow_ups.items():
            if kw in lower:
                return reply, False

    # 4. Fallback
    return (
        "I did not understand that. You can ask about:\n"
        "- Budget / 50/30/20 rule\n"
        "- Emergency fund\n"
        "- Savings goal (e.g. 'I want Rs 50000 in 4 months')\n"
        "- SIP / compound interest\n"
        "- Debt payoff\n"
        "- Tax saving / credit score\n"
        "- My expenses / net worth\n\n"
        + (f"I still have your income (Rs {ctx['income']:,.0f}) in memory."
           if ctx.get("income") else "Start by typing your monthly income."),
        False,
    )


# ─────────────────────────────────────────────
# VISUALISATION HELPERS
# ─────────────────────────────────────────────

def budget_pie(income):
    labels = ["Needs (50%)", "Wants (30%)", "Savings (20%)"]
    values = [income * 0.50, income * 0.30, income * 0.20]
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.45,
        marker=dict(colors=PALETTE[:3], line=dict(color=CHART_BG, width=2)),
        textfont=dict(size=13, color="#ffffff"),
        hovertemplate="<b>%{label}</b><br>Rs %{value:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text=f"Allocation  |  Rs {income:,.0f}", font=dict(size=13, color="#e8e8e8"), x=0.5),
        paper_bgcolor=CHART_PAPER, plot_bgcolor=CHART_BG,
        font=dict(color=CHART_FONT),
        legend=dict(font=dict(color="#e8e8e8"), bgcolor="rgba(0,0,0,0)"),
        margin=dict(t=50, b=10, l=10, r=10),
    )
    return fig

def budget_bar(income):
    categories = ["Needs", "Wants", "Savings"]
    amounts = [income * 0.50, income * 0.30, income * 0.20]
    fig = go.Figure(go.Bar(
        x=categories, y=amounts, marker_color=PALETTE[:3],
        text=[f"Rs {v:,.0f}" for v in amounts],
        textposition="outside", textfont=dict(color="#e8e8e8", size=12),
        hovertemplate="<b>%{x}</b><br>Rs %{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor=CHART_PAPER, plot_bgcolor=CHART_BG, font=dict(color=CHART_FONT),
        xaxis=dict(showgrid=False, color="#e8e8e8"),
        yaxis=dict(gridcolor="#2a2f3e", color="#e8e8e8", tickprefix="Rs "),
        margin=dict(t=10, b=10, l=60, r=10), showlegend=False,
    )
    return fig

def sip_growth_chart(monthly, annual_rate, years):
    r = annual_rate / 100 / 12
    months = years * 12
    invested, wealth = [], []
    for m in range(1, months + 1):
        ti = monthly * m
        fv = (monthly * (((1 + r) ** m - 1) / r) * (1 + r)) if r else ti
        invested.append(ti)
        wealth.append(fv)
    x = list(range(1, months + 1))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=wealth, mode="lines", name="Portfolio Value",
        line=dict(color="#2563eb", width=2.5), fill="tozeroy",
        fillcolor="rgba(37,99,235,0.1)",
        hovertemplate="Month %{x}<br>Rs %{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=invested, mode="lines", name="Amount Invested",
        line=dict(color="#7c3aed", width=2, dash="dash"),
        hovertemplate="Month %{x}<br>Rs %{y:,.0f}<extra></extra>"))
    fw, fi = wealth[-1], invested[-1]
    fig.update_layout(
        title=dict(text=f"SIP Growth  |  Rs {monthly:,.0f}/mo x {years}yr @ {annual_rate}%  ->  Rs {fw:,.0f}",
                   font=dict(size=13, color="#e8e8e8"), x=0.5),
        paper_bgcolor=CHART_PAPER, plot_bgcolor=CHART_BG, font=dict(color=CHART_FONT),
        xaxis=dict(title="Month", gridcolor="#2a2f3e", color="#9aa0b4"),
        yaxis=dict(title="Value (Rs)", gridcolor="#2a2f3e", color="#9aa0b4", tickprefix="Rs "),
        legend=dict(font=dict(color="#e8e8e8"), bgcolor="rgba(0,0,0,0)", orientation="h", y=-0.18),
        margin=dict(t=60, b=70, l=80, r=20), hovermode="x unified",
    )
    return fig, fw, fi, fw - fi

def compound_lump_chart(principal, annual_rate, years, freq):
    r = annual_rate / 100
    x_vals = list(range(0, years + 1))
    y_vals = [principal * (1 + r / freq) ** (freq * t) for t in x_vals]
    fig = go.Figure(go.Scatter(
        x=x_vals, y=y_vals, mode="lines+markers", name="Corpus",
        line=dict(color="#059669", width=2.5), marker=dict(size=5),
        fill="tozeroy", fillcolor="rgba(5,150,105,0.1)",
        hovertemplate="Year %{x}<br>Rs %{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text=f"Compound Growth  |  Rs {principal:,.0f} @ {annual_rate}% x {years}yr  ->  Rs {y_vals[-1]:,.0f}",
                   font=dict(size=13, color="#e8e8e8"), x=0.5),
        paper_bgcolor=CHART_PAPER, plot_bgcolor=CHART_BG, font=dict(color=CHART_FONT),
        xaxis=dict(title="Year", gridcolor="#2a2f3e", color="#9aa0b4"),
        yaxis=dict(title="Value (Rs)", gridcolor="#2a2f3e", color="#9aa0b4", tickprefix="Rs "),
        margin=dict(t=60, b=40, l=80, r=20), hovermode="x unified", showlegend=False,
    )
    return fig, y_vals[-1]

def expense_category_chart(expenses):
    by_cat = {}
    for e in expenses:
        by_cat[e["category"]] = by_cat.get(e["category"], 0) + e["amount"]
    cats = list(by_cat.keys())
    vals = list(by_cat.values())
    fig = go.Figure(go.Bar(
        x=vals, y=cats, orientation="h",
        marker_color=PALETTE[:len(cats)] if len(cats) <= len(PALETTE) else PALETTE * 3,
        text=[f"Rs {v:,.0f}" for v in vals], textposition="outside",
        textfont=dict(color="#e8e8e8", size=11),
        hovertemplate="<b>%{y}</b><br>Rs %{x:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor=CHART_PAPER, plot_bgcolor=CHART_BG, font=dict(color=CHART_FONT),
        xaxis=dict(gridcolor="#2a2f3e", color="#9aa0b4", tickprefix="Rs "),
        yaxis=dict(color="#e8e8e8"),
        margin=dict(t=10, b=10, l=160, r=80), showlegend=False,
        height=max(300, len(cats) * 45),
    )
    return fig

def expense_vs_budget_chart(expenses, income):
    needs_a  = sum(e["amount"] for e in expenses if e["category"] in NEEDS_CATS)
    wants_a  = sum(e["amount"] for e in expenses if e["category"] in WANTS_CATS)
    other_a  = sum(e["amount"] for e in expenses
                   if e["category"] not in NEEDS_CATS and e["category"] not in WANTS_CATS)

    labels   = ["Needs", "Wants", "Other"]
    actual   = [needs_a, wants_a, other_a]
    targets  = [income * 0.5, income * 0.3, income * 0.2]

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Actual", x=labels, y=actual, marker_color="#2563eb",
                         text=[f"Rs {v:,.0f}" for v in actual], textposition="outside",
                         textfont=dict(color="#e8e8e8")))
    fig.add_trace(go.Bar(name="Target (50/30/20)", x=labels, y=targets,
                         marker_color="#7c3aed", opacity=0.6,
                         text=[f"Rs {v:,.0f}" for v in targets], textposition="outside",
                         textfont=dict(color="#e8e8e8")))
    fig.update_layout(
        barmode="group",
        paper_bgcolor=CHART_PAPER, plot_bgcolor=CHART_BG, font=dict(color=CHART_FONT),
        xaxis=dict(color="#e8e8e8"), yaxis=dict(gridcolor="#2a2f3e", color="#9aa0b4", tickprefix="Rs "),
        legend=dict(font=dict(color="#e8e8e8"), bgcolor="rgba(0,0,0,0)"),
        margin=dict(t=10, b=10, l=60, r=10),
    )
    return fig

def debt_payoff_chart(schedule_a, schedule_s, label_a="Avalanche", label_s="Snowball"):
    """Plot remaining total balance over months for both strategies."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=list(range(len(schedule_a))), y=schedule_a, mode="lines",
        name=label_a, line=dict(color="#2563eb", width=2.5),
        hovertemplate="Month %{x}<br>Balance: Rs %{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=list(range(len(schedule_s))), y=schedule_s, mode="lines",
        name=label_s, line=dict(color="#7c3aed", width=2, dash="dash"),
        hovertemplate="Month %{x}<br>Balance: Rs %{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text="Debt Payoff: Remaining Balance Over Time",
                   font=dict(size=13, color="#e8e8e8"), x=0.5),
        paper_bgcolor=CHART_PAPER, plot_bgcolor=CHART_BG, font=dict(color=CHART_FONT),
        xaxis=dict(title="Month", gridcolor="#2a2f3e", color="#9aa0b4"),
        yaxis=dict(title="Remaining Debt (Rs)", gridcolor="#2a2f3e", color="#9aa0b4", tickprefix="Rs "),
        legend=dict(font=dict(color="#e8e8e8"), bgcolor="rgba(0,0,0,0)"),
        margin=dict(t=60, b=40, l=80, r=20), hovermode="x unified",
    )
    return fig

def goal_progress_chart(goals):
    if not goals:
        return None
    names   = [g["name"][:20] for g in goals]
    amounts = [g["amount"]    for g in goals]
    fig = go.Figure(go.Bar(
        x=names, y=amounts, marker_color=PALETTE[:len(goals)],
        text=[f"Rs {v:,.0f}" for v in amounts], textposition="outside",
        textfont=dict(color="#e8e8e8"),
        hovertemplate="<b>%{x}</b><br>Rs %{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor=CHART_PAPER, plot_bgcolor=CHART_BG, font=dict(color=CHART_FONT),
        xaxis=dict(color="#e8e8e8"), yaxis=dict(gridcolor="#2a2f3e", tickprefix="Rs "),
        margin=dict(t=10, b=10, l=60, r=10), showlegend=False,
    )
    return fig


# ─────────────────────────────────────────────
# DEBT PAYOFF ENGINE
# ─────────────────────────────────────────────

def simulate_payoff(debts, extra_monthly, strategy="avalanche"):
    """
    Returns (balance_over_months, total_interest, months_to_payoff).
    debts: list of {"name", "balance", "rate", "minimum"}
    """
    import copy
    debts_copy = copy.deepcopy(debts)
    for d in debts_copy:
        d["balance"] = float(d["balance"])
        d["rate"]    = float(d["rate"])
        d["minimum"] = float(d["minimum"])

    balance_history = []
    total_interest  = 0
    month = 0
    max_months = 600

    while any(d["balance"] > 0.01 for d in debts_copy) and month < max_months:
        total_balance = sum(d["balance"] for d in debts_copy)
        balance_history.append(total_balance)

        # Accrue interest
        for d in debts_copy:
            if d["balance"] > 0:
                monthly_interest = d["balance"] * (d["rate"] / 100 / 12)
                d["balance"]    += monthly_interest
                total_interest  += monthly_interest

        # Pay minimums
        for d in debts_copy:
            pay = min(d["minimum"], d["balance"])
            d["balance"] = max(0, d["balance"] - pay)

        # Apply extra payment to target debt
        active = [d for d in debts_copy if d["balance"] > 0.01]
        if active:
            if strategy == "avalanche":
                target = max(active, key=lambda x: x["rate"])
            else:
                target = min(active, key=lambda x: x["balance"])
            target["balance"] = max(0, target["balance"] - extra_monthly)

        month += 1

    balance_history.append(0)
    return balance_history, total_interest, month


# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────

with st.sidebar:
    st.markdown("## Personal Finance Assistant")
    st.markdown(
        "<div style='font-size:12px;color:#5b6380;margin-bottom:16px;'>"
        "Offline | Rule-Based | No API Required"
        "</div>",
        unsafe_allow_html=True,
    )

    # Show memory context if income known
    if ctx.get("income"):
        st.markdown(
            f"<div class='info-box'>"
            f"Income in memory: Rs {ctx['income']:,.0f}/mo<br>"
            f"Expenses logged: {len(ctx['expenses'])}<br>"
            f"Goals set: {len(ctx['goals'])}<br>"
            f"Debts tracked: {len(ctx['debts'])}"
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div class='section-heading'>Quick Topics</div>", unsafe_allow_html=True)

    QUICK_TOPICS = [
        ("50/30/20 Rule",    "Explain my budget using the 50/30/20 rule"),
        ("Emergency Fund",   "How do I build an emergency fund?"),
        ("SIP Basics",       "What is SIP and how does compounding work?"),
        ("Debt Payoff",      "What are the best debt payoff strategies?"),
        ("Tax Saving 80C",   "Explain tax saving under section 80C"),
        ("Credit Score",     "How can I improve my CIBIL credit score?"),
        ("My Expenses",      "Give me my expense summary"),
        ("Net Worth",        "What is my current net worth?"),
    ]

    for label, prompt in QUICK_TOPICS:
        if st.button(label, use_container_width=True, key=f"qt_{label}"):
            st.session_state.messages.append({"role": "user", "content": prompt})
            response, got_income = generate_response(prompt)
            st.session_state.messages.append({"role": "assistant", "content": response})
            st.rerun()

    st.divider()

    st.markdown("<div class='section-heading'>SIP / Compound Calculator</div>",
                unsafe_allow_html=True)

    calc_mode = st.radio("calc_mode", ["SIP (Monthly)", "Lump Sum"],
                         horizontal=True, label_visibility="collapsed")

    if calc_mode == "SIP (Monthly)":
        sip_amount = st.number_input("Monthly SIP (Rs)", min_value=100,
                                     max_value=500000, value=5000, step=500)
        sip_rate   = st.slider("Annual return (%)", 4.0, 20.0, 12.0, 0.5)
        sip_years  = st.slider("Duration (years)", 1, 40, 10)
        if st.button("Plot SIP Growth", use_container_width=True):
            st.session_state["show_sip"]    = True
            st.session_state["show_lump"]   = False
            st.session_state["sip_params"]  = (sip_amount, sip_rate, sip_years)
    else:
        lump_principal = st.number_input("Principal (Rs)", min_value=1000,
                                         max_value=10000000, value=100000, step=5000)
        lump_rate  = st.slider("Annual return (%)", 4.0, 20.0, 10.0, 0.5)
        lump_years = st.slider("Duration (years)", 1, 40, 10)
        comp_freq  = st.selectbox("Compounding frequency",
                                  ["Annually (1x)", "Semi-Annually (2x)",
                                   "Quarterly (4x)", "Monthly (12x)"])
        freq_map = {"Annually (1x)": 1, "Semi-Annually (2x)": 2,
                    "Quarterly (4x)": 4, "Monthly (12x)": 12}
        if st.button("Plot Compound Growth", use_container_width=True):
            st.session_state["show_lump"]    = True
            st.session_state["show_sip"]     = False
            st.session_state["lump_params"]  = (
                lump_principal, lump_rate, lump_years, freq_map[comp_freq])

    st.divider()
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = [{
            "role": "assistant",
            "content": "Chat cleared. How can I help with your finances?",
        }]
        # Preserve context (income, expenses, goals, debts) intentionally
        st.session_state["show_sip"]  = False
        st.session_state["show_lump"] = False
        st.rerun()

    if st.button("Reset Everything", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()


# ─────────────────────────────────────────────
# MAIN CONTENT — TABS
# ─────────────────────────────────────────────

st.markdown(
    "<h2 style='margin:0;padding:0 0 4px 0;color:#e8e8e8;font-weight:700;'>"
    "Personal Finance Assistant</h2>"
    "<p style='margin:0;padding:0 0 16px 0;color:#5b6380;font-size:13px;'>"
    "Offline — rule-based — no API required</p>",
    unsafe_allow_html=True,
)

TAB_CHAT, TAB_EXPENSE, TAB_GOAL, TAB_DEBT = st.tabs([
    "Chat",
    "Expense Tracker",
    "Goal Planner",
    "Debt Payoff",
])


# ══════════════════════════════════════════════
# TAB 1 — CHAT
# ══════════════════════════════════════════════

with TAB_CHAT:
    # ── SIP / Lump-sum chart panels ──
    if st.session_state.get("show_sip") and st.session_state.get("sip_params"):
        monthly, rate, years = st.session_state["sip_params"]
        fig, fw, fi, gains = sip_growth_chart(monthly, rate, years)
        st.plotly_chart(fig, use_container_width=True)
        c1, c2, c3 = st.columns(3)
        c1.metric("Total Invested",  f"Rs {fi:,.0f}")
        c2.metric("Portfolio Value", f"Rs {fw:,.0f}")
        c3.metric("Wealth Gained",   f"Rs {gains:,.0f}")
        st.divider()

    if st.session_state.get("show_lump") and st.session_state.get("lump_params"):
        principal, rate, years, freq = st.session_state["lump_params"]
        fig, fv = compound_lump_chart(principal, rate, years, freq)
        st.plotly_chart(fig, use_container_width=True)
        c1, c2, c3 = st.columns(3)
        c1.metric("Principal",   f"Rs {principal:,.0f}")
        c2.metric("Final Value", f"Rs {fv:,.0f}")
        c3.metric("Gain",        f"Rs {fv-principal:,.0f}")
        st.divider()

    # ── Budget charts ──
    if ctx.get("income"):
        income = ctx["income"]
        col_pie, col_bar = st.columns(2)
        with col_pie:
            st.plotly_chart(budget_pie(income), use_container_width=True)
        with col_bar:
            st.plotly_chart(budget_bar(income), use_container_width=True)
        m1, m2, m3 = st.columns(3)
        m1.metric("Needs (50%)",   f"Rs {income*0.5:,.0f}")
        m2.metric("Wants (30%)",   f"Rs {income*0.3:,.0f}")
        m3.metric("Savings (20%)", f"Rs {income*0.2:,.0f}")
        st.divider()

    # ── Chat messages ──
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ── Chat input ──
    user_input = st.chat_input("Ask about budgeting, SIP, goals, taxes, credit...")

    if user_input and user_input.strip():
        st.session_state.messages.append({"role": "user", "content": user_input.strip()})
        response, got_income = generate_response(user_input.strip())
        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()


# ══════════════════════════════════════════════
# TAB 2 — EXPENSE TRACKER
# ══════════════════════════════════════════════

with TAB_EXPENSE:
    st.markdown("### Expense Tracker")
    st.markdown(
        "<div class='info-box'>Log your monthly expenses by category. "
        "The chatbot reads these when you ask for a spending summary or budget analysis.</div>",
        unsafe_allow_html=True,
    )

    # ── Add expense form ──
    with st.expander("Add an expense", expanded=not bool(ctx["expenses"])):
        col_cat, col_amt, col_note = st.columns([2, 1, 2])
        with col_cat:
            exp_cat = st.selectbox("Category", EXPENSE_CATEGORIES, key="exp_cat")
        with col_amt:
            exp_amt = st.number_input("Amount (Rs)", min_value=1, max_value=1000000,
                                      value=1000, step=100, key="exp_amt")
        with col_note:
            exp_note = st.text_input("Note (optional)", key="exp_note",
                                     placeholder="e.g. Zomato, Netflix")
        if st.button("Add Expense", key="add_exp"):
            ctx["expenses"].append({
                "category": exp_cat,
                "amount":   exp_amt,
                "note":     exp_note,
                "date":     datetime.now().strftime("%d %b"),
            })
            st.success(f"Added Rs {exp_amt:,.0f} under {exp_cat}.")
            st.rerun()

    expenses = ctx["expenses"]

    if not expenses:
        st.markdown(
            "<div class='warn-box'>No expenses logged yet. "
            "Use the form above to add them.</div>",
            unsafe_allow_html=True,
        )
    else:
        total_exp = sum(e["amount"] for e in expenses)

        # ── Summary metrics ──
        income = ctx.get("income")
        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Total Logged", f"Rs {total_exp:,.0f}")
        if income:
            col_b.metric("vs Income", f"Rs {income:,.0f}",
                         delta=f"Rs {income - total_exp:,.0f} unallocated",
                         delta_color="normal")
            col_c.metric("Savings Buffer",
                         f"Rs {max(0, income - total_exp):,.0f}",
                         delta=f"{max(0,(income-total_exp)/income*100):.1f}% of income")
        st.divider()

        # ── Charts ──
        chart_col, vs_col = st.columns(2)
        with chart_col:
            st.markdown("<div class='section-heading'>Spending by Category</div>",
                        unsafe_allow_html=True)
            st.plotly_chart(expense_category_chart(expenses), use_container_width=True)
        with vs_col:
            if income:
                st.markdown("<div class='section-heading'>Actual vs 50/30/20 Target</div>",
                            unsafe_allow_html=True)
                st.plotly_chart(expense_vs_budget_chart(expenses, income),
                                use_container_width=True)
            else:
                st.markdown(
                    "<div class='warn-box'>Tell me your income in the chat "
                    "to see an Actual vs Budget comparison.</div>",
                    unsafe_allow_html=True,
                )

        st.divider()

        # ── Overspend warnings ──
        if income:
            needs_a  = sum(e["amount"] for e in expenses if e["category"] in NEEDS_CATS)
            wants_a  = sum(e["amount"] for e in expenses if e["category"] in WANTS_CATS)
            if needs_a > income * 0.5:
                st.markdown(
                    f"<div class='warn-box'>Needs spending (Rs {needs_a:,.0f}) "
                    f"exceeds the 50% target (Rs {income*0.5:,.0f}). "
                    f"Review fixed costs like rent or subscriptions.</div>",
                    unsafe_allow_html=True,
                )
            if wants_a > income * 0.3:
                st.markdown(
                    f"<div class='warn-box'>Wants spending (Rs {wants_a:,.0f}) "
                    f"exceeds the 30% target (Rs {income*0.3:,.0f}). "
                    f"Consider trimming dining or entertainment.</div>",
                    unsafe_allow_html=True,
                )
            if needs_a <= income * 0.5 and wants_a <= income * 0.3:
                st.markdown(
                    "<div class='alert-box'>Spending is within 50/30/20 targets.</div>",
                    unsafe_allow_html=True,
                )

        # ── Expense table ──
        st.markdown("<div class='section-heading'>Expense Log</div>",
                    unsafe_allow_html=True)
        df = pd.DataFrame(expenses)
        df["amount"] = df["amount"].apply(lambda x: f"Rs {x:,.0f}")
        st.dataframe(
            df.rename(columns={"category": "Category", "amount": "Amount",
                                "note": "Note", "date": "Date"}),
            use_container_width=True, hide_index=True,
        )

        col_del, _ = st.columns([1, 3])
        with col_del:
            del_idx = st.number_input("Delete row #", min_value=1,
                                      max_value=len(expenses), value=1, step=1,
                                      key="del_exp_idx")
            if st.button("Delete Row", key="del_exp_btn"):
                ctx["expenses"].pop(int(del_idx) - 1)
                st.rerun()

        if st.button("Clear All Expenses", key="clr_exp"):
            ctx["expenses"] = []
            st.rerun()


# ══════════════════════════════════════════════
# TAB 3 — GOAL PLANNER
# ══════════════════════════════════════════════

with TAB_GOAL:
    st.markdown("### Savings Goal Planner")
    st.markdown(
        "<div class='info-box'>Set a financial target. "
        "The planner checks it against your income and tells you "
        "whether it is achievable within the timeline.</div>",
        unsafe_allow_html=True,
    )

    income = ctx.get("income")
    if not income:
        st.markdown(
            "<div class='warn-box'>Set your income first — "
            "type it in the Chat tab (e.g. '75000').</div>",
            unsafe_allow_html=True,
        )

    with st.expander("Add a savings goal", expanded=True):
        g_col1, g_col2, g_col3 = st.columns(3)
        with g_col1:
            g_name   = st.text_input("Goal name", placeholder="Laptop, Holiday, Emergency Fund",
                                     key="g_name")
        with g_col2:
            g_amount = st.number_input("Target amount (Rs)", min_value=100, max_value=10000000,
                                       value=50000, step=1000, key="g_amount")
        with g_col3:
            g_months = st.number_input("Months to achieve", min_value=1, max_value=360,
                                       value=6, step=1, key="g_months")

        if st.button("Add Goal", key="add_goal"):
            if g_name.strip():
                monthly_needed = g_amount / g_months
                ctx["goals"].append({
                    "name":    g_name.strip(),
                    "amount":  g_amount,
                    "months":  g_months,
                    "monthly": monthly_needed,
                })
                st.rerun()
            else:
                st.warning("Enter a goal name.")

    goals = ctx["goals"]

    if not goals:
        st.markdown(
            "<div class='warn-box'>No goals set yet. Use the form above.</div>",
            unsafe_allow_html=True,
        )
    else:
        savings_available = (income * 0.20) if income else None

        # ── Goal cards ──
        for i, g in enumerate(goals):
            monthly_needed = g["monthly"]
            feasible = (savings_available is not None and
                        monthly_needed <= savings_available)
            border_color = "#2d6a2d" if feasible else "#6a2d2d"
            status_text  = (
                f"Feasible — requires Rs {monthly_needed:,.0f}/mo "
                f"(savings bucket: Rs {savings_available:,.0f}/mo)"
                if feasible and savings_available
                else (
                    f"Tight — needs Rs {monthly_needed:,.0f}/mo but "
                    f"savings bucket is Rs {savings_available:,.0f}/mo"
                    if savings_available
                    else "Set your income in Chat to check feasibility"
                )
            )

            st.markdown(
                f"<div style='background:#1a1f2e;border:1px solid {border_color};"
                f"border-radius:8px;padding:14px 18px;margin-bottom:10px;'>"
                f"<strong style='color:#e8e8e8;font-size:15px;'>{g['name']}</strong>"
                f"<span style='color:#5b6380;font-size:12px;margin-left:12px;'>"
                f"Rs {g['amount']:,.0f} in {g['months']} month(s)</span><br>"
                f"<span style='color:#9aa0b4;font-size:13px;margin-top:4px;display:block;'>"
                f"Monthly required: <strong style='color:#e8e8e8;'>Rs {monthly_needed:,.0f}</strong>"
                f"  &nbsp;|&nbsp;  {status_text}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )

        # ── Goal chart ──
        fig = goal_progress_chart(goals)
        if fig:
            st.plotly_chart(fig, use_container_width=True)

        # ── Goal summary table ──
        if income and savings_available:
            total_monthly_goals = sum(g["monthly"] for g in goals)
            remaining = savings_available - total_monthly_goals
            if remaining >= 0:
                st.markdown(
                    f"<div class='alert-box'>All goals combined require "
                    f"Rs {total_monthly_goals:,.0f}/mo. "
                    f"Your savings bucket covers this with "
                    f"Rs {remaining:,.0f}/mo to spare.</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"<div class='warn-box'>Goals combined require "
                    f"Rs {total_monthly_goals:,.0f}/mo but savings bucket is "
                    f"Rs {savings_available:,.0f}/mo — "
                    f"Rs {abs(remaining):,.0f}/mo short. "
                    f"Extend timelines or reduce wants spending.</div>",
                    unsafe_allow_html=True,
                )

        if st.button("Clear All Goals", key="clr_goals"):
            ctx["goals"] = []
            st.rerun()


# ══════════════════════════════════════════════
# TAB 4 — DEBT PAYOFF
# ══════════════════════════════════════════════

with TAB_DEBT:
    st.markdown("### Debt Payoff Calculator")
    st.markdown(
        "<div class='info-box'>Add all your debts (credit cards, personal loans, "
        "car loans, etc.). The calculator generates a month-by-month payoff "
        "schedule for both Avalanche and Snowball strategies and compares "
        "total interest paid.</div>",
        unsafe_allow_html=True,
    )

    # ── Add debt form ──
    with st.expander("Add a debt", expanded=not bool(ctx["debts"])):
        d_col1, d_col2, d_col3, d_col4 = st.columns(4)
        with d_col1:
            d_name    = st.text_input("Debt name", placeholder="Credit Card, Car Loan",
                                      key="d_name")
        with d_col2:
            d_balance = st.number_input("Outstanding balance (Rs)", min_value=100,
                                        max_value=10000000, value=50000, step=1000, key="d_bal")
        with d_col3:
            d_rate    = st.number_input("Annual interest rate (%)", min_value=0.1,
                                        max_value=60.0, value=18.0, step=0.5, key="d_rate")
        with d_col4:
            d_min     = st.number_input("Minimum monthly payment (Rs)", min_value=100,
                                        max_value=100000, value=2000, step=100, key="d_min")

        if st.button("Add Debt", key="add_debt"):
            if d_name.strip():
                ctx["debts"].append({
                    "name":    d_name.strip(),
                    "balance": d_balance,
                    "rate":    d_rate,
                    "minimum": d_min,
                })
                st.rerun()
            else:
                st.warning("Enter a debt name.")

    debts = ctx["debts"]

    if not debts:
        st.markdown(
            "<div class='warn-box'>No debts added yet. Use the form above.</div>",
            unsafe_allow_html=True,
        )
    else:
        # ── Debt summary ──
        total_balance  = sum(d["balance"]  for d in debts)
        total_minimums = sum(d["minimum"]  for d in debts)

        m1, m2, m3 = st.columns(3)
        m1.metric("Total Debt",           f"Rs {total_balance:,.0f}")
        m2.metric("Total Min. Payments",  f"Rs {total_minimums:,.0f}/mo")
        income = ctx.get("income")
        if income:
            m3.metric("Debt-to-Income Ratio",
                      f"{total_balance / income:.1f}x monthly income")

        # ── Debt table ──
        st.markdown("<div class='section-heading'>Your Debts</div>",
                    unsafe_allow_html=True)
        rows = ""
        for i, d in enumerate(debts, 1):
            rows += (
                f"<tr><td>{i}</td><td>{d['name']}</td>"
                f"<td>Rs {d['balance']:,.0f}</td>"
                f"<td>{d['rate']}%</td>"
                f"<td>Rs {d['minimum']:,.0f}</td></tr>"
            )
        st.markdown(
            f"<table><thead><tr>"
            f"<th>#</th><th>Name</th><th>Balance</th>"
            f"<th>Rate (p.a.)</th><th>Min. Payment</th>"
            f"</tr></thead><tbody>{rows}</tbody></table>",
            unsafe_allow_html=True,
        )

        st.divider()

        # ── Extra payment slider ──
        st.markdown("<div class='section-heading'>Run Payoff Simulation</div>",
                    unsafe_allow_html=True)
        extra = st.slider(
            "Extra monthly payment above minimums (Rs)",
            min_value=0, max_value=50000,
            value=min(2000, int(income * 0.05) if income else 2000),
            step=500, key="extra_payment",
        )

        if st.button("Run Simulation", key="run_sim", use_container_width=False):
            with st.spinner("Calculating..."):
                sched_a, int_a, months_a = simulate_payoff(debts, extra, "avalanche")
                sched_s, int_s, months_s = simulate_payoff(debts, extra, "snowball")

            st.divider()

            # ── Comparison metrics ──
            r1, r2, r3, r4 = st.columns(4)
            r1.metric("Avalanche — Months",   f"{months_a} mo")
            r2.metric("Avalanche — Interest", f"Rs {int_a:,.0f}")
            r3.metric("Snowball — Months",    f"{months_s} mo")
            r4.metric("Snowball — Interest",  f"Rs {int_s:,.0f}")

            interest_saved = int_s - int_a
            if interest_saved > 0:
                st.markdown(
                    f"<div class='alert-box'>Avalanche saves you "
                    f"Rs {interest_saved:,.0f} in interest compared to Snowball.</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"<div class='info-box'>Both strategies pay off in "
                    f"similar time. Snowball may feel more motivating.</div>",
                    unsafe_allow_html=True,
                )

            # ── Payoff chart ──
            fig = debt_payoff_chart(sched_a, sched_s)
            st.plotly_chart(fig, use_container_width=True)

            # ── Month-by-month table (first 24 months) ──
            st.markdown(
                "<div class='section-heading'>Month-by-Month Schedule (first 24 months)</div>",
                unsafe_allow_html=True,
            )
            table_rows = min(24, min(len(sched_a), len(sched_s)))
            rows_html = ""
            for m in range(table_rows):
                bal_a = sched_a[m] if m < len(sched_a) else 0
                bal_s = sched_s[m] if m < len(sched_s) else 0
                rows_html += (
                    f"<tr><td>{m}</td>"
                    f"<td>Rs {bal_a:,.0f}</td>"
                    f"<td>Rs {bal_s:,.0f}</td></tr>"
                )
            st.markdown(
                f"<table><thead><tr>"
                f"<th>Month</th>"
                f"<th>Balance (Avalanche)</th>"
                f"<th>Balance (Snowball)</th>"
                f"</tr></thead><tbody>{rows_html}</tbody></table>",
                unsafe_allow_html=True,
            )

        st.divider()

        col_del_d, _ = st.columns([1, 3])
        with col_del_d:
            del_d_idx = st.number_input("Delete debt #", min_value=1,
                                        max_value=len(debts), value=1, step=1,
                                        key="del_debt_idx")
            if st.button("Delete Debt", key="del_debt_btn"):
                ctx["debts"].pop(int(del_d_idx) - 1)
                st.rerun()

        if st.button("Clear All Debts", key="clr_debts"):
            ctx["debts"] = []
            st.rerun()

