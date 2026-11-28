"""
FeastForward - Smart Food Waste Management Platform
-----------------------------------------------------
Academic prototype built with Flask + SQLite.

Run with:  python app.py
Then open: http://127.0.0.1:5000
"""

import os
import sqlite3
from datetime import datetime, timedelta
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify, g
)

from models.waste_prediction import generate_smart_alert, weekly_trend

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")

app = Flask(__name__)
app.secret_key = "feastforward-academic-prototype-secret-key"


# ---------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create tables and insert sample data if the database is new."""
    fresh = not os.path.exists(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    with open(SCHEMA_PATH, "r") as f:
        conn.executescript(f.read())

    seed_sample_data(conn)
    conn.commit()
    conn.close()


def seed_sample_data(conn):
    cur = conn.cursor()

    # ---- Users -------------------------------------------------------
    users = [
        ("Green Leaf Restaurant", "provider@feastforward.com", "demo123", "provider", "Green Leaf Restaurant", "9840000001"),
        ("Sunrise Hotel", "provider2@feastforward.com", "demo123", "provider", "Sunrise Hotel", "9840000002"),
        ("Hope Trust NGO", "ngo@feastforward.com", "demo123", "ngo", "Hope Trust", "9840000003"),
        ("Care Volunteers", "ngo2@feastforward.com", "demo123", "ngo", "Care Volunteers Group", "9840000004"),
        ("Ravi Farms", "farmer@feastforward.com", "demo123", "farmer", "Ravi Organic Farms", "9840000005"),
        ("Happy Paws Shelter", "shelter@feastforward.com", "demo123", "farmer", "Happy Paws Animal Shelter", "9840000006"),
        ("GreenCycle Collectors", "collector@feastforward.com", "demo123", "collector", "GreenCycle Biogas Pvt Ltd", "9840000007"),
        ("Platform Admin", "admin@feastforward.com", "admin123", "admin", "FeastForward HQ", "9840000000"),
    ]
    cur.executemany(
        "INSERT INTO users (name, email, password, role, org_name, phone) VALUES (?,?,?,?,?,?)",
        users
    )

    provider_id = 1  # Green Leaf Restaurant
    provider2_id = 2
    ngo_id = 3
    farmer_id = 5
    collector_id = 7

    # ---- Waste records (last ~5 weeks, provider 1) -------------------
    today = datetime.now().date()
    waste_rows = []
    # Generate 35 days of waste history with Monday spikes
    for i in range(35, 0, -1):
        d = today - timedelta(days=i)
        weekday = d.weekday()  # 0 = Monday
        base = 14
        if weekday == 0:  # Monday tends to waste more
            qty = base + 6 + (i % 3)
        elif weekday in (5, 6):  # weekends slightly higher too
            qty = base + 3 + (i % 2)
        else:
            qty = base + (i % 4)
        category = ["Vegetables", "Cooked Food", "Grains", "Bakery"][i % 4]
        waste_rows.append((provider_id, d.isoformat(), qty, category, "Auto-logged sample data"))

    for i in range(20, 0, -1):
        d = today - timedelta(days=i)
        qty = 10 + (i % 5)
        waste_rows.append((provider2_id, d.isoformat(), qty, "Mixed", "Sample data"))

    cur.executemany(
        "INSERT INTO waste_records (provider_id, waste_date, quantity_kg, category, notes) VALUES (?,?,?,?,?)",
        waste_rows
    )

    # ---- Food listings -------------------------------------------------
    now = datetime.now()
    food_listings = [
        (provider_id, "Vegetable Rice", 15, "Cooked Meal",
         (now - timedelta(hours=2)).strftime("%d %b %Y, %I:%M %p"),
         (now + timedelta(hours=4)).strftime("%d %b %Y, %I:%M %p"),
         "12 MG Road, Chennai", "9840000001", "Available", None),
        (provider_id, "Bread Loaves", 6, "Bakery",
         (now - timedelta(hours=5)).strftime("%d %b %Y, %I:%M %p"),
         (now + timedelta(hours=2)).strftime("%d %b %Y, %I:%M %p"),
         "12 MG Road, Chennai", "9840000001", "Available", None),
        (provider2_id, "Vegetable Curry & Rice", 20, "Cooked Meal",
         (now - timedelta(hours=1)).strftime("%d %b %Y, %I:%M %p"),
         (now + timedelta(hours=6)).strftime("%d %b %Y, %I:%M %p"),
         "45 Anna Salai, Chennai", "9840000002", "Claimed", ngo_id),
        (provider2_id, "Fruit Assortment", 8, "Fruits",
         (now - timedelta(hours=3)).strftime("%d %b %Y, %I:%M %p"),
         (now + timedelta(hours=3)).strftime("%d %b %Y, %I:%M %p"),
         "45 Anna Salai, Chennai", "9840000002", "Available", None),
    ]
    cur.executemany(
        """INSERT INTO food_listings
           (provider_id, food_name, quantity_kg, food_type, prepared_time,
            expiry_time, pickup_location, contact, status, claimed_by)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        food_listings
    )

    # ---- Scrap listings --------------------------------------------------
    scrap_listings = [
        (provider_id, "Vegetable Peels", 8, "Green Leaf Restaurant", "Today", "Farm / Animal Shelter", "Available", None),
        (provider_id, "Fruit Peels & Cores", 4, "Green Leaf Restaurant", "Today", "Farm", "Available", None),
        (provider2_id, "Vegetable Peels", 10, "Sunrise Hotel", "Today", "Animal Shelter", "Claimed", farmer_id),
    ]
    cur.executemany(
        """INSERT INTO scrap_listings
           (provider_id, scrap_type, quantity_kg, source, available_date, suitable_for, status, claimed_by)
           VALUES (?,?,?,?,?,?,?,?)""",
        scrap_listings
    )

    # ---- Pickup requests -----------------------------------------------
    pickups = [
        (provider_id, "Unavoidable Kitchen Waste", 12, "12 MG Road, Chennai",
         today.isoformat(), "5:00 PM", collector_id, "Scheduled", "Biogas Facility"),
        (provider_id, "Mixed Food Waste", 7, "12 MG Road, Chennai",
         (today - timedelta(days=2)).isoformat(), "6:00 PM", collector_id, "Completed", "Biogas Facility"),
        (provider2_id, "Unavoidable Waste", 9, "45 Anna Salai, Chennai",
         today.isoformat(), "4:30 PM", None, "Requested", "Biogas Facility"),
    ]
    cur.executemany(
        """INSERT INTO pickup_requests
           (provider_id, waste_type, quantity_kg, pickup_location, pickup_date,
            pickup_time, collection_partner_id, status, destination)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        pickups
    )

    # ---- Notifications --------------------------------------------------
    notifications = [
        (provider_id, "Hope Trust NGO viewed your Vegetable Rice listing.", 0),
        (provider_id, "Pickup for Unavoidable Kitchen Waste is Scheduled.", 0),
        (provider_id, "Your average Monday waste is higher than usual.", 1),
        (ngo_id, "New surplus food available: Vegetable Rice (15 kg).", 0),
        (collector_id, "New pickup request from Sunrise Hotel.", 0),
    ]
    cur.executemany(
        "INSERT INTO notifications (user_id, message, is_read) VALUES (?,?,?)",
        notifications
    )


# ---------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------

def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapped


def roles_required(*roles):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                flash("You do not have access to that page.", "danger")
                return redirect(url_for("dashboard"))
            return f(*args, **kwargs)
        return wrapped
    return decorator


def current_user():
    if "user_id" not in session:
        return None
    db = get_db()
    return db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()


@app.context_processor
def inject_globals():
    user = current_user()
    unread_count = 0
    if user:
        db = get_db()
        row = db.execute(
            "SELECT COUNT(*) AS c FROM notifications WHERE user_id = ? AND is_read = 0",
            (user["id"],)
        ).fetchone()
        unread_count = row["c"] if row else 0
    return dict(current_user=user, unread_count=unread_count, current_year=datetime.now().year)


# ---------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE lower(email) = ? AND password = ?",
            (email, password)
        ).fetchone()
        if user:
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["name"] = user["name"]
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password. Try one of the demo accounts below.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------
# Dashboard (role aware)
# ---------------------------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    db = get_db()

    if user["role"] == "provider":
        pid = user["id"]
        stats = compute_provider_stats(db, pid)
        records = db.execute(
            "SELECT waste_date, quantity_kg FROM waste_records WHERE provider_id = ? ORDER BY waste_date",
            (pid,)
        ).fetchall()
        records_dicts = [dict(r) for r in records]
        alert = generate_smart_alert(records_dicts)
        trend = weekly_trend(records_dicts, days=14)

        category_rows = db.execute(
            """SELECT category, SUM(quantity_kg) AS total FROM waste_records
               WHERE provider_id = ? GROUP BY category""",
            (pid,)
        ).fetchall()

        return render_template(
            "dashboard.html",
            role="provider",
            stats=stats,
            alert=alert,
            trend_labels=[t[0] for t in trend],
            trend_values=[t[1] for t in trend],
            category_labels=[r["category"] for r in category_rows],
            category_values=[r["total"] for r in category_rows],
        )

    elif user["role"] == "ngo":
        available_food = db.execute(
            """SELECT f.*, u.org_name AS provider_name FROM food_listings f
               JOIN users u ON u.id = f.provider_id
               WHERE f.status = 'Available' ORDER BY f.created_at DESC LIMIT 6"""
        ).fetchall()
        my_claims = db.execute(
            """SELECT f.*, u.org_name AS provider_name FROM food_listings f
               JOIN users u ON u.id = f.provider_id
               WHERE f.claimed_by = ? ORDER BY f.created_at DESC""",
            (user["id"],)
        ).fetchall()
        return render_template("dashboard.html", role="ngo",
                                available_food=available_food, my_claims=my_claims)

    elif user["role"] == "farmer":
        available_scraps = db.execute(
            """SELECT s.*, u.org_name AS provider_name FROM scrap_listings s
               JOIN users u ON u.id = s.provider_id
               WHERE s.status = 'Available' ORDER BY s.created_at DESC LIMIT 6"""
        ).fetchall()
        my_claims = db.execute(
            """SELECT s.*, u.org_name AS provider_name FROM scrap_listings s
               JOIN users u ON u.id = s.provider_id
               WHERE s.claimed_by = ? ORDER BY s.created_at DESC""",
            (user["id"],)
        ).fetchall()
        return render_template("dashboard.html", role="farmer",
                                available_scraps=available_scraps, my_claims=my_claims)

    elif user["role"] == "collector":
        requests_ = db.execute(
            """SELECT p.*, u.org_name AS provider_name FROM pickup_requests p
               JOIN users u ON u.id = p.provider_id
               ORDER BY p.created_at DESC"""
        ).fetchall()
        return render_template("dashboard.html", role="collector", requests=requests_)

    else:  # admin
        total_users = db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]
        total_food = db.execute("SELECT COUNT(*) c FROM food_listings").fetchone()["c"]
        total_scraps = db.execute("SELECT COUNT(*) c FROM scrap_listings").fetchone()["c"]
        total_pickups = db.execute("SELECT COUNT(*) c FROM pickup_requests").fetchone()["c"]
        total_waste_kg = db.execute("SELECT COALESCE(SUM(quantity_kg),0) t FROM waste_records").fetchone()["t"]
        users_by_role = db.execute("SELECT role, COUNT(*) c FROM users GROUP BY role").fetchall()
        recent_users = db.execute("SELECT * FROM users ORDER BY id DESC LIMIT 8").fetchall()
        return render_template(
            "dashboard.html", role="admin",
            total_users=total_users, total_food=total_food, total_scraps=total_scraps,
            total_pickups=total_pickups, total_waste_kg=total_waste_kg,
            users_by_role=users_by_role, recent_users=recent_users
        )


