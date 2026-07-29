"""
constants.py
------------
Shared constants used across all modules.
Centralising them here means a single place to change a category name,
colour, or threshold — no hunting across files.
"""

# ── Chart theming ──────────────────────────────────────────────────────
CHART_BG    = "#0f1117"
CHART_PAPER = "#0f1117"
CHART_FONT  = "#9aa0b4"
PALETTE     = ["#2563eb", "#7c3aed", "#059669", "#d97706", "#dc2626", "#0891b2"]

# ── Expense categories ─────────────────────────────────────────────────
EXPENSE_CATEGORIES: list[str] = [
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

# Category sets used for 50/30/20 actual-vs-budget analysis
NEEDS_CATS: set[str] = {
    "Rent / Housing",
    "Groceries",
    "Utilities",
    "Transport",
    "Insurance / EMI",
    "Healthcare",
}

WANTS_CATS: set[str] = {
    "Dining Out",
    "Entertainment",
    "Shopping",
    "Subscriptions",
}

# ── Financial thresholds ───────────────────────────────────────────────
MIN_INCOME       = 1_000
MAX_INCOME       = 10_000_000
EMERGENCY_MONTHS_MIN = 3
EMERGENCY_MONTHS_MAX = 6

# ── SQLite ─────────────────────────────────────────────────────────────
DB_PATH = "finance_data.db"