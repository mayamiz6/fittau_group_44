# FITTAU

A project by group 44. FITTAU is a Hebrew website for running a fitness studio: trainees buy a subscription and register for workouts, while the studio's admins manage the schedule, trainers and prices, and view reports.

**Live site:** will be added after deployment

## Features

- **Visitors:** a home page with workout types, prices and FAQ, plus registration and login. A new account waits for an admin's approval.
- **Trainees:** personal page, health declaration, buying and extending a subscription, workout schedule with filters, registering for workouts and canceling a registration.
- **Admins:** approving new trainees, viewing trainee details, scheduling workouts, replacing a workout's trainer or type, and managing trainers and their certifications, special workout types and subscription prices.
- **Admin reports:** overview, occupancy by time slot, age groups and trainer activity, filtered by date.

The site works on desktop and phone, and has three display modes: light, dark and Eran.

## Technologies

- **Server:** Python, Flask and Flask-Session
- **Database:** MySQL
- **Client:** HTML and CSS, no JavaScript

## Running locally

You need Python 3 and a running MySQL server. Run the commands from the project folder.

1. Install the requirements:

   ```
   pip install -r requirements.txt
   ```

2. Create the database: use the project's SQL file to create the tables and data on your MySQL server. The file is not included in this repository.

3. Copy `.env.example` to a new file named `.env`, and fill in these variables:

   ```
   DB_HOST
   DB_PORT
   DB_USER
   DB_PASSWORD
   DB_NAME
   ```

4. Start the site:

   ```
   python main.py
   ```

The site opens at <http://127.0.0.1:5000>.

## File structure

| File or folder | Purpose |
| --- | --- |
| `main.py` | Starts the site; routes, input checks and permissions |
| `db.py` | Database connection and all SQL queries |
| `rules.py` | Studio rules and calculations: subscriptions, quotas, costs and reports |
| `texts/he.py` | The site's Hebrew texts |
| `templates/` | HTML page templates |
| `static/` | The stylesheet, `css/style.css`, and the logo |
| `requirements.txt` | Python packages to install |
| `.env.example` | Example settings file |
| `fittau-design-spec.md` | Design and page specification (in Hebrew) |