def compute_provider_stats(db, provider_id):
    def scalar(query, params=()):
        row = db.execute(query, params).fetchone()
        return list(row)[0] if row else 0

    today_str = datetime.now().date().isoformat()

    todays_surplus = scalar(
        "SELECT COALESCE(SUM(quantity_kg),0) FROM waste_records WHERE provider_id=? AND waste_date=?",
        (provider_id, today_str)
    )
    edible_food = scalar(
        "SELECT COALESCE(SUM(quantity_kg),0) FROM food_listings WHERE provider_id=? AND status='Available'",
        (provider_id,)
    )
    reusable_scraps = scalar(
        "SELECT COALESCE(SUM(quantity_kg),0) FROM scrap_listings WHERE provider_id=? AND status='Available'",
        (provider_id,)
    )
    unavoidable_waste = scalar(
        "SELECT COALESCE(SUM(quantity_kg),0) FROM pickup_requests WHERE provider_id=?",
        (provider_id,)
    )
    food_redistributed = scalar(
        "SELECT COALESCE(SUM(quantity_kg),0) FROM food_listings WHERE provider_id=? AND status IN ('Claimed','Picked Up')",
        (provider_id,)
    )
    waste_recovered = scalar(
        "SELECT COALESCE(SUM(quantity_kg),0) FROM pickup_requests WHERE provider_id=? AND status='Completed'",
        (provider_id,)
    )

    total_logged = scalar(
        "SELECT COALESCE(SUM(quantity_kg),0) FROM waste_records WHERE provider_id=?",
        (provider_id,)
    )
    diverted = food_redistributed + reusable_scraps + waste_recovered
    reduction_pct = round((diverted / total_logged) * 100, 1) if total_logged > 0 else 0

    return {
        "todays_surplus": round(todays_surplus, 1),
        "edible_food": round(edible_food, 1),
        "reusable_scraps": round(reusable_scraps, 1),
        "unavoidable_waste": round(unavoidable_waste, 1),
        "food_redistributed": round(food_redistributed, 1),
        "waste_recovered": round(waste_recovered, 1),
        "reduction_pct": reduction_pct,
    }


