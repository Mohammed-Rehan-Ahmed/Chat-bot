"""
tests/test_visualizations.py
-----------------------------
Unit tests for visualizations.py — verifies that chart builders return
correct Figure types, have the right number of traces, and handle
edge cases without raising exceptions.

Run with:  pytest tests/test_visualizations.py -v
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import plotly.graph_objects as go
from visualizations import (
    budget_pie,
    budget_bar,
    sip_growth_chart,
    compound_lump_chart,
    expense_category_chart,
    expense_vs_budget_chart,
    debt_payoff_chart,
    goal_targets_chart,
)


# ─────────────────────────────────────────────────────────────
# FIXTURES
# ─────────────────────────────────────────────────────────────

def sample_expenses():
    return [
        {"category": "Rent / Housing",  "amount": 15000},
        {"category": "Groceries",        "amount": 5000},
        {"category": "Dining Out",       "amount": 3000},
        {"category": "Entertainment",    "amount": 2000},
        {"category": "Subscriptions",    "amount": 1000},
    ]

def sample_goals():
    return [
        {"name": "Laptop",  "amount": 50000,  "months": 5,  "monthly": 10000},
        {"name": "Holiday", "amount": 100000, "months": 10, "monthly": 10000},
    ]


# ─────────────────────────────────────────────────────────────
# budget_pie
# ─────────────────────────────────────────────────────────────

class TestBudgetPie:
    def test_returns_figure(self):
        fig = budget_pie(60000)
        assert isinstance(fig, go.Figure)

    def test_has_one_trace(self):
        fig = budget_pie(60000)
        assert len(fig.data) == 1

    def test_trace_is_pie(self):
        fig = budget_pie(60000)
        assert isinstance(fig.data[0], go.Pie)

    def test_three_slices(self):
        fig = budget_pie(60000)
        assert len(fig.data[0].values) == 3

    def test_slice_values_sum_to_income(self):
        income = 75000
        fig = budget_pie(income)
        total = sum(fig.data[0].values)
        assert total == pytest.approx(income, rel=1e-6)

    def test_hole_is_set(self):
        fig = budget_pie(60000)
        assert fig.data[0].hole == pytest.approx(0.45)


# ─────────────────────────────────────────────────────────────
# budget_bar
# ─────────────────────────────────────────────────────────────

class TestBudgetBar:
    def test_returns_figure(self):
        fig = budget_bar(60000)
        assert isinstance(fig, go.Figure)

    def test_has_one_trace(self):
        fig = budget_bar(60000)
        assert len(fig.data) == 1

    def test_trace_is_bar(self):
        fig = budget_bar(60000)
        assert isinstance(fig.data[0], go.Bar)

    def test_three_bars(self):
        fig = budget_bar(60000)
        assert len(fig.data[0].y) == 3

    def test_values_correct(self):
        income = 60000
        fig = budget_bar(income)
        ys = list(fig.data[0].y)
        assert ys[0] == pytest.approx(income * 0.5)
        assert ys[1] == pytest.approx(income * 0.3)
        assert ys[2] == pytest.approx(income * 0.2)


# ─────────────────────────────────────────────────────────────
# sip_growth_chart
# ─────────────────────────────────────────────────────────────

class TestSipGrowthChart:
    def test_returns_tuple_of_four(self):
        result = sip_growth_chart(5000, 12, 10)
        assert len(result) == 4

    def test_first_element_is_figure(self):
        fig, *_ = sip_growth_chart(5000, 12, 10)
        assert isinstance(fig, go.Figure)

    def test_has_two_traces(self):
        fig, *_ = sip_growth_chart(5000, 12, 10)
        assert len(fig.data) == 2

    def test_final_wealth_greater_than_invested(self):
        _, fw, fi, gains = sip_growth_chart(5000, 12, 10)
        assert fw > fi
        assert gains > 0

    def test_gains_equals_fw_minus_fi(self):
        _, fw, fi, gains = sip_growth_chart(5000, 12, 10)
        assert gains == pytest.approx(fw - fi, rel=1e-6)

    def test_zero_rate(self):
        _, fw, fi, gains = sip_growth_chart(5000, 0, 10)
        assert fw == pytest.approx(fi, rel=1e-4)
        assert gains == pytest.approx(0, abs=1.0)


# ─────────────────────────────────────────────────────────────
# compound_lump_chart
# ─────────────────────────────────────────────────────────────

class TestCompoundLumpChart:
    def test_returns_tuple_of_two(self):
        result = compound_lump_chart(100000, 10, 10, 1)
        assert len(result) == 2

    def test_first_element_is_figure(self):
        fig, _ = compound_lump_chart(100000, 10, 10, 1)
        assert isinstance(fig, go.Figure)

    def test_final_value_greater_than_principal(self):
        _, fv = compound_lump_chart(100000, 10, 10, 1)
        assert fv > 100000

    def test_higher_freq_gives_higher_return(self):
        _, fv_annual  = compound_lump_chart(100000, 10, 10, 1)
        _, fv_monthly = compound_lump_chart(100000, 10, 10, 12)
        assert fv_monthly > fv_annual

    def test_known_value_annually(self):
        # 100000 at 10% for 10 years compounded annually = 259374
        _, fv = compound_lump_chart(100000, 10, 10, 1)
        assert fv == pytest.approx(259374, rel=0.01)


# ─────────────────────────────────────────────────────────────
# expense_category_chart
# ─────────────────────────────────────────────────────────────

class TestExpenseCategoryChart:
    def test_returns_figure(self):
        fig = expense_category_chart(sample_expenses())
        assert isinstance(fig, go.Figure)

    def test_has_one_trace(self):
        fig = expense_category_chart(sample_expenses())
        assert len(fig.data) == 1

    def test_trace_is_horizontal_bar(self):
        fig = expense_category_chart(sample_expenses())
        bar = fig.data[0]
        assert isinstance(bar, go.Bar)
        assert bar.orientation == "h"

    def test_number_of_bars_matches_unique_categories(self):
        expenses = sample_expenses()
        unique_cats = len({e["category"] for e in expenses})
        fig = expense_category_chart(expenses)
        assert len(fig.data[0].x) == unique_cats

    def test_single_expense(self):
        expenses = [{"category": "Groceries", "amount": 5000}]
        fig = expense_category_chart(expenses)
        assert len(fig.data[0].x) == 1


# ─────────────────────────────────────────────────────────────
# expense_vs_budget_chart
# ─────────────────────────────────────────────────────────────

class TestExpenseVsBudgetChart:
    def test_returns_figure(self):
        fig = expense_vs_budget_chart(sample_expenses(), 60000)
        assert isinstance(fig, go.Figure)

    def test_has_two_traces(self):
        fig = expense_vs_budget_chart(sample_expenses(), 60000)
        assert len(fig.data) == 2

    def test_both_traces_are_bars(self):
        fig = expense_vs_budget_chart(sample_expenses(), 60000)
        for trace in fig.data:
            assert isinstance(trace, go.Bar)

    def test_three_groups(self):
        fig = expense_vs_budget_chart(sample_expenses(), 60000)
        assert len(fig.data[0].x) == 3  # Needs, Wants, Other


# ─────────────────────────────────────────────────────────────
# debt_payoff_chart
# ─────────────────────────────────────────────────────────────

class TestDebtPayoffChart:
    def _sample_schedules(self):
        return (
            [100000, 90000, 80000, 65000, 45000, 20000, 0],
            [100000, 92000, 83000, 68000, 50000, 28000, 0],
        )

    def test_returns_figure(self):
        a, s = self._sample_schedules()
        fig = debt_payoff_chart(a, s)
        assert isinstance(fig, go.Figure)

    def test_has_two_traces(self):
        a, s = self._sample_schedules()
        fig = debt_payoff_chart(a, s)
        assert len(fig.data) == 2

    def test_traces_are_scatter(self):
        a, s = self._sample_schedules()
        fig = debt_payoff_chart(a, s)
        for trace in fig.data:
            assert isinstance(trace, go.Scatter)

    def test_trace_names(self):
        a, s = self._sample_schedules()
        fig = debt_payoff_chart(a, s)
        names = {trace.name for trace in fig.data}
        assert "Avalanche" in names
        assert "Snowball"  in names

    def test_empty_schedules(self):
        fig = debt_payoff_chart([], [])
        assert isinstance(fig, go.Figure)


# ─────────────────────────────────────────────────────────────
# goal_targets_chart
# ─────────────────────────────────────────────────────────────

class TestGoalTargetsChart:
    def test_returns_none_for_empty_list(self):
        assert goal_targets_chart([]) is None

    def test_returns_figure_for_goals(self):
        fig = goal_targets_chart(sample_goals())
        assert isinstance(fig, go.Figure)

    def test_has_one_trace(self):
        fig = goal_targets_chart(sample_goals())
        assert len(fig.data) == 1

    def test_trace_is_bar(self):
        fig = goal_targets_chart(sample_goals())
        assert isinstance(fig.data[0], go.Bar)

    def test_number_of_bars_matches_goals(self):
        goals = sample_goals()
        fig = goal_targets_chart(goals)
        assert len(fig.data[0].y) == len(goals)

    def test_single_goal(self):
        goals = [{"name": "Phone", "amount": 20000, "months": 4, "monthly": 5000}]
        fig = goal_targets_chart(goals)
        assert len(fig.data[0].y) == 1