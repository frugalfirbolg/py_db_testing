## Simple Postgres Trigger Test Project

This is a minimal Python project that demonstrates testing a Postgres trigger.
The database has:

- `users` table with basic user fields and an `encrypted_password`.
- `purchases` table linked to users.
- `password_changes` table that records when a user's password is changed, including
  whether the change came from a Forgot Password flow.

An `AFTER UPDATE` trigger on `users.encrypted_password` writes rows into
`password_changes`. The automated tests verify that behavior.

### Project Layout

- `db/schema.sql` – core tables (`users`, `purchases`, `password_changes`).
- `db/triggers.sql` – trigger function `log_password_change` and trigger definition.
- `src/config.py` – database configuration (env-driven).
- `src/db.py` – helpers for connecting, initializing schema/triggers, and changing passwords.
- `tests/conftest.py` – pytest fixtures for DB initialization and cleanup.
- `tests/test_password_change_trigger.py` – tests for the password-change trigger.
- `docker-compose.yml` – local Postgres instance.
- `requirements.txt` – Python dependencies.

### Prerequisites

- Python 3.10+ (recommended)
- Docker and docker-compose

### Setup

1. **Start Postgres**

   From the project root:

   ```bash
   docker compose up -d
   ```

   This starts a Postgres instance with:

   - `POSTGRES_DB=app_db`
   - `POSTGRES_USER=app_user`
   - `POSTGRES_PASSWORD=app_password`

2. **Create and activate a virtual environment (optional but recommended)**

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

### Running the Tests

With Postgres running and dependencies installed, from the project root:

```bash
python -m pytest
```

The tests will:

- Ensure the schema and triggers are applied (`initialize_database`).
- Insert users.
- Change passwords via:
  - Direct update (`change_password_direct`), expecting `initiated_by_forgot = false`.
  - Forgot Password flow (`change_password_via_forgot`), expecting `initiated_by_forgot = true`.
- Confirm that non-password updates do **not** create `password_changes` rows.