# ---------------------------------------------------------------------
# Surplus Food module
# ---------------------------------------------------------------------

@app.route("/surplus", methods=["GET", "POST"])
@login_required
def surplus():
    db = get_db()
    user = current_user()

    if request.method == "POST" and user["role"] == "provider":
        now = datetime.now().strftime("%d %b %Y, %I:%M %p")
        db.execute(
            """INSERT INTO food_listings
               (provider_id, food_name, quantity_kg, food_type, prepared_time,
                expiry_time, pickup_location, contact, status)
               VALUES (?,?,?,?,?,?,?,?, 'Available')""",
            (
                user["id"],
                request.form.get("food_name"),
                request.form.get("quantity_kg"),
                request.form.get("food_type"),
                now,
                request.form.get("expiry_time"),
                request.form.get("pickup_location"),
                request.form.get("contact"),
            )
        )
        db.commit()
        flash("Surplus food listed successfully.", "success")
        return redirect(url_for("surplus"))

    search = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "")

    if user["role"] == "provider":
        query = "SELECT f.*, u.org_name AS provider_name FROM food_listings f JOIN users u ON u.id=f.provider_id WHERE f.provider_id = ?"
        params = [user["id"]]
    else:
        query = "SELECT f.*, u.org_name AS provider_name FROM food_listings f JOIN users u ON u.id=f.provider_id WHERE 1=1"
        params = []

    if search:
        query += " AND f.food_name LIKE ?"
        params.append(f"%{search}%")
    if status_filter:
        query += " AND f.status = ?"
        params.append(status_filter)

    query += " ORDER BY f.created_at DESC"
    listings = db.execute(query, params).fetchall()

    return render_template("surplus.html", listings=listings, search=search, status_filter=status_filter)


