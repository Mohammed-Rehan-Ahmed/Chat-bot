"""
tests/test_chatbot.py
---------------------
Unit tests for chatbot.py — intent matching, number extraction,
financial formulas, and response generation.

Run with:  pytest tests/test_chatbot.py -v
"""

import sys
import os

# Allow imports from the parent directory (where chatbot.py lives)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from chatbot import (
    extract_number,
    is_income_message,
    extract_goal_params,
    match_intent,
    generate_response,
    sip_future_value,
    budget_split,
    months_to_goal,
)


# ─────────────────────────────────────────────────────────────
# extract_number
# ─────────────────────────────────────────────────────────────

class TestExtractNumber:
    def test_bare_integer(self):
        assert extract_number("75000") == 75000.0

    def test_comma_formatted(self):
        assert extract_number("75,000") == 75000.0

    def test_with_rs_prefix(self):
        assert extract_number("Rs 60000") == 60000.0

    def test_with_inr(self):
        assert extract_number("INR 50000") == 50000.0

    def test_salary_phrase(self):
        assert extract_number("my salary is 80000") == 80000.0

    def test_income_phrase(self):
        assert extract_number("income is 45000") == 45000.0

    def test_below_min_returns_none(self):
        assert extract_number("500", min_val=1000) is None

    def test_above_max_returns_none(self):
        assert extract_number("999999999", max_val=1_000_000) is None

    def test_decimal(self):
        result = extract_number("Rs 1500.50")
        assert result == pytest.approx(1500.50)

    def test_no_number_returns_none(self):
        assert extract_number("hello world") is None

    def test_per_month_suffix(self):
        assert extract_number("50000 per month") == 50000.0

    def test_pm_suffix(self):
        assert extract_number("60000 pm") == 60000.0


# ─────────────────────────────────────────────────────────────
# is_income_message
# ─────────────────────────────────────────────────────────────

class TestIsIncomeMessage:
    def test_plain_number_is_income(self):
        assert is_income_message("75000") is True

    def test_salary_phrase_is_income(self):
        assert is_income_message("my salary is 80000") is True

    def test_goal_phrase_not_income(self):
        assert is_income_message("I want to save 50000 in 6 months") is False

    def test_debt_phrase_not_income(self):
        assert is_income_message("I have a loan balance of 200000") is False

    def test_emi_phrase_not_income(self):
        assert is_income_message("my emi is 5000") is False

    def test_no_number_not_income(self):
        assert is_income_message("hello world") is False

    def test_small_number_not_income(self):
        # Below MIN_INCOME threshold of 1000
        assert is_income_message("100") is False


# ─────────────────────────────────────────────────────────────
# extract_goal_params
# ─────────────────────────────────────────────────────────────

class TestExtractGoalParams:
    def test_amount_and_months(self):
        amount, months = extract_goal_params("I want to save 50000 in 5 months")
        assert amount == 50000.0
        assert months == 5

    def test_amount_and_years(self):
        amount, months = extract_goal_params("save 100000 in 2 years")
        assert amount == 100000.0
        assert months == 24

    def test_amount_only(self):
        amount, months = extract_goal_params("I want 75000")
        assert amount == 75000.0
        assert months is None

    def test_neither(self):
        amount, months = extract_goal_params("hello")
        assert amount is None
        assert months is None


# ─────────────────────────────────────────────────────────────
# match_intent
# ─────────────────────────────────────────────────────────────

class TestMatchIntent:
    def test_budget_503020(self):
        assert match_intent("explain the 50/30/20 rule") == "budget_503020"

    def test_budget_keyword(self):
        assert match_intent("help me budget my salary") == "budget_503020"

    def test_emergency_fund(self):
        assert match_intent("how do I build an emergency fund?") == "emergency_fund"

    def test_sip(self):
        assert match_intent("what is SIP") == "sip_compound"

    def test_compounding(self):
        assert match_intent("explain compound interest") == "sip_compound"

    def test_debt_payoff(self):
        assert match_intent("how do I pay off my debt?") == "debt_payoff"

    def test_avalanche(self):
        assert match_intent("what is the avalanche method?") == "debt_payoff"

    def test_tax(self):
        assert match_intent("how to save tax under 80C") == "tax_saving"

    def test_credit_score(self):
        assert match_intent("how to improve my CIBIL score") == "credit_score"

    def test_goal(self):
        assert match_intent("I want to save for a laptop") == "goal"

    def test_greeting_hi(self):
        assert match_intent("hi") == "greeting"

    def test_greeting_hello(self):
        assert match_intent("hello") == "greeting"

    def test_no_match(self):
        assert match_intent("qwerty foobar baz") is None


