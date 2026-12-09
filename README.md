# Constraint-Based College Timetable Generator

A complete Django web application using **Google OR-Tools CP-SAT** to generate conflict-free college timetables with configurable hard/soft constraints, manual entry editing with hard-constraint validation, CSV bulk import, version history, and Excel/PDF exports.

## Tech Stack
- **Backend:** Python 3.11+, Django, SQLite
- **Solver:** Google OR-Tools CP-SAT (`ortools`)
- **Frontend:** Django Templates + Bootstrap 5 + minimal JavaScript
- **Exports:** `openpyxl` (Excel `.xlsx`), `reportlab` (PDF `.pdf`)

## Setup & Run

1. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run migrations:**
   ```bash
   python manage.py migrate
   ```

4. **Seed demo data, sample constraints, and demo user:**
   ```bash
   python manage.py seed_demo
   ```
   - Demo login: `admin` / `admin123`

5. **Start the development server:**
   ```bash
   python manage.py runserver
   ```
   Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser.

## Running Tests

```bash
python manage.py test scheduler
```