@app.route("/surplus/claim/<int:food_id>", methods=["POST"])
@roles_required("ngo")
def claim_surplus(food_id):
    db = get_db()
    user = current_user()
    listing = db.execute("SELECT * FROM food_listings WHERE id=?", (food_id,)).fetchone()
    if listing and listing["status"] == "Available":
        db.execute(
            "UPDATE food_listings SET status='Claimed', claimed_by=? WHERE id=?",
            (user["id"], food_id)
        )
        db.execute(
            "INSERT INTO notifications (user_id, message) VALUES (?,?)",
            (listing["provider_id"], f"{user['org_name']} claimed your listing: {listing['food_name']}.")
        )
        db.commit()
        flash(f"You claimed '{listing['food_name']}'. Please arrange pickup.", "success")
    else:
        flash("This listing is no longer available.", "warning")
    return redirect(url_for("surplus"))


@app.route("/surplus/status/<int:food_id>", methods=["POST"])
@login_required
def update_surplus_status(food_id):
    db = get_db()
    new_status = request.form.get("status")
    if new_status in ("Available", "Claimed", "Picked Up", "Expired"):
        db.execute("UPDATE food_listings SET status=? WHERE id=?", (new_status, food_id))
        db.commit()
        flash("Status updated.", "success")
    return redirect(url_for("surplus"))