# ─────────────────────────────────────────────────────────────
# sip_future_value
# ─────────────────────────────────────────────────────────────

class TestSipFutureValue:
    def test_known_value(self):
        # 5000/mo at 12% for 20 years should be approximately 4,996,004
        result = sip_future_value(5000, 12, 20)
        assert result == pytest.approx(4_996_004, rel=0.01)

    def test_zero_rate(self):
        # With 0% return, FV == total invested
        result = sip_future_value(1000, 0, 10)
        assert result == pytest.approx(120_000, rel=0.001)

    def test_zero_monthly_returns_zero(self):
        assert sip_future_value(0, 12, 10) == 0.0

    def test_zero_years_returns_zero(self):
        assert sip_future_value(5000, 12, 0) == 0.0

    def test_positive_return_greater_than_invested(self):
        fv = sip_future_value(5000, 12, 10)
        invested = 5000 * 10 * 12
        assert fv > invested


# ─────────────────────────────────────────────────────────────
# budget_split
# ─────────────────────────────────────────────────────────────

class TestBudgetSplit:
    def test_split_sums_to_income(self):
        income = 75000
        split = budget_split(income)
        total = split["needs"] + split["wants"] + split["savings"]
        assert total == pytest.approx(income, rel=1e-6)

    def test_needs_is_50_pct(self):
        split = budget_split(60000)
        assert split["needs"] == pytest.approx(30000)

    def test_wants_is_30_pct(self):
        split = budget_split(60000)
        assert split["wants"] == pytest.approx(18000)

    def test_savings_is_20_pct(self):
        split = budget_split(60000)
        assert split["savings"] == pytest.approx(12000)

    def test_returns_dict_with_correct_keys(self):
        split = budget_split(50000)
        assert set(split.keys()) == {"needs", "wants", "savings"}


# ─────────────────────────────────────────────────────────────
# months_to_goal
# ─────────────────────────────────────────────────────────────

class TestMonthsToGoal:
    def test_exact_divisible(self):
        assert months_to_goal(60000, 10000) == 6

    def test_ceiling_division(self):
        # 50000 / 12000 = 4.17 -> ceil = 5
        assert months_to_goal(50000, 12000) == 5

    def test_zero_savings_returns_none(self):
        assert months_to_goal(50000, 0) is None

    def test_negative_savings_returns_none(self):
        assert months_to_goal(50000, -1000) is None


# ─────────────────────────────────────────────────────────────
# generate_response (integration)
# ─────────────────────────────────────────────────────────────

class TestGenerateResponse:
    def _empty_ctx(self):
        return {
            "income": None, "expenses": [], "goals": [],
            "debts": [], "last_topic": None, "awaiting": None,
        }

    def test_income_message_updates_ctx(self):
        ctx = self._empty_ctx()
        response, updated = generate_response("75000", ctx)
        assert updated is True
        assert ctx["income"] == 75000.0
        assert "75,000" in response

    def test_intent_match_returns_response(self):
        ctx = self._empty_ctx()
        response, updated = generate_response("what is SIP?", ctx)
        assert updated is False
        assert "SIP" in response or "sip" in response.lower()

    def test_budget_response_uses_ctx_income(self):
        ctx = self._empty_ctx()
        ctx["income"] = 60000
        response, _ = generate_response("show me my budget", ctx)
        assert "60,000" in response
        assert "NEEDS" in response

    def test_fallback_on_gibberish(self):
        ctx = self._empty_ctx()
        response, updated = generate_response("qwerty bloop zorp", ctx)
        assert updated is False
        assert "did not understand" in response.lower() or "can't" in response.lower() or "budget" in response.lower()

    def test_greeting_returns_help_text(self):
        ctx = self._empty_ctx()
        response, _ = generate_response("hello", ctx)
        assert "income" in response.lower() or "budget" in response.lower()

    def test_goal_with_amount_and_months(self):
        ctx = self._empty_ctx()
        ctx["income"] = 50000
        response, _ = generate_response("I want to save 30000 in 3 months", ctx)
        assert "30,000" in response or "30000" in response
        assert "monthly" in response.lower() or "Month" in response

    def test_income_not_updated_for_goal_message(self):
        ctx = self._empty_ctx()
        _, updated = generate_response("I want to save 50000 in 6 months", ctx)
        assert updated is False