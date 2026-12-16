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

## Class Allocation

Theory and tutorial allocations are for the whole section. Batch selection is only for labs: leave the batch blank to schedule a lab for the whole section (all batches at once), or select a batch to schedule that lab for the selected batch. Courses with both theory/tutorial and lab hours need a whole-section allocation for theory/tutorials; add batch allocations as needed for labs.

## Faculty Weekly Hours

Create designations in **Setup Data → Designations** by typing a designation name and its maximum weekly hours. Assign each faculty member a designation. For a faculty member with a special role such as HOD, Coordinator, or Dean, enable the special-designation option and enter the role name and its weekly maximum; that maximum replaces the regular designation maximum. Timetable generation strictly enforces the applicable maximum.

## Project structure

The Django app lives in `scheduler/`. Each package exposes its public names through `__init__.py`, so callers can continue to use imports such as `from scheduler.solver import generate_timetable`.

| Path inside `scheduler/` | Responsibility |
| --- | --- |
| `models/` | Academic data, faculty, rooms, courses, calendar, allocations, constraints and timetable records |
| `forms/` | Form fields, Bootstrap widgets and input validation |
| `views/` | Dashboard, setup, constraints, generation, timetable editing and file transfers |
| `views/registry.py` | Model and form configuration for the shared setup pages |
| `solver/` | Session construction, feasibility checks, CP-SAT model building and result storage |
| `validators.py` | Checks for manual timetable edits |
| `importer/` | CSV samples, file parsing and per-entity row handlers |
| `exporter/` | Shared timetable grids and separate Excel and PDF writers |
| `management/demo/` | Demo records created by the `seed_demo` command |
| `tests/` | Solver, web workflow and CSV import tests |

To trace a generation request, start with `views/generation.py`. It checks the submitted sections, creates a timetable version and starts the background worker. The worker calls `solver/generation.py`, which runs the checks, builds the model, applies constraints, solves and passes the result to `solver/results.py`.

Django templates live in `scheduler/templates/scheduler/`. Their scripts and styles live in `static/js/scheduler/` and `static/css/app.css`. The root `index.html` is a standalone animation with its own files in `static/js/lily/` and `static/css/lily.css`.

## Running Tests

```bash
python manage.py test scheduler
```
