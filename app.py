import random
import string
from datetime import datetime, date

from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

from database import get_db, init_db

app = Flask(__name__)
app.secret_key = "rail-booking-secret-key-change-in-production"

ADMIN_EMAIL = "admin@railbook.com"
ADMIN_PASSWORD = "admin123"

SEAT_CLASSES = {
    "Sleeper": {"seats_col": "seats_sleeper", "fare_col": "fare_sleeper", "prefix": "S"},
    "AC 3 Tier": {"seats_col": "seats_ac3", "fare_col": "fare_ac3", "prefix": "B"},
    "AC 2 Tier": {"seats_col": "seats_ac2", "fare_col": "fare_ac2", "prefix": "A"},
}


def generate_pnr():
    return "".join(random.choices(string.digits, k=10))


def seats_booked(db, train_id, journey_date, seat_class):
    row = db.execute(
        """SELECT COUNT(*) AS c FROM bookings
           WHERE train_id = ? AND journey_date = ? AND seat_class = ? AND status = 'Confirmed'""",
        (train_id, journey_date, seat_class),
    ).fetchone()
    return row["c"]


def current_user():
    if "user_id" not in session:
        return None
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    db.close()
    return user


@app.context_processor
def inject_user():
    return {"current_user": current_user(), "today": date.today().isoformat()}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/search")
