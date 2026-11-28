# FeastForward – Smart Food Waste Management Platform

FeastForward is an academic prototype web platform that follows a four-stage
zero-waste strategy: **PREVENT → REDISTRIBUTE → REUSE → RECOVER**.

It connects food providers (restaurants, hotels, canteens) with NGOs and
volunteers (surplus food redistribution), farmers and animal shelters (scrap
reuse), and waste-collection/biogas partners (waste recovery), with an admin
console to oversee the whole platform.

---

## 1. Technology Used

| Layer      | Technology                              |
|------------|-------------------------------------------|
| Frontend   | HTML, CSS, JavaScript, Bootstrap 5        |
| Backend    | Python 3, Flask                           |
| Database   | SQLite (file: `database.db`)              |
| Charts     | Chart.js                                  |
| Icons      | Font Awesome                              |

The app is a standard Flask + Jinja2 server-rendered application (no separate
JS build step required) so it is easy to run and demonstrate for a college
project.

---

## 2. Main Features

- **Role-based portals** for 5 user types: Food Provider, NGO/Volunteer,
  Farmer/Animal Shelter, Waste Collection/Biogas Partner, and Admin.
- **Dashboard** with stat cards (Today's Surplus, Edible Food, Reusable
  Scraps, Unavoidable Waste, Food Redistributed, Waste Recovered, Estimated
  Waste Reduction) and 5 Chart.js visualizations.
- **Surplus Food module** – providers list edible surplus; NGOs search,
  filter and claim it.
- **Reusable Scraps module** – providers list vegetable peels/kitchen scraps;
  farmers and animal shelters request them.
- **Waste Records module** – providers log daily waste by category.
- **Waste Pickup module** – providers request pickups; collection partners
  accept/update status through to completion, destined for a biogas facility.
- **Smart Waste Alert System** – a simple, transparent day-of-week averaging
  model (see below) that flags days where waste tends to run high.
- **Impact page** – prototype-level estimates of meals supported, biogas
  potential, and overall waste-reduction percentage.
- **In-app notifications** for claims, pickups, and alerts.
- **Landing page** with Hero, How It Works, platform modules, and SDG
  alignment (SDG 2, 7, 11, 12, 17) sections.
- **Demo login** with role-based navigation (see credentials below).

---

## 3. Database

SQLite database (`database.db`), auto-created on first run from
`database/schema.sql`, with these tables:

- `users` – all accounts (provider, ngo, farmer, collector, admin)
- `food_listings` – surplus food listings and their claim/pickup status
- `waste_records` – daily logged waste per provider, used by the alert system
- `scrap_listings` – vegetable peels / kitchen scraps listings
- `pickup_requests` – waste collection requests and their status pipeline
  (Requested → Accepted → Scheduled → Collected → Completed)
- `notifications` – simple in-app notifications per user

Sample/demo data (multiple users, ~35 days of waste history, sample food and
scrap listings, sample pickup requests, and notifications) is inserted
automatically the first time the app runs, so the platform is testable
immediately.

To reset the database at any time, simply delete `database.db` and restart
the app — it will be recreated with fresh sample data.

---

## 4. Smart Alert Mechanism

Implemented in `models/waste_prediction.py`. It is intentionally simple and
transparent (as required for an academic prototype — **it is not presented
as a highly accurate AI model**):

1. It reads a food provider's `waste_records` history.
2. It groups records by day of week (Monday, Tuesday, …).
3. It calculates the plain average waste for the current weekday.
4. If that weekday's average is noticeably higher than the provider's
   overall daily average, it raises a "reduce preparation" style alert;
   otherwise it reports the pattern as normal.

Example logic:

```
Monday 1 → 18 kg
Monday 2 → 20 kg
Monday 3 → 22 kg
Monday 4 → 21 kg
Average  → 20.25 kg
Alert: "Your average Monday waste is 20.25 kg. Consider reducing
        today's preparation quantity."
```

The full per-weekday breakdown is visible on the **Smart Alerts** page.

---

## 5. Project Structure

```
feastforward/
│
├── app.py                     # Main Flask application (routes, logic)
├── requirements.txt
├── README.md
├── database.db                 # Created automatically on first run
│
├── templates/
│   ├── base.html                # Shared layout (sidebar + topbar / public nav)
│   ├── index.html                # Landing page
│   ├── login.html
│   ├── dashboard.html            # Role-aware dashboard
│   ├── surplus.html
│   ├── scraps.html
│   ├── waste.html
│   ├── pickups.html
│   ├── alerts.html
│   ├── impact.html
│   ├── profile.html
│   └── admin_users.html
│
├── static/
│   ├── css/style.css
│   ├── js/app.js
│   └── images/                   (empty – icons are used instead)
│
├── models/
│   └── waste_prediction.py       # Smart Waste Alert logic
│
└── database/
    └── schema.sql                # Table definitions
```

---

## 6. How to Run

### Step 1 — Install Python
Make sure Python 3.9+ is installed. Check with:
```bash
python --version
```

### Step 2 — Create a virtual environment
```bash
python -m venv venv
```

Activate it:

- **Windows:**
  ```bash
  venv\Scripts\activate
  ```
- **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```

### Step 3 — Install requirements
```bash
pip install -r requirements.txt
```

### Step 4 — Initialize the database
No separate step needed — the database is created automatically (with
sample data) the first time you run the app in Step 5.

### Step 5 — Run Flask
```bash
python app.py
```

### Step 6 — Open the browser
```
http://127.0.0.1:5000
```

### Step 7 — Login using demo credentials
See table below. Click **Login** on the landing page.

---

## 7. Demo Login Credentials

> ⚠️ These are **demo credentials for prototype/evaluation purposes only**.

| Role                  | Email                          | Password  |
|------------------------|---------------------------------|-----------|
| Food Provider           | provider@feastforward.com       | demo123   |
| Food Provider (2nd)     | provider2@feastforward.com      | demo123   |
| NGO / Volunteer         | ngo@feastforward.com            | demo123   |
| NGO / Volunteer (2nd)   | ngo2@feastforward.com           | demo123   |
| Farmer / Shelter        | farmer@feastforward.com         | demo123   |
| Farmer / Shelter (2nd)  | shelter@feastforward.com        | demo123   |
| Collection/Biogas Partner | collector@feastforward.com    | demo123   |
| Admin                   | admin@feastforward.com          | admin123  |

---

## 8. Application Entry Point

The application is started by running:

```bash
python app.py
```

This file (`app.py`) initializes the SQLite database (if not already
present), registers all routes, and starts the Flask development server on
`http://127.0.0.1:5000`.

---

## 9. Notes for Presentation / Demo

- Log in as **Food Provider** to show the dashboard, smart alerts, surplus
  food listing, scrap listing, waste logging, and pickup requests.
- Log in as **NGO** to show claiming surplus food.
- Log in as **Farmer/Shelter** to show requesting scraps.
- Log in as **Collector** to show accepting and updating pickup status.
- Log in as **Admin** to show the platform-wide statistics and user list.
- The **Impact** page is visible to all roles and summarizes redistributed
  food, reused scraps, recovered waste, and prototype-level estimates for
  meals supported and biogas potential.

This project intentionally keeps its architecture simple (single Flask app,
server-rendered templates, SQLite) so it is easy to explain, run, and
demonstrate for a college assignment/viva.
