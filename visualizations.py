"""
visualizations.py
-----------------
All Plotly chart builders.
Each function is pure: takes data, returns a plotly Figure.
No Streamlit calls, no database calls — easy to unit-test.
"""

import plotly.graph_objects as go
from constants import CHART_BG, CHART_PAPER, CHART_FONT, PALETTE, NEEDS_CATS, WANTS_CATS


# ─────────────────────────────────────────────────────────────
# SHARED LAYOUT HELPER
# ─────────────────────────────────────────────────────────────

def _base_layout(**extra) -> dict:
    """Return a base Plotly layout dict with the dark theme applied."""
    layout = dict(
        paper_bgcolor=CHART_PAPER,
        plot_bgcolor=CHART_BG,
        font=dict(color=CHART_FONT),
        margin=dict(t=60, b=40, l=60, r=20),
        hovermode="x unified",
    )
    layout.update(extra)
    return layout


def _dark_axis(**extra) -> dict:
    return dict(gridcolor="#2a2f3e", color="#9aa0b4", **extra)


# ─────────────────────────────────────────────────────────────
# BUDGET CHARTS
# ─────────────────────────────────────────────────────────────

def budget_pie(income: float) -> go.Figure:
    """Donut chart showing the 50/30/20 split."""
    labels = ["Needs (50%)", "Wants (30%)", "Savings (20%)"]
    values = [income * 0.50, income * 0.30, income * 0.20]

    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        hole=0.45,
        marker=dict(colors=PALETTE[:3], line=dict(color=CHART_BG, width=2)),
        textfont=dict(size=13, color="#ffffff"),
        hovertemplate="<b>%{label}</b><br>Rs %{value:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        **_base_layout(
            title=dict(
                text=f"Allocation  |  Rs {income:,.0f}/month",
                font=dict(size=13, color="#e8e8e8"),
                x=0.5,
            ),
            legend=dict(font=dict(color="#e8e8e8"), bgcolor="rgba(0,0,0,0)"),
            margin=dict(t=50, b=10, l=10, r=10),
        )
    )
    return fig


def budget_bar(income: float) -> go.Figure:
    """Vertical bar chart for Needs / Wants / Savings."""
    categories = ["Needs", "Wants", "Savings"]
    amounts    = [income * 0.50, income * 0.30, income * 0.20]

    fig = go.Figure(go.Bar(
        x=categories,
        y=amounts,
        marker_color=PALETTE[:3],
        text=[f"Rs {v:,.0f}" for v in amounts],
        textposition="outside",
        textfont=dict(color="#e8e8e8", size=12),
        hovertemplate="<b>%{x}</b><br>Rs %{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(**_base_layout(
        xaxis=dict(showgrid=False, color="#e8e8e8"),
        yaxis=dict(**_dark_axis(tickprefix="Rs ")),
        showlegend=False,
        margin=dict(t=10, b=10, l=60, r=10),
    ))
    return fig


# ─────────────────────────────────────────────────────────────
# SIP / COMPOUND CHARTS
# ─────────────────────────────────────────────────────────────

def sip_growth_chart(
    monthly: float,
    annual_rate: float,
    years: int,
) -> tuple[go.Figure, float, float, float]:
    """
    SIP growth curve (portfolio value vs amount invested).

    Returns
    -------
    (fig, final_wealth, final_invested, gains)
    """
    r = annual_rate / 100 / 12
    n = years * 12
    invested, wealth = [], []

    for m in range(1, n + 1):
        ti = monthly * m
        fv = (monthly * (((1 + r) ** m - 1) / r) * (1 + r)) if r else ti
        invested.append(ti)
        wealth.append(fv)

    x = list(range(1, n + 1))
    fw, fi = wealth[-1], invested[-1]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=wealth, mode="lines", name="Portfolio Value",
        line=dict(color="#2563eb", width=2.5),
        fill="tozeroy", fillcolor="rgba(37,99,235,0.1)",
        hovertemplate="Month %{x}<br>Rs %{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=x, y=invested, mode="lines", name="Amount Invested",
        line=dict(color="#7c3aed", width=2, dash="dash"),
        hovertemplate="Month %{x}<br>Rs %{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(**_base_layout(
        title=dict(
            text=(f"SIP Growth  |  Rs {monthly:,.0f}/mo x {years} yr "
                  f"@ {annual_rate}%  ->  Rs {fw:,.0f}"),
            font=dict(size=13, color="#e8e8e8"), x=0.5,
        ),
        xaxis=dict(**_dark_axis(title="Month")),
        yaxis=dict(**_dark_axis(title="Value (Rs)", tickprefix="Rs ")),
        legend=dict(font=dict(color="#e8e8e8"), bgcolor="rgba(0,0,0,0)",
                    orientation="h", y=-0.22),
        margin=dict(t=60, b=80, l=80, r=20),
    ))
    return fig, fw, fi, fw - fi


def compound_lump_chart(
    principal: float,
    annual_rate: float,
    years: int,
    freq: int,
) -> tuple[go.Figure, float]:
    """
    Lump-sum compound interest growth.

    Returns
    -------
    (fig, final_value)
    """
    r = annual_rate / 100
    x_vals = list(range(0, years + 1))
    y_vals = [principal * (1 + r / freq) ** (freq * t) for t in x_vals]
    fv = y_vals[-1]

    fig = go.Figure(go.Scatter(
        x=x_vals, y=y_vals, mode="lines+markers", name="Corpus",
        line=dict(color="#059669", width=2.5), marker=dict(size=5),
        fill="tozeroy", fillcolor="rgba(5,150,105,0.1)",
        hovertemplate="Year %{x}<br>Rs %{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(**_base_layout(
        title=dict(
            text=(f"Compound Growth  |  Rs {principal:,.0f} @ {annual_rate}% "
                  f"x {years} yr  ->  Rs {fv:,.0f}"),
            font=dict(size=13, color="#e8e8e8"), x=0.5,
        ),
        xaxis=dict(**_dark_axis(title="Year")),
        yaxis=dict(**_dark_axis(title="Value (Rs)", tickprefix="Rs ")),
        showlegend=False,
    ))
    return fig, fv


