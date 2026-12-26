
from fastmcp import FastMCP
from datetime import date as today_date
import os
import sqlite3

# Initialize MCP server
mcp = FastMCP("ExpenseTracker")

# Database and categories paths
DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")
CATEGORIES_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "categories.json"
)


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def init_db():
    """Create the expenses table if it doesn't exist."""

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        """)

    print(f"Database initialized at: {DB_PATH}")


init_db()


# --------------------------------------------------
# TOOL 1: ADD EXPENSE (WRITE)
# --------------------------------------------------

@mcp.tool()
def add_expense(
    amount: float,
    category: str,
    date: str = "",
    subcategory: str = "",
    note: str = ""
) -> dict:
    """
    Add a new expense entry to the database.

    Args:
        amount: Expense amount.
        category: Category such as Education, Food, Travel.
        date: Expense date in YYYY-MM-DD format.
             Defaults to today.
        subcategory: Optional subcategory.
        note: Optional description of the expense.
    """

    # Validate amount
    if amount <= 0:
        return {
            "status": "error",
            "message": "Amount must be greater than zero."
        }

    # Validate category
    if not category.strip():
        return {
            "status": "error",
            "message": "Category cannot be empty."
        }

    # Assign today's date if missing
    if not date:
        date = today_date.today().isoformat()

    # Validate date format
    try:
        today_date.fromisoformat(date)
    except ValueError:
        return {
            "status": "error",
            "message": "Invalid date. Use YYYY-MM-DD format."
        }

    # Insert expense into database
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT INTO expenses
            (date, amount, category, subcategory, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (date, amount, category.strip(), subcategory, note)
        )

        expense_id = cursor.lastrowid

    return {
        "status": "success",
        "message": "Expense added successfully.",
        "expense_id": expense_id,
        "date": date,
        "amount": amount,
        "category": category,
        "subcategory": subcategory,
        "note": note
    }


# --------------------------------------------------
# TOOL 2: LIST EXPENSES (READ)
# --------------------------------------------------

@mcp.tool()
def list_expenses(
    start_date: str,
    end_date: str
) -> list[dict]:
    """
    List expenses within an inclusive date range.

    Args:
        start_date: Starting date in YYYY-MM-DD format.
        end_date: Ending date in YYYY-MM-DD format.
    """

    try:
        start = today_date.fromisoformat(start_date)
        end = today_date.fromisoformat(end_date)
    except ValueError:
        return [{"status": "error", "message": "Invalid date format."}]

    if start > end:
        return [{"status": "error", "message": "Start date cannot be after end date."}]

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        cursor = conn.execute(
            """
            SELECT id, date, amount, category, subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
            ORDER BY date ASC, id ASC
            """,
            (start_date, end_date)
        )

        return [dict(row) for row in cursor.fetchall()]


# --------------------------------------------------
# TOOL 3: SUMMARIZE EXPENSES (READ)
# --------------------------------------------------

@mcp.tool()
def summarize(
    start_date: str,
    end_date: str,
    category: str = ""
) -> list[dict]:
    """
    Summarize expenses by category within a date range.

    Args:
        start_date: Starting date in YYYY-MM-DD format.
        end_date: Ending date in YYYY-MM-DD format.
        category: Optional category filter.
    """

    try:
        start = today_date.fromisoformat(start_date)
        end = today_date.fromisoformat(end_date)
    except ValueError:
        return [{"status": "error", "message": "Invalid date format."}]

    if start > end:
        return [{"status": "error", "message": "Start date cannot be after end date."}]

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

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(query, params)

        columns = [column[0] for column in cursor.description]

        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]


# --------------------------------------------------
# RESOURCE: EXPENSE CATEGORIES
# --------------------------------------------------

@mcp.resource(
    "expense://categories",
    mime_type="application/json"
)
def categories() -> str:
    """Return available expense categories."""

    if not os.path.exists(CATEGORIES_PATH):
        return '{"categories": []}'

    with open(CATEGORIES_PATH, "r", encoding="utf-8") as file:
        return file.read()


# --------------------------------------------------
# START SERVER
# --------------------------------------------------

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000
    )
