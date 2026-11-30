# Disaster Relief Supply Management System

A Python desktop application for coordinating disaster victims' emergency requests, volunteers and relief inventory. It uses **Tkinter** for the GUI and **SQLite** for persistent storage. No third-party Python packages are required.

## Requirements
- Python 3.8 or newer
- Tkinter (included with most Windows Python installations; on some Linux distributions install the `python3-tk` package)

## Run on Windows
1. Extract the ZIP file.
2. Open PowerShell or Command Prompt in the extracted project folder.
3. Run `py run_gui.py` (or `python run_gui.py`).
4. Sign in using the demo administrator account below, or register a victim/volunteer account.

For the text interface, run `py run_cli.py`.

## Demo administrator
- Email: `admin@disaster-relief.com`
- Password: `admin123`

Change this demo credential before using the application with real data. This is an academic prototype, not a production emergency-response platform.

## Main workflows
- **Victim:** register, submit an emergency request, and track its status.
- **Volunteer:** register and view requests assigned by an administrator.
- **Administrator:** review requests, update request status, assign volunteers, view registered volunteers, add relief inventory and update stock quantities.

## Database design
SQLite creates `data/disaster_relief.db` automatically on first launch. Core tables:
- `users` – victim accounts
- `volunteers` – volunteer accounts
- `admins` – administrator accounts
- `emergency_requests` – requests submitted by victims, with priority/status and optional volunteer assignment
- `inventory` – available relief supplies
- `supply_requests` – schema for linking requests to inventory allocations

The database layer uses parameterized SQL and foreign-key constraints. New passwords are stored using PBKDF2-HMAC-SHA256 with a random salt. Legacy SHA-256 hashes from the earlier prototype remain readable for compatibility; users should change those passwords after migration.

## Tests
Run from the project root:

```bash
py -m unittest discover -s src/scripts -p "test_system.py"
```

Tests use a temporary database and do not change your application data.

## Project structure
```text
src/disaster_relief/core/database.py   SQLite schema and data-access methods
src/disaster_relief/core/auth.py       Authentication manager
src/disaster_relief/gui/main_window.py Tkinter GUI
src/disaster_relief/cli/interfaces.py  Command-line interface
run_gui.py                             GUI launcher
run_cli.py                             CLI launcher
data/                                  Local SQLite database (created on first run)
```

## Limitations
This is a student prototype. It does not provide verified emergency dispatch, geospatial routing, SMS/email notifications, audit logging, role-based deployment controls, encrypted database files, or a hardened admin credential reset flow. Do not use it to coordinate real emergencies without substantial security, reliability and operational work.
