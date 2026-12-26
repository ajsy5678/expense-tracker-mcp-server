
from fastmcp import FastMCP
from datetime import date
import os
import sqlite3

mcp = FastMCP("ExpenseTracker")

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")


# Initialize database
def init_db():
    with sqlite3.connect(DB_PATH) as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS expenses(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        """)


init_db()


# WRITE: Add a new expense
@mcp.tool()
def add_expense(
    amount: float,
    category: str,
    date: str = "",
    subcategory: str = "",
    note: str = ""
) -> dict:
    """Add a new expense to the database.

    Amount: expense amount.
    Category: expense category, e.g. Education, Food, Travel.
    Date: YYYY-MM-DD. Defaults to today if omitted.
    Subcategory: optional subcategory.
    Note: optional description of the expense.
    """

    if amount <= 0:
        return {"status": "error", "message": "Amount must be positive."}

    if not date:
        date = __import__("datetime").date.today().isoformat()

    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute(
            """
            INSERT INTO expenses
            (date, amount, category, subcategory, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (date, amount, category, subcategory, note)
        )

        return {
            "status": "success",
            "message": "Expense added successfully.",
            "expense_id": cur.lastrowid,
            "date": date,
            "amount": amount,
            "category": category,
            "subcategory": subcategory,
            "note": note
        }


# READ: List expenses
@mcp.tool()
def list_expenses(start_date: str, end_date: str) -> list:
    """List expenses within an inclusive date range. Dates use YYYY-MM-DD."""

    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute(
            """
            SELECT id, date, amount, category, subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
            ORDER BY id ASC
            """,
            (start_date, end_date)
        )

        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


# READ: Summarize expenses
@mcp.tool()
def summarize(
    start_date: str,
    end_date: str,
    category: str = ""
) -> list:
    """Summarize expenses by category within an inclusive date range."""

    query = """
        SELECT category, SUM(amount) AS total_amount
        FROM expenses
        WHERE date BETWEEN ? AND ?
    """
    params = [start_date, end_date]

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " GROUP BY category ORDER BY category ASC"

    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute(query, params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


# READ: Categories resource
@mcp.resource("expense://categories", mime_type="application/json")
def categories():
    """Return available expense categories."""

    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)
