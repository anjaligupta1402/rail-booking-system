# RailBook — Train Ticket Booking Website

A full-stack rail ticket booking website built with **Flask** (Python) and **SQLite**.
Users can search trains, register/login, book tickets with a confirmed PNR, view their
bookings, and cancel them. Includes a simple admin panel to add trains and view all
bookings.

## Features

- Search trains by source, destination, and date
- Live seat availability per class (Sleeper / AC 3 Tier / AC 2 Tier)
- User registration & login (passwords hashed with Werkzeug)
- Book a ticket → auto-generated 10-digit PNR + seat number
- "My Bookings" page with cancel-ticket option
- Ticket confirmation page styled like a real perforated train ticket
- Admin panel (`/admin/login`) to add new trains and see all bookings + revenue stats
- Data persists in a local SQLite file (`railway.db`) — nothing is lost on refresh/restart

## Project Structure

```
rail-booking-system/
├── app.py                 # Flask app & all routes
├── database.py            # SQLite schema + sample train data
├── requirements.txt
├── static/
│   ├── css/style.css       # All styling (ticket/departure-board design)
│   └── js/script.js
├── templates/
│   ├── base.html
│   ├── index.html          # Home / search form
│   ├── results.html        # Search results (ticket-stub cards)
│   ├── book.html            # Passenger details form
│   ├── confirmation.html   # Ticket confirmation page
│   ├── my_bookings.html
│   ├── login.html / register.html
│   ├── admin_login.html / admin.html
└── railway.db              # created automatically on first run
```

## How to Run (Windows / Mac / Linux)

1. **Install Python 3.9+** if you don't have it already ([python.org](https://www.python.org/downloads/)).

2. **Open a terminal in this folder** and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the app:**
   ```bash
   python app.py
   ```

4. Open your browser at **http://127.0.0.1:5000**

The database (`railway.db`) and 8 sample trains are created automatically the first
time you run the app.

## Demo Logins

| Role  | Email                | Password   |
|-------|-----------------------|------------|
| Admin | admin@railbook.com   | admin123   |
| User  | *(create your own via Sign Up)* | |

Admin panel: go to **http://127.0.0.1:5000/admin/login**

## Sample Routes to Try Searching

- Howrah → New Delhi
- Mumbai Central → New Delhi
- New Delhi → Amritsar
- Howrah → Chennai Central

## Resetting the Database

If you want to wipe all bookings/users and start fresh with just the sample trains,
delete `railway.db` and run the app again — it will be recreated automatically.

```bash
rm railway.db        # Mac/Linux
del railway.db        # Windows
python app.py
```

## Tech Used

- **Backend:** Python, Flask
- **Database:** SQLite (via Python's built-in `sqlite3`)
- **Auth:** Flask sessions + Werkzeug password hashing
- **Frontend:** HTML, Jinja2 templates, hand-written CSS (no framework), Google Fonts
  (Fraunces, IBM Plex Sans, IBM Plex Mono)

## Notes for Submission / Demo

- This uses Flask's built-in development server, which is fine for a project demo
  but not for production use.
- All seat/fare data for the 8 sample trains is in `database.py` — edit the
  `sample_trains` list there to change them, or add more trains from the Admin panel.
