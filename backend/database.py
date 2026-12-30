import sqlite3
from pathlib import Path
from contextlib import contextmanager

BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "database"
DB_PATH = DB_DIR / "factory.db"


@contextmanager
def get_connection():
    DB_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():

    with get_connection() as connection:

        # Existing products table - preserved
        connection.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT,
                supplier_name TEXT,
                supplier_cost REAL,
                selling_price REAL,
                status TEXT DEFAULT 'research'
            )
        """)

        # Workflow records
        connection.execute("""
            CREATE TABLE IF NOT EXISTS workflow_runs (
                workflow_id TEXT PRIMARY KEY,
                workflow_name TEXT NOT NULL,
                status TEXT NOT NULL,
                total_steps INTEGER NOT NULL,
                next_step INTEGER NOT NULL DEFAULT 0,
                steps_json TEXT NOT NULL,
                pending_approval_json TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # Individual workflow steps
        connection.execute("""
            CREATE TABLE IF NOT EXISTS workflow_steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workflow_id TEXT NOT NULL,
                step_number INTEGER NOT NULL,
                department TEXT NOT NULL,
                status TEXT NOT NULL,
                task_id TEXT,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL,

                FOREIGN KEY (workflow_id)
                    REFERENCES workflow_runs(workflow_id)
                    ON DELETE CASCADE,

                UNIQUE (workflow_id, step_number)
            )
        """)

        # Approval and rejection history
        connection.execute("""
            CREATE TABLE IF NOT EXISTS workflow_approvals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workflow_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                step_number INTEGER NOT NULL,
                decision TEXT NOT NULL,
                actor TEXT NOT NULL,
                reason TEXT,
                created_at TEXT NOT NULL,

                FOREIGN KEY (workflow_id)
                    REFERENCES workflow_runs(workflow_id)
                    ON DELETE CASCADE,

                CHECK (decision IN ('approved', 'rejected'))
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_workflow_steps_workflow
            ON workflow_steps(workflow_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_workflow_approvals_workflow
            ON workflow_approvals(workflow_id)
        """)

    print(f"Database initialized: {DB_PATH}")


if __name__ == "__main__":
    initialize_database()