# ─────────────────────────────────────────────────────────────
# EXPENSE CHARTS
# ─────────────────────────────────────────────────────────────

def expense_category_chart(expenses: list[dict]) -> go.Figure:
    """Horizontal bar chart of spending by category."""
    by_cat: dict[str, float] = {}
    for e in expenses:
        by_cat[e["category"]] = by_cat.get(e["category"], 0) + e["amount"]

    cats = list(by_cat.keys())
    vals = list(by_cat.values())
    colors = (PALETTE * ((len(cats) // len(PALETTE)) + 1))[:len(cats)]

    fig = go.Figure(go.Bar(
        x=vals, y=cats, orientation="h",
        marker_color=colors,
        text=[f"Rs {v:,.0f}" for v in vals],
        textposition="outside",
        textfont=dict(color="#e8e8e8", size=11),
        hovertemplate="<b>%{y}</b><br>Rs %{x:,.0f}<extra></extra>",
    ))
    fig.update_layout(**_base_layout(
        xaxis=dict(**_dark_axis(tickprefix="Rs ")),
        yaxis=dict(color="#e8e8e8"),
        showlegend=False,
        margin=dict(t=10, b=10, l=160, r=80),
        height=max(300, len(cats) * 46),
    ))
    return fig


def expense_vs_budget_chart(expenses: list[dict], income: float) -> go.Figure:
    """Grouped bar chart: actual spend vs 50/30/20 targets."""
    needs_a = sum(e["amount"] for e in expenses if e["category"] in NEEDS_CATS)
    wants_a = sum(e["amount"] for e in expenses if e["category"] in WANTS_CATS)
    other_a = sum(
        e["amount"] for e in expenses
        if e["category"] not in NEEDS_CATS and e["category"] not in WANTS_CATS
    )

    labels  = ["Needs", "Wants", "Other / Savings"]
    actual  = [needs_a, wants_a, other_a]
    targets = [income * 0.5, income * 0.3, income * 0.2]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Actual", x=labels, y=actual, marker_color="#2563eb",
        text=[f"Rs {v:,.0f}" for v in actual], textposition="outside",
        textfont=dict(color="#e8e8e8"),
    ))
    fig.add_trace(go.Bar(
        name="50/30/20 Target", x=labels, y=targets,
        marker_color="#7c3aed", opacity=0.6,
        text=[f"Rs {v:,.0f}" for v in targets], textposition="outside",
        textfont=dict(color="#e8e8e8"),
    ))
    fig.update_layout(**_base_layout(
        barmode="group",
        xaxis=dict(color="#e8e8e8"),
        yaxis=dict(**_dark_axis(tickprefix="Rs ")),
        legend=dict(font=dict(color="#e8e8e8"), bgcolor="rgba(0,0,0,0)"),
        margin=dict(t=10, b=10, l=60, r=10),
    ))
    return fig


# ─────────────────────────────────────────────────────────────
# DEBT CHART
# ─────────────────────────────────────────────────────────────

def debt_payoff_chart(
    schedule_avalanche: list[float],
    schedule_snowball: list[float],
) -> go.Figure:
    """Line chart showing remaining total balance over months for both strategies."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=list(range(len(schedule_avalanche))),
        y=schedule_avalanche,
        mode="lines", name="Avalanche",
        line=dict(color="#2563eb", width=2.5),
        hovertemplate="Month %{x}<br>Rs %{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=list(range(len(schedule_snowball))),
        y=schedule_snowball,
        mode="lines", name="Snowball",
        line=dict(color="#7c3aed", width=2, dash="dash"),
        hovertemplate="Month %{x}<br>Rs %{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(**_base_layout(
        title=dict(
            text="Debt Payoff — Remaining Balance Over Time",
            font=dict(size=13, color="#e8e8e8"), x=0.5,
        ),
        xaxis=dict(**_dark_axis(title="Month")),
        yaxis=dict(**_dark_axis(title="Remaining Debt (Rs)", tickprefix="Rs ")),
        legend=dict(font=dict(color="#e8e8e8"), bgcolor="rgba(0,0,0,0)"),
    ))
    return fig


# ─────────────────────────────────────────────────────────────
# GOAL CHART
# ─────────────────────────────────────────────────────────────

def goal_targets_chart(goals: list[dict]) -> go.Figure | None:
    """Bar chart of goal target amounts. Returns None for an empty list."""
    if not goals:
        return None

    names   = [g["name"][:22] for g in goals]
    amounts = [g["amount"]    for g in goals]
    colors  = (PALETTE * ((len(goals) // len(PALETTE)) + 1))[:len(goals)]

    fig = go.Figure(go.Bar(
        x=names, y=amounts, marker_color=colors,
        text=[f"Rs {v:,.0f}" for v in amounts],
        textposition="outside", textfont=dict(color="#e8e8e8"),
        hovertemplate="<b>%{x}</b><br>Rs %{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(**_base_layout(
        xaxis=dict(color="#e8e8e8"),
        yaxis=dict(**_dark_axis(tickprefix="Rs ")),
        showlegend=False,
        margin=dict(t=10, b=10, l=60, r=10),
    ))
    return fig