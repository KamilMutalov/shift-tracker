import sqlite3
from contextlib import closing

DB = 'shift.db'


def init_db() -> None:
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute("""
                CREATE TABLE IF NOT EXISTS shifts (
                    id INTEGER PRIMARY KEY,
                    duration INTEGER NOT NULL CHECK (duration > 0)
                ) STRICT;
            """)


def get_shifts() -> list[dict[str, int]]:
    with closing(sqlite3.connect(DB)) as conn, conn:
        cursor = conn.execute('SELECT * FROM shifts')
        return [
            {'id': shift_id, 'duration': duration}
            for shift_id, duration in cursor
        ]


def create_shift(duration: int) -> dict[str, int]:
    with closing(sqlite3.connect(DB)) as conn, conn:
        cursor = conn.execute(
            'INSERT INTO shifts (duration) VALUES (?) RETURNING id, duration',
            (duration,),
        )
        return {'id': cursor.fetchone()[0], 'duration': duration}


# chatgpt loh