def search():
    source = request.args.get("source", "").strip()
    destination = request.args.get("destination", "").strip()
    journey_date = request.args.get("date", "").strip()

    db = get_db()
    query = "SELECT * FROM trains WHERE 1=1"
    params = []
    if source:
        query += " AND LOWER(source) LIKE LOWER(?)"
        params.append(f"%{source}%")
    if destination:
        query += " AND LOWER(destination) LIKE LOWER(?)"
        params.append(f"%{destination}%")
    trains = db.execute(query, params).fetchall()

    results = []
    for t in trains:
        availability = {}
        for cls, meta in SEAT_CLASSES.items():
            total = t[meta["seats_col"]]
            if total == 0:
                continue
            booked = seats_booked(db, t["id"], journey_date, cls) if journey_date else 0
            availability[cls] = {
                "total": total,
                "available": max(total - booked, 0),
                "fare": t[meta["fare_col"]],
            }
        results.append({"train": t, "availability": availability})
    db.close()

    return render_template(
        "results.html",
        results=results,
        source=source,
        destination=destination,
        journey_date=journey_date,
        searched=bool(source or destination),
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not name or not email or not password:
            flash("Saare fields bharna zaroori hai.", "error")
            return render_template("register.html")

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            flash("Ye email already registered hai. Login karein.", "error")
            db.close()
            return render_template("register.html")

        db.execute(
            "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        db.commit()
        db.close()
        flash("Account ban gaya! Ab login karein.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        db.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(url_for("index"))

        flash("Email ya password galat hai.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logout ho gaye.", "success")
    return redirect(url_for("index"))


@app.route("/book/<int:train_id>", methods=["GET", "POST"])
def book(train_id):
    if not current_user():
        flash("Booking ke liye pehle login karein.", "error")
        return redirect(url_for("login"))

    db = get_db()
    train = db.execute("SELECT * FROM trains WHERE id = ?", (train_id,)).fetchone()
    if not train:
        db.close()
        flash("Train nahi mili.", "error")
        return redirect(url_for("index"))

    journey_date = request.args.get("date") or request.form.get("journey_date", "")
    seat_class = request.args.get("seat_class") or request.form.get("seat_class", "Sleeper")

    if request.method == "POST":
        passenger_name = request.form["passenger_name"].strip()
        age = request.form["age"]
        gender = request.form["gender"]
        journey_date = request.form["journey_date"]
        seat_class = request.form["seat_class"]

        meta = SEAT_CLASSES[seat_class]
        total_seats = train[meta["seats_col"]]
        booked = seats_booked(db, train_id, journey_date, seat_class)

        if booked >= total_seats:
            flash("Maaf kijiye, is class mein seats full hain.", "error")
            db.close()
            return redirect(url_for("book", train_id=train_id, date=journey_date, seat_class=seat_class))

        seat_number = f"{meta['prefix']}{booked + 1}"
        fare = train[meta["fare_col"]]
        pnr = generate_pnr()

        db.execute(
            """INSERT INTO bookings
               (pnr, user_id, train_id, journey_date, passenger_name, age, gender,
                seat_class, seat_number, fare, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Confirmed')""",
            (pnr, session["user_id"], train_id, journey_date, passenger_name, age,
             gender, seat_class, seat_number, fare),
        )
        db.commit()
        db.close()
        flash("Ticket book ho gaya!", "success")
        return redirect(url_for("confirmation", pnr=pnr))

    available_classes = {
        cls: train[meta["seats_col"]] for cls, meta in SEAT_CLASSES.items() if train[meta["seats_col"]] > 0
    }
    db.close()
    return render_template(
        "book.html",
        train=train,
        journey_date=journey_date,
        seat_class=seat_class,
        seat_classes=SEAT_CLASSES,
        available_classes=available_classes,
    )


@app.route("/confirmation/<pnr>")
def confirmation(pnr):
    db = get_db()
    booking = db.execute(
        """SELECT b.*, t.name AS train_name, t.train_number, t.source, t.destination,
                  t.departure_time, t.arrival_time
           FROM bookings b JOIN trains t ON b.train_id = t.id
           WHERE b.pnr = ?""",
        (pnr,),
    ).fetchone()
    db.close()
    if not booking:
        flash("Booking nahi mili.", "error")
        return redirect(url_for("index"))
    return render_template("confirmation.html", booking=booking)


@app.route("/my-bookings")
def my_bookings():
    user = current_user()
    if not user:
        flash("Pehle login karein.", "error")
        return redirect(url_for("login"))

    db = get_db()
    bookings = db.execute(
        """SELECT b.*, t.name AS train_name, t.train_number, t.source, t.destination,
                  t.departure_time, t.arrival_time
           FROM bookings b JOIN trains t ON b.train_id = t.id
           WHERE b.user_id = ?
           ORDER BY b.booking_date DESC""",
        (user["id"],),
    ).fetchall()
    db.close()
    return render_template("my_bookings.html", bookings=bookings)


@app.route("/cancel/<int:booking_id>", methods=["POST"])
def cancel_booking(booking_id):
    user = current_user()
    if not user:
        return redirect(url_for("login"))

    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if booking and booking["user_id"] == user["id"]:
        db.execute("UPDATE bookings SET status = 'Cancelled' WHERE id = ?", (booking_id,))
        db.commit()
        flash("Ticket cancel ho gaya.", "success")
    db.close()
    return redirect(url_for("my_bookings"))


# ---------- Admin ----------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            session["is_admin"] = True
            return redirect(url_for("admin_dashboard"))
        flash("Admin credentials galat hain.", "error")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("index"))


@app.route("/admin/dashboard", methods=["GET", "POST"])
def admin_dashboard():
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    db = get_db()

    if request.method == "POST":
        db.execute(
            """INSERT INTO trains
               (train_number, name, source, destination, departure_time, arrival_time,
                duration, seats_sleeper, seats_ac3, seats_ac2, fare_sleeper, fare_ac3, fare_ac2)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                request.form["train_number"], request.form["name"], request.form["source"],
                request.form["destination"], request.form["departure_time"], request.form["arrival_time"],
                request.form["duration"], int(request.form["seats_sleeper"]), int(request.form["seats_ac3"]),
                int(request.form["seats_ac2"]), int(request.form["fare_sleeper"]), int(request.form["fare_ac3"]),
                int(request.form["fare_ac2"]),
            ),
        )
        db.commit()
        flash("Naya train add ho gaya.", "success")

    trains = db.execute("SELECT * FROM trains ORDER BY id DESC").fetchall()
    bookings = db.execute(
        """SELECT b.*, t.name AS train_name, u.name AS user_name
           FROM bookings b
           JOIN trains t ON b.train_id = t.id
           JOIN users u ON b.user_id = u.id
           ORDER BY b.booking_date DESC"""
    ).fetchall()
    stats = {
        "total_trains": len(trains),
        "total_bookings": db.execute("SELECT COUNT(*) c FROM bookings WHERE status='Confirmed'").fetchone()["c"],
        "total_users": db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"],
        "revenue": db.execute("SELECT COALESCE(SUM(fare),0) r FROM bookings WHERE status='Confirmed'").fetchone()["r"],
    }
    db.close()
    return render_template("admin.html", trains=trains, bookings=bookings, stats=stats)


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)