import sqlite3
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from helpers import login_required, validate_listing_input, insertion_sort_listings

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "marketplace.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-later"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    if not SCHEMA_PATH.exists():
        return
    conn = get_db()
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()


# Ensure tables exist when started via `flask run`
init_db()


@app.route("/")
def index():
    q = (request.args.get("q") or "").strip().lower()
    course = (request.args.get("course") or "").strip().upper()
    max_price_raw = (request.args.get("max_price") or "").strip()

    conn = get_db()
    try:
        rows = conn.execute(
            """
            SELECT l.id, l.title, l.course_code, l.price, l.status, l.user_id,
                   u.username AS seller_name,
                   COUNT(o.id) AS offer_count
            FROM listings l
            JOIN users u ON l.user_id = u.id
            LEFT JOIN offers o ON o.listing_id = l.id
            GROUP BY l.id
            """
        ).fetchall()
    finally:
        conn.close()

    listings = [dict(r) for r in rows]

    filtered = []
    max_price = None
    if max_price_raw:
        try:
            max_price = float(max_price_raw)
        except ValueError:
            flash("Maximum price must be a valid number.")

    for item in listings:
        if q and q not in item["title"].lower():
            continue
        if course and course not in item["course_code"].upper():
            continue
        if max_price is not None and item["price"] > max_price:
            continue
        filtered.append(item)

    sorted_listings = insertion_sort_listings(filtered, key="price")
    return render_template("index.html", listings=sorted_listings, q=q, course=course, max_price=max_price_raw)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if len(username) < 3 or len(password) < 4:
            flash("Username must be at least 3 characters and password at least 4 characters.")
            return render_template("register.html")

        pw_hash = generate_password_hash(password)
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, pw_hash),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            flash("That username is already taken.")
            return render_template("register.html")
        finally:
            conn.close()

        flash("Registration complete. You can now log in.")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        conn = get_db()
        try:
            user = conn.execute(
                "SELECT id, username, password_hash FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        finally:
            conn.close()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid username or password.")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return redirect(url_for("index"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/listings/new", methods=["GET", "POST"])
@login_required
def create_listing():
    if request.method == "POST":
        ok, result = validate_listing_input(
            request.form.get("title"),
            request.form.get("course_code"),
            request.form.get("price"),
        )
        if not ok:
            flash(result)
            return render_template("listing_form.html", listing=None)

        title, course_code, price = result
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO listings (user_id, title, course_code, price) VALUES (?, ?, ?, ?)",
                (session["user_id"], title, course_code, price),
            )
            conn.commit()
        finally:
            conn.close()
        flash("Listing created.")
        return redirect(url_for("index"))
    return render_template("listing_form.html", listing=None)


@app.route("/listings/<int:listing_id>/edit", methods=["GET", "POST"])
@login_required
def edit_listing(listing_id):
    conn = get_db()
    try:
        listing = conn.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
    finally:
        conn.close()

    if listing is None or listing["user_id"] != session["user_id"]:
        flash("You are not authorized to edit this listing.")
        return redirect(url_for("index"))

    if request.method == "POST":
        ok, result = validate_listing_input(
            request.form.get("title"),
            request.form.get("course_code"),
            request.form.get("price"),
        )
        if not ok:
            flash(result)
            return render_template("listing_form.html", listing=listing)

        title, course_code, price = result
        conn = get_db()
        try:
            conn.execute(
                "UPDATE listings SET title = ?, course_code = ?, price = ? WHERE id = ?",
                (title, course_code, price, listing_id),
            )
            conn.commit()
        finally:
            conn.close()
        flash("Listing updated.")
        return redirect(url_for("index"))
    return render_template("listing_form.html", listing=listing)


@app.route("/listings/<int:listing_id>/delete", methods=["POST"])
@login_required
def delete_listing(listing_id):
    conn = get_db()
    try:
        listing = conn.execute("SELECT user_id FROM listings WHERE id = ?", (listing_id,)).fetchone()
        if listing and listing["user_id"] == session["user_id"]:
            conn.execute("DELETE FROM listings WHERE id = ?", (listing_id,))
            conn.commit()
            flash("Listing deleted.")
    finally:
        conn.close()
    return redirect(url_for("index"))


@app.route("/listings/<int:listing_id>/offer", methods=["POST"])
@login_required
def make_offer(listing_id):
    amount_raw = request.form.get("amount") or ""
    try:
        amount = float(amount_raw)
        if amount <= 0:
            raise ValueError
    except ValueError:
        flash("Please enter a valid offer amount.")
        return redirect(url_for("index"))

    conn = get_db()
    try:
        listing = conn.execute("SELECT id FROM listings WHERE id = ?", (listing_id,)).fetchone()
        if listing is None:
            flash("Listing not found.")
            return redirect(url_for("index"))
        conn.execute(
            "INSERT INTO offers (listing_id, buyer_id, amount) VALUES (?, ?, ?)",
            (listing_id, session["user_id"], amount),
        )
        conn.commit()
    finally:
        conn.close()
    flash("Offer submitted.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
