"""SpendWise: a small expense tracker built with Flask and SQLite."""
import math
import sqlite3
from datetime import date

from flask import Flask, abort, g, redirect, render_template, request, url_for

app = Flask(__name__)
app.config["DATABASE"] = "spendwise.db"
CATEGORIES = ["Food", "Travel", "Rent", "Shopping", "Bills", "Other"]


def get_db():
    """Open one database connection per request."""
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row  # lets us write row["amount"]
        g.db.execute("""CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            spent_on TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            note TEXT)""")
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db:
        db.close()


def read_form(form):
    """Check the user's input. Returns (values, error_message)."""
    spent_on = form.get("spent_on", "")
    category = form.get("category", "")
    note = form.get("note", "").strip()
    try:
        date.fromisoformat(spent_on)
    except ValueError:
        return None, "Choose a valid date."
    if category not in CATEGORIES:
        return None, "Choose a category from the list."
    try:
        amount = float(form.get("amount", ""))
    except ValueError:
        return None, "Enter the amount as a number."
    if not math.isfinite(amount) or amount <= 0:
        return None, "Amount must be more than zero."
    return (spent_on, category, round(amount, 2), note), None


@app.route("/")
def index():
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    category = request.args.get("category", "")

    # The ? marks keep user input separate from the SQL command.
    query = "SELECT * FROM expenses WHERE substr(spent_on, 1, 7) = ?"
    params = [month]
    if category:
        query += " AND category = ?"
        params.append(category)
    expenses = get_db().execute(query + " ORDER BY spent_on DESC, id DESC", params).fetchall()

    summary = get_db().execute(
        """SELECT category, SUM(amount) AS total FROM expenses
           WHERE substr(spent_on, 1, 7) = ?
           GROUP BY category ORDER BY total DESC""", [month]).fetchall()

    return render_template("index.html", expenses=expenses, summary=summary,
                           total=sum(row["total"] for row in summary),
                           month=month, category=category, categories=CATEGORIES)


@app.route("/add", methods=["GET", "POST"])
def add():
    error = None
    if request.method == "POST":
        values, error = read_form(request.form)
        if not error:
            db = get_db()
            db.execute("INSERT INTO expenses (spent_on, category, amount, note) VALUES (?, ?, ?, ?)", values)
            db.commit()
            return redirect(url_for("index", month=values[0][:7]))
    expense = request.form or {"spent_on": date.today().isoformat()}
    return render_template("form.html", title="Add expense", expense=expense,
                           error=error, categories=CATEGORIES)


@app.route("/edit/<int:expense_id>", methods=["GET", "POST"])
def edit(expense_id):
    db = get_db()
    expense = db.execute("SELECT * FROM expenses WHERE id = ?", [expense_id]).fetchone()
    if expense is None:
        abort(404)
    error = None
    if request.method == "POST":
        values, error = read_form(request.form)
        if not error:
            db.execute("UPDATE expenses SET spent_on = ?, category = ?, amount = ?, note = ? WHERE id = ?",
                       (*values, expense_id))
            db.commit()
            return redirect(url_for("index", month=values[0][:7]))
        expense = request.form
    return render_template("form.html", title="Edit expense", expense=expense,
                           error=error, categories=CATEGORIES)


@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete(expense_id):
    db = get_db()
    db.execute("DELETE FROM expenses WHERE id = ?", [expense_id])
    db.commit()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