# ---------------------------------------------------------------------
# Scrap Reuse module
# ---------------------------------------------------------------------

@app.route("/scraps", methods=["GET", "POST"])
@login_required
def scraps():
    db = get_db()
    user = current_user()

    if request.method == "POST" and user["role"] == "provider":
        db.execute(
            """INSERT INTO scrap_listings
               (provider_id, scrap_type, quantity_kg, source, available_date, suitable_for, status)
               VALUES (?,?,?,?,?,?, 'Available')""",
            (
                user["id"],
                request.form.get("scrap_type"),
                request.form.get("quantity_kg"),
                user["org_name"],
                request.form.get("available_date"),
                request.form.get("suitable_for"),
            )
        )
        db.commit()
        flash("Reusable scrap listed successfully.", "success")
        return redirect(url_for("scraps"))

    if user["role"] == "provider":
        query = "SELECT s.*, u.org_name AS provider_name FROM scrap_listings s JOIN users u ON u.id=s.provider_id WHERE s.provider_id=? ORDER BY s.created_at DESC"
        listings = db.execute(query, (user["id"],)).fetchall()
    else:
        query = "SELECT s.*, u.org_name AS provider_name FROM scrap_listings s JOIN users u ON u.id=s.provider_id ORDER BY s.created_at DESC"
        listings = db.execute(query).fetchall()

    return render_template("scraps.html", listings=listings)


@app.route("/scraps/claim/<int:scrap_id>", methods=["POST"])
@roles_required("farmer")
def claim_scrap(scrap_id):
    db = get_db()
    user = current_user()
    listing = db.execute("SELECT * FROM scrap_listings WHERE id=?", (scrap_id,)).fetchone()
    if listing and listing["status"] == "Available":
        db.execute(
            "UPDATE scrap_listings SET status='Claimed', claimed_by=? WHERE id=?",
            (user["id"], scrap_id)
        )
        db.execute(
            "INSERT INTO notifications (user_id, message) VALUES (?,?)",
            (listing["provider_id"], f"{user['org_name']} claimed your scrap listing: {listing['scrap_type']}.")
        )
        db.commit()
        flash(f"You claimed '{listing['scrap_type']}'. Please arrange pickup.", "success")
    else:
        flash("This listing is no longer available.", "warning")
    return redirect(url_for("scraps"))


# ---------------------------------------------------------------------
# Waste Records module
# ---------------------------------------------------------------------

