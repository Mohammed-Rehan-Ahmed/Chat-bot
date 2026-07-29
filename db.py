"""
db.py
-----
SQLite persistence layer.

All data that should survive a page refresh or browser close is stored here.
The schema is intentionally simple — one table per entity, keyed by
session_name so multiple users can coexist in the same SQLite file.

Public API
----------
init_db()                         — create tables if they do not exist
load_session(name)                — return dict with income, expenses, goals, debts
save_income(name, income)
add_expense(name, category, amount, note)
delete_expense(name, row_id)
clear_expenses(name)
add_goal(name, goal_name, amount, months)
delete_goal(name, row_id)
clear_goals(name)
add_debt(name, debt_name, balance, rate, minimum)
delete_debt(name, row_id)
clear_debts(name)
list_sessions()                   — list all known session names
"""

import sqlite3
from datetime import datetime
from constants import DB_PATH


# ─────────────────────────────────────────────────────────────
# CONNECTION HELPER
# ─────────────────────────────────────────────────────────────

def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# ─────────────────────────────────────────────────────────────
# SCHEMA
# ─────────────────────────────────────────────────────────────

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    name        TEXT PRIMARY KEY,
    income      REAL,
    updated_at  TEXT
);

CREATE TABLE IF NOT EXISTS expenses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session     TEXT NOT NULL,
    category    TEXT NOT NULL,
    amount      REAL NOT NULL,
    note        TEXT DEFAULT '',
    added_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS goals (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session     TEXT NOT NULL,
    goal_name   TEXT NOT NULL,
    amount      REAL NOT NULL,
    months      INTEGER NOT NULL,
    monthly     REAL NOT NULL,
    added_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS debts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session     TEXT NOT NULL,
    debt_name   TEXT NOT NULL,
    balance     REAL NOT NULL,
    rate        REAL NOT NULL,
    minimum     REAL NOT NULL,
    added_at    TEXT NOT NULL
);
"""


def init_db() -> None:
    """Create all tables. Safe to call multiple times (uses IF NOT EXISTS)."""
    with _connect() as conn:
        conn.executescript(_SCHEMA)


# ─────────────────────────────────────────────────────────────
# SESSION
# ─────────────────────────────────────────────────────────────

def load_session(name: str) -> dict:
    """
    Load all persisted data for *name* and return it as a context dict
    compatible with the shape expected by chatbot.py and visualizations.py.
    """
    init_db()
    with _connect() as conn:
        # income
        row = conn.execute(
            "SELECT income FROM sessions WHERE name = ?", (name,)
        ).fetchone()
        income = float(row["income"]) if row and row["income"] is not None else None

        # expenses
        exp_rows = conn.execute(
            "SELECT id, category, amount, note, added_at FROM expenses "
            "WHERE session = ? ORDER BY id",
            (name,),
        ).fetchall()
        expenses = [
            {
                "id":       r["id"],
                "category": r["category"],
                "amount":   float(r["amount"]),
                "note":     r["note"] or "",
                "date":     r["added_at"][:10],
            }
            for r in exp_rows
        ]

        # goals
        goal_rows = conn.execute(
            "SELECT id, goal_name, amount, months, monthly FROM goals "
            "WHERE session = ? ORDER BY id",
            (name,),
        ).fetchall()
        goals = [
            {
                "id":      r["id"],
                "name":    r["goal_name"],
                "amount":  float(r["amount"]),
                "months":  int(r["months"]),
                "monthly": float(r["monthly"]),
            }
            for r in goal_rows
        ]

        # debts
        debt_rows = conn.execute(
            "SELECT id, debt_name, balance, rate, minimum FROM debts "
            "WHERE session = ? ORDER BY id",
            (name,),
        ).fetchall()
        debts = [
            {
                "id":      r["id"],
                "name":    r["debt_name"],
                "balance": float(r["balance"]),
                "rate":    float(r["rate"]),
                "minimum": float(r["minimum"]),
            }
            for r in debt_rows
        ]

    return {
        "income":     income,
        "expenses":   expenses,
        "goals":      goals,
        "debts":      debts,
        "last_topic": None,
        "awaiting":   None,
    }


def list_sessions() -> list[str]:
    """Return all known session names, alphabetically sorted."""
    init_db()
    with _connect() as conn:
        rows = conn.execute("SELECT name FROM sessions ORDER BY name").fetchall()
    return [r["name"] for r in rows]


# ─────────────────────────────────────────────────────────────
# INCOME
# ─────────────────────────────────────────────────────────────

def save_income(session_name: str, income: float) -> None:
    init_db()
    now = datetime.utcnow().isoformat()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO sessions (name, income, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(name) DO UPDATE SET income = excluded.income, "
            "updated_at = excluded.updated_at",
            (session_name, income, now),
        )


# ─────────────────────────────────────────────────────────────
# EXPENSES
# ─────────────────────────────────────────────────────────────

def add_expense(session_name: str, category: str, amount: float, note: str = "") -> int:
    """Insert an expense row and return its new id."""
    init_db()
    _ensure_session(session_name)
    now = datetime.utcnow().isoformat()
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO expenses (session, category, amount, note, added_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (session_name, category, amount, note, now),
        )
        return cur.lastrowid


def delete_expense(session_name: str, row_id: int) -> None:
    init_db()
    with _connect() as conn:
        conn.execute(
            "DELETE FROM expenses WHERE id = ? AND session = ?",
            (row_id, session_name),
        )


def clear_expenses(session_name: str) -> None:
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM expenses WHERE session = ?", (session_name,))


# ─────────────────────────────────────────────────────────────
# GOALS
# ─────────────────────────────────────────────────────────────

def add_goal(session_name: str, goal_name: str, amount: float, months: int) -> int:
    """Insert a goal row and return its new id."""
    init_db()
    _ensure_session(session_name)
    monthly = amount / months
    now = datetime.utcnow().isoformat()
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO goals (session, goal_name, amount, months, monthly, added_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (session_name, goal_name, amount, months, monthly, now),
        )
        return cur.lastrowid


def delete_goal(session_name: str, row_id: int) -> None:
    init_db()
    with _connect() as conn:
        conn.execute(
            "DELETE FROM goals WHERE id = ? AND session = ?",
            (row_id, session_name),
        )


def clear_goals(session_name: str) -> None:
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM goals WHERE session = ?", (session_name,))


# ─────────────────────────────────────────────────────────────
# DEBTS
# ─────────────────────────────────────────────────────────────

def add_debt(
    session_name: str,
    debt_name: str,
    balance: float,
    rate: float,
    minimum: float,
) -> int:
    """Insert a debt row and return its new id."""
    init_db()
    _ensure_session(session_name)
    now = datetime.utcnow().isoformat()
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO debts (session, debt_name, balance, rate, minimum, added_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (session_name, debt_name, balance, rate, minimum, now),
        )
        return cur.lastrowid


def delete_debt(session_name: str, row_id: int) -> None:
    init_db()
    with _connect() as conn:
        conn.execute(
            "DELETE FROM debts WHERE id = ? AND session = ?",
            (row_id, session_name),
        )


def clear_debts(session_name: str) -> None:
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM debts WHERE session = ?", (session_name,))


# ─────────────────────────────────────────────────────────────
# INTERNAL HELPERS
# ─────────────────────────────────────────────────────────────

def _ensure_session(session_name: str) -> None:
    """Create a sessions row if it does not exist yet."""
    now = datetime.utcnow().isoformat()
    with _connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO sessions (name, income, updated_at) VALUES (?, NULL, ?)",
            (session_name, now),
        )