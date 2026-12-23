# Shift Tracker
## Overview
Shift Tracker is a simple REST API for managing work shifts. It is built with Python's standard library and SQLite, without external web frameworks.

## Requirements

- Python 3.14

### Development dependencies

- pytest
- Ruff

## Installation and usage
### Running the application
```bash
git clone https://github.com/KamilMutalov/shift-tracker.git
cd shift-tracker/
python3 app.py
```
Server address: 127.0.0.1:8000

### Development setup
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## API endpoints
Method | Endpoint      | Description
-------|---------------|-----------------------------------------------
GET    | /shifts/      | Get a list of all shifts
GET    | /shifts/{id}/ | Get a shift by ID
POST   | /shifts/      | Create a new shift with the specified duration
PATCH  | /shifts/{id}/ | Update a shift's duration
DELETE | /shifts/{id}/ | Delete a shift by ID

### Request example

Create a new shift:

```bash
curl -i http://127.0.0.1:8000/shifts/ \
  -H 'Content-Type: application/json' \
  -d '{"duration": 8}'
```

Response: `201 Created`

```json
{"id": 1, "duration": 8}
```

The ID is assigned automatically.

### Validation rules

- `duration` must be a positive integer less than or equal to `2^63 - 1`.
- The maximum request body size is 1024 bytes.

## Project structure
```text
shift-tracker
    app.py: WSGI-application
    db.py: Database layer methods
    pyproject.toml: Ruff and pytest config file
    requirements.txt: Requirements
    tests/
        conftest.py: Test fixtures
        test_app.py: Tests for app.py
        test_db.py: Tests for dp.py
```

## Testing
```bash
pytest
ruff check .
ruff format --check .
```
