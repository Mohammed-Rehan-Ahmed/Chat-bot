"""
debt_engine.py
--------------
Pure-Python debt payoff simulation.
No Streamlit, no database — only math.
Both strategies (Avalanche and Snowball) are implemented as the same
generic function with a pluggable sort key, making them easy to test.
"""

import copy
from typing import Literal

Strategy = Literal["avalanche", "snowball"]


# ─────────────────────────────────────────────────────────────
# CORE SIMULATION
# ─────────────────────────────────────────────────────────────

def simulate_payoff(
    debts: list[dict],
    extra_monthly: float,
    strategy: Strategy = "avalanche",
    max_months: int = 600,
) -> tuple[list[float], float, int]:
    """
    Simulate month-by-month debt repayment.

    Parameters
    ----------
    debts : list of dicts
        Each dict must have keys: "balance" (float), "rate" (float, annual %),
        "minimum" (float, monthly minimum payment).
    extra_monthly : float
        Extra rupees applied to the target debt each month above the minimums.
    strategy : "avalanche" | "snowball"
        avalanche — target the highest-rate debt first.
        snowball  — target the lowest-balance debt first.
    max_months : int
        Safety cap to prevent infinite loops for zero-payment edge cases.

    Returns
    -------
    (balance_history, total_interest_paid, months_taken)
        balance_history : list of total remaining balances, one entry per month
                          (month 0 = starting balance, last entry = 0).
        total_interest_paid : cumulative interest accrued over the simulation.
        months_taken : number of months until all debts are cleared.
    """
    if not debts:
        return [0.0], 0.0, 0

    working = _normalise(debts)
    balance_history: list[float] = []
    total_interest: float = 0.0
    month: int = 0

    while _any_remaining(working) and month < max_months:
        balance_history.append(_total_balance(working))

        # Step 1 — accrue monthly interest on each active debt
        for d in working:
            if d["balance"] > 0.01:
                interest = d["balance"] * (d["rate"] / 100 / 12)
                d["balance"] += interest
                total_interest += interest

        # Step 2 — pay minimums
        for d in working:
            payment = min(d["minimum"], d["balance"])
            d["balance"] = max(0.0, d["balance"] - payment)

        # Step 3 — apply extra payment to the strategy-selected target
        active = [d for d in working if d["balance"] > 0.01]
        if active and extra_monthly > 0:
            target = _pick_target(active, strategy)
            target["balance"] = max(0.0, target["balance"] - extra_monthly)

        month += 1

    balance_history.append(0.0)
    return balance_history, round(total_interest, 2), month


def compare_strategies(
    debts: list[dict],
    extra_monthly: float,
    max_months: int = 600,
) -> dict:
    """
    Run both strategies and return a comparison dict.

    Returns
    -------
    dict with keys:
        avalanche_history, avalanche_interest, avalanche_months,
        snowball_history,  snowball_interest,  snowball_months,
        interest_saved_by_avalanche
    """
    hist_a, int_a, mo_a = simulate_payoff(debts, extra_monthly, "avalanche", max_months)
    hist_s, int_s, mo_s = simulate_payoff(debts, extra_monthly, "snowball",  max_months)
    return {
        "avalanche_history":  hist_a,
        "avalanche_interest": int_a,
        "avalanche_months":   mo_a,
        "snowball_history":   hist_s,
        "snowball_interest":  int_s,
        "snowball_months":    mo_s,
        "interest_saved_by_avalanche": round(int_s - int_a, 2),
    }


def payoff_schedule_table(
    debts: list[dict],
    extra_monthly: float,
    strategy: Strategy = "avalanche",
    num_months: int = 24,
) -> list[dict]:
    """
    Return a row-per-month table for the first *num_months* months.
    Each row: {"month": int, "total_balance": float, "interest_accrued": float}
    """
    working = _normalise(debts)
    rows: list[dict] = []
    month = 0
    max_months = 600

    while _any_remaining(working) and month < max_months and month < num_months:
        total_bal = _total_balance(working)
        interest_this_month = 0.0

        for d in working:
            if d["balance"] > 0.01:
                interest = d["balance"] * (d["rate"] / 100 / 12)
                d["balance"] += interest
                interest_this_month += interest

        for d in working:
            payment = min(d["minimum"], d["balance"])
            d["balance"] = max(0.0, d["balance"] - payment)

        active = [d for d in working if d["balance"] > 0.01]
        if active and extra_monthly > 0:
            target = _pick_target(active, strategy)
            target["balance"] = max(0.0, target["balance"] - extra_monthly)

        rows.append({
            "month":            month,
            "total_balance":    round(total_bal, 2),
            "interest_accrued": round(interest_this_month, 2),
        })
        month += 1

    return rows


# ─────────────────────────────────────────────────────────────
# PRIVATE HELPERS
# ─────────────────────────────────────────────────────────────

def _normalise(debts: list[dict]) -> list[dict]:
    """Deep-copy and coerce all numeric fields to float."""
    result = []
    for d in debts:
        result.append({
            "name":    d.get("name", "Unnamed"),
            "balance": float(d["balance"]),
            "rate":    float(d["rate"]),
            "minimum": float(d["minimum"]),
        })
    return result


def _any_remaining(debts: list[dict]) -> bool:
    return any(d["balance"] > 0.01 for d in debts)


def _total_balance(debts: list[dict]) -> float:
    return sum(d["balance"] for d in debts)


def _pick_target(active: list[dict], strategy: Strategy) -> dict:
    if strategy == "avalanche":
        return max(active, key=lambda d: d["rate"])
    return min(active, key=lambda d: d["balance"])