@app.route("/waste", methods=["GET", "POST"])
@roles_required("provider", "admin")
def waste():
    db = get_db()
    user = current_user()

    if request.method == "POST":
        db.execute(
            "INSERT INTO waste_records (provider_id, waste_date, quantity_kg, category, notes) VALUES (?,?,?,?,?)",
            (
                user["id"],
                request.form.get("waste_date"),
                request.form.get("quantity_kg"),
                request.form.get("category"),
                request.form.get("notes"),
            )
        )
        db.commit()
        flash("Waste record added.", "success")
        return redirect(url_for("waste"))

    records = db.execute(
        "SELECT * FROM waste_records WHERE provider_id=? ORDER BY waste_date DESC",
        (user["id"],)
    ).fetchall()
    return render_template("waste.html", records=records)


# ---------------------------------------------------------------------
# Pickup Requests module
# ---------------------------------------------------------------------

@app.route("/pickups", methods=["GET", "POST"])
@login_required
def pickups():
    db = get_db()
    user = current_user()

    if request.method == "POST" and user["role"] == "provider":
        db.execute(
            """INSERT INTO pickup_requests
               (provider_id, waste_type, quantity_kg, pickup_location, pickup_date, pickup_time, status)
               VALUES (?,?,?,?,?,?, 'Requested')""",
            (
                user["id"],
                request.form.get("waste_type"),
                request.form.get("quantity_kg"),
                request.form.get("pickup_location"),
                request.form.get("pickup_date"),
                request.form.get("pickup_time"),
            )
        )
        db.commit()
        flash("Pickup request submitted.", "success")
        return redirect(url_for("pickups"))

    if user["role"] == "provider":
        rows = db.execute(
            """SELECT p.*, u.org_name AS collector_name FROM pickup_requests p
               LEFT JOIN users u ON u.id = p.collection_partner_id
               WHERE p.provider_id=? ORDER BY p.created_at DESC""",
            (user["id"],)
        ).fetchall()
    elif user["role"] == "collector":
        rows = db.execute(
            """SELECT p.*, u.org_name AS provider_name FROM pickup_requests p
               JOIN users u ON u.id = p.provider_id
               ORDER BY p.created_at DESC"""
        ).fetchall()
    else:
        rows = db.execute(
            """SELECT p.*, u.org_name AS provider_name FROM pickup_requests p
               JOIN users u ON u.id = p.provider_id
               ORDER BY p.created_at DESC"""
        ).fetchall()

    return render_template("pickups.html", rows=rows)


@app.route("/pickups/status/<int:pickup_id>", methods=["POST"])
@roles_required("collector", "admin")
def update_pickup_status(pickup_id):
    db = get_db()
    user = current_user()
    new_status = request.form.get("status")
    valid = ("Requested", "Accepted", "Scheduled", "Collected", "Completed")
    if new_status in valid:
        if new_status == "Accepted":
            db.execute(
                "UPDATE pickup_requests SET status=?, collection_partner_id=? WHERE id=?",
                (new_status, user["id"], pickup_id)
            )
        else:
            db.execute("UPDATE pickup_requests SET status=? WHERE id=?", (new_status, pickup_id))

        pr = db.execute("SELECT * FROM pickup_requests WHERE id=?", (pickup_id,)).fetchone()
        if pr:
            db.execute(
                "INSERT INTO notifications (user_id, message) VALUES (?,?)",
                (pr["provider_id"], f"Pickup request '{pr['waste_type']}' is now {new_status}.")
            )
        db.commit()
        flash("Pickup status updated.", "success")
    return redirect(url_for("pickups"))


# ---------------------------------------------------------------------
# Smart Alerts page
# ---------------------------------------------------------------------

@app.route("/alerts")
@roles_required("provider", "admin")
def alerts():
    db = get_db()
    user = current_user()
    records = db.execute(
        "SELECT waste_date, quantity_kg FROM waste_records WHERE provider_id=? ORDER BY waste_date",
        (user["id"],)
    ).fetchall()
    records_dicts = [dict(r) for r in records]

    today_alert = generate_smart_alert(records_dicts)

    # Build a per-weekday breakdown for display
    from models.waste_prediction import calculate_day_of_week_average
    weekday_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    breakdown = []
    for idx, name in enumerate(weekday_names):
        avg, count, values = calculate_day_of_week_average(records_dicts, idx)
        breakdown.append({"day": name, "average_kg": avg, "count": count})

    notifications = db.execute(
        "SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT 15",
        (user["id"],)
    ).fetchall()

    return render_template("alerts.html", alert=today_alert, breakdown=breakdown, notifications=notifications)


