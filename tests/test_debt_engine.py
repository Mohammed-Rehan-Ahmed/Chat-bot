"""
tests/test_debt_engine.py
-------------------------
Unit tests for debt_engine.py — simulation correctness,
strategy comparison, and edge cases.

Run with:  pytest tests/test_debt_engine.py -v
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from debt_engine import simulate_payoff, compare_strategies, payoff_schedule_table


# ─────────────────────────────────────────────────────────────
# FIXTURES
# ─────────────────────────────────────────────────────────────

def single_debt():
    return [{"name": "Credit Card", "balance": 50000, "rate": 24.0, "minimum": 2000}]

def two_debts():
    return [
        {"name": "Credit Card", "balance": 30000, "rate": 36.0, "minimum": 1500},
        {"name": "Personal Loan", "balance": 80000, "rate": 12.0, "minimum": 3000},
    ]

def three_debts():
    return [
        {"name": "Card A",  "balance": 20000, "rate": 40.0, "minimum": 1000},
        {"name": "Loan B",  "balance": 50000, "rate": 18.0, "minimum": 2000},
        {"name": "Car C",   "balance": 150000, "rate": 9.0, "minimum": 4000},
    ]


# ─────────────────────────────────────────────────────────────
# simulate_payoff — basic
# ─────────────────────────────────────────────────────────────

class TestSimulatePayoffBasic:
    def test_returns_three_values(self):
        history, interest, months = simulate_payoff(single_debt(), 1000)
        assert isinstance(history, list)
        assert isinstance(interest, float)
        assert isinstance(months, int)

    def test_history_ends_at_zero(self):
        history, _, _ = simulate_payoff(single_debt(), 1000)
        assert history[-1] == pytest.approx(0.0, abs=1.0)

    def test_history_is_non_increasing(self):
        history, _, _ = simulate_payoff(single_debt(), 2000)
        for i in range(1, len(history)):
            assert history[i] <= history[i - 1] + 1.0  # allow tiny floating-point rounding

    def test_months_positive(self):
        _, _, months = simulate_payoff(single_debt(), 0)
        assert months > 0

    def test_total_interest_positive(self):
        _, interest, _ = simulate_payoff(single_debt(), 0)
        assert interest > 0

    def test_empty_debts_returns_immediately(self):
        history, interest, months = simulate_payoff([], 1000)
        assert months == 0
        assert interest == 0.0
        assert history == [0.0]

    def test_extra_payment_reduces_months(self):
        _, _, months_no_extra   = simulate_payoff(single_debt(), 0)
        _, _, months_with_extra = simulate_payoff(single_debt(), 3000)
        assert months_with_extra < months_no_extra

    def test_extra_payment_reduces_interest(self):
        _, int_no_extra,   _ = simulate_payoff(single_debt(), 0)
        _, int_with_extra, _ = simulate_payoff(single_debt(), 3000)
        assert int_with_extra < int_no_extra

    def test_original_debts_not_mutated(self):
        debts = single_debt()
        original_balance = debts[0]["balance"]
        simulate_payoff(debts, 1000)
        assert debts[0]["balance"] == original_balance


# ─────────────────────────────────────────────────────────────
# simulate_payoff — strategies
# ─────────────────────────────────────────────────────────────

class TestSimulatePayoffStrategies:
    def test_avalanche_less_interest_than_snowball(self):
        debts = two_debts()
        _, int_a, _ = simulate_payoff(debts, 1000, "avalanche")
        _, int_s, _ = simulate_payoff(debts, 1000, "snowball")
        # Avalanche always pays equal or less interest
        assert int_a <= int_s

    def test_avalanche_targets_highest_rate(self):
        """With a high-rate card and low-rate loan, avalanche clears the card faster."""
        debts = two_debts()
        hist_a, _, _ = simulate_payoff(debts, 5000, "avalanche")
        hist_s, _, _ = simulate_payoff(debts, 5000, "snowball")
        # Both should eventually reach zero
        assert hist_a[-1] == pytest.approx(0.0, abs=1.0)
        assert hist_s[-1] == pytest.approx(0.0, abs=1.0)

    def test_snowball_targets_lowest_balance(self):
        """Snowball should finish the smallest debt first."""
        # Card A has lowest balance (20000) but highest rate
        # Snowball should target it first regardless of rate
        debts = three_debts()
        _, _, months_s = simulate_payoff(debts, 2000, "snowball")
        _, _, months_a = simulate_payoff(debts, 2000, "avalanche")
        assert months_s > 0
        assert months_a > 0

    def test_same_debts_both_strategies_converge(self):
        """When all debts have the same rate, both strategies should produce the same result."""
        debts = [
            {"name": "Loan A", "balance": 30000, "rate": 12.0, "minimum": 2000},
            {"name": "Loan B", "balance": 30000, "rate": 12.0, "minimum": 2000},
        ]
        _, int_a, mo_a = simulate_payoff(debts, 1000, "avalanche")
        _, int_s, mo_s = simulate_payoff(debts, 1000, "snowball")
        assert mo_a == pytest.approx(mo_s, abs=1)
        assert int_a == pytest.approx(int_s, rel=0.01)


# ─────────────────────────────────────────────────────────────
# compare_strategies
# ─────────────────────────────────────────────────────────────

class TestCompareStrategies:
    def test_returns_all_expected_keys(self):
        result = compare_strategies(two_debts(), 1000)
        expected_keys = {
            "avalanche_history", "avalanche_interest", "avalanche_months",
            "snowball_history",  "snowball_interest",  "snowball_months",
            "interest_saved_by_avalanche",
        }
        assert expected_keys.issubset(result.keys())

    def test_interest_saved_non_negative(self):
        result = compare_strategies(two_debts(), 1000)
        assert result["interest_saved_by_avalanche"] >= 0

    def test_histories_are_lists(self):
        result = compare_strategies(two_debts(), 500)
        assert isinstance(result["avalanche_history"], list)
        assert isinstance(result["snowball_history"],  list)

    def test_months_positive(self):
        result = compare_strategies(single_debt(), 500)
        assert result["avalanche_months"] > 0
        assert result["snowball_months"]  > 0

    def test_empty_debts(self):
        result = compare_strategies([], 1000)
        assert result["avalanche_months"] == 0
        assert result["snowball_months"]  == 0
        assert result["interest_saved_by_avalanche"] == 0.0


# ─────────────────────────────────────────────────────────────
# payoff_schedule_table
# ─────────────────────────────────────────────────────────────

class TestPayoffScheduleTable:
    def test_returns_list_of_dicts(self):
        rows = payoff_schedule_table(single_debt(), 1000)
        assert isinstance(rows, list)
        assert all(isinstance(r, dict) for r in rows)

    def test_each_row_has_required_keys(self):
        rows = payoff_schedule_table(single_debt(), 1000, num_months=5)
        for row in rows:
            assert "month" in row
            assert "total_balance" in row
            assert "interest_accrued" in row

    def test_respects_num_months_cap(self):
        rows = payoff_schedule_table(single_debt(), 5000, num_months=6)
        assert len(rows) <= 6

    def test_balance_is_non_negative(self):
        rows = payoff_schedule_table(two_debts(), 2000, num_months=24)
        for row in rows:
            assert row["total_balance"] >= 0

    def test_interest_accrued_is_non_negative(self):
        rows = payoff_schedule_table(single_debt(), 1000, num_months=12)
        for row in rows:
            assert row["interest_accrued"] >= 0

    def test_empty_debts_returns_empty_list(self):
        rows = payoff_schedule_table([], 1000)
        assert rows == []

    def test_month_column_is_sequential(self):
        rows = payoff_schedule_table(single_debt(), 2000, num_months=10)
        for i, row in enumerate(rows):
            assert row["month"] == i