@app.route("/notifications/mark-read", methods=["POST"])
@login_required
def mark_notifications_read():
    db = get_db()
    db.execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (session["user_id"],))
    db.commit()
    return redirect(request.referrer or url_for("dashboard"))


# ---------------------------------------------------------------------
# Impact page
# ---------------------------------------------------------------------

@app.route("/impact")
@login_required
def impact():
    db = get_db()

    total_redistributed = db.execute(
        "SELECT COALESCE(SUM(quantity_kg),0) t FROM food_listings WHERE status IN ('Claimed','Picked Up')"
    ).fetchone()["t"]
    total_scraps_reused = db.execute(
        "SELECT COALESCE(SUM(quantity_kg),0) t FROM scrap_listings WHERE status IN ('Claimed','Picked Up')"
    ).fetchone()["t"]
    total_recovered = db.execute(
        "SELECT COALESCE(SUM(quantity_kg),0) t FROM pickup_requests WHERE status='Completed'"
    ).fetchone()["t"]
    total_logged_waste = db.execute(
        "SELECT COALESCE(SUM(quantity_kg),0) t FROM waste_records"
    ).fetchone()["t"]

    # Simple prototype-level estimation formulas (clearly not scientific fact)
    estimated_meals = round(total_redistributed / 0.4)  # ~0.4 kg per meal
    estimated_biogas_m3 = round(total_recovered * 0.1, 1)  # ~0.1 m3 biogas per kg waste (rough estimate)
    diverted_total = total_redistributed + total_scraps_reused + total_recovered
    reduction_pct = round((diverted_total / total_logged_waste) * 100, 1) if total_logged_waste > 0 else 0

    return render_template(
        "impact.html",
        total_redistributed=round(total_redistributed, 1),
        total_scraps_reused=round(total_scraps_reused, 1),
        total_recovered=round(total_recovered, 1),
        estimated_meals=estimated_meals,
        estimated_biogas_m3=estimated_biogas_m3,
        reduction_pct=reduction_pct,
    )


# ---------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    db = get_db()
    user = current_user()

    if request.method == "POST":
        db.execute(
            "UPDATE users SET name=?, org_name=?, phone=? WHERE id=?",
            (
                request.form.get("name"),
                request.form.get("org_name"),
                request.form.get("phone"),
                user["id"],
            )
        )
        db.commit()
        session["name"] = request.form.get("name")
        flash("Profile updated.", "success")
        return redirect(url_for("profile"))

    return render_template("profile.html", user=user)


# ---------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------

@app.route("/admin/users")
@roles_required("admin")
def admin_users():
    db = get_db()
    users = db.execute("SELECT * FROM users ORDER BY id").fetchall()
    return render_template("admin_users.html", users=users)


# ---------------------------------------------------------------------
# JSON API (used by chart.js if needed for live refresh)
# ---------------------------------------------------------------------

@app.route("/api/waste-trend")
@login_required
def api_waste_trend():
    db = get_db()
    user = current_user()
    records = db.execute(
        "SELECT waste_date, quantity_kg FROM waste_records WHERE provider_id=? ORDER BY waste_date",
        (user["id"],)
    ).fetchall()
    trend = weekly_trend([dict(r) for r in records], days=14)
    return jsonify({"labels": [t[0] for t in trend], "values": [t[1] for t in trend]})


# ---------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------

if __name__ == "__main__":
    if not os.path.exists(DB_PATH):
        print("Initializing database with sample data...")
        init_db()
        print("Database ready:", DB_PATH)
    else:
        print("Using existing database:", DB_PATH)
    app.run(debug=True, host="127.0.0.1", port=5000)
