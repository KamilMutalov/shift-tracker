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


def get_shift(shift_id: int) -> dict[str, int] | None:
    with closing(sqlite3.connect(DB)) as conn, conn:
        cursor = conn.execute(
            'SELECT id, duration FROM shifts WHERE id = ?;', (shift_id,)
        )
        if (fetched := cursor.fetchone()) is not None:
            fetched_id, fetched_duration = fetched
            return {'id': fetched_id, 'duration': fetched_duration}
        return None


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
        fetched_id, fetched_duration = cursor.fetchone()
        return {'id': fetched_id, 'duration': fetched_duration}


def update_shift(shift_id: int, duration: int) -> dict[str, int] | None:
    with closing(sqlite3.connect(DB)) as conn, conn:
        cursor = conn.execute(
            'UPDATE shifts SET duration = ? '
            'WHERE id = ? RETURNING id, duration',
            (duration, shift_id),
        )
        if (fetched := cursor.fetchone()) is not None:
            fetched_id, fetched_duration = fetched
            return {'id': fetched_id, 'duration': fetched_duration}
        return None


def delete_shift(shift_id: int) -> bool:
    with closing(sqlite3.connect(DB)) as conn, conn:
        cursor = conn.execute(
            'DELETE FROM shifts WHERE id = ?;',
            (shift_id,),
        )
        return cursor.rowcount == 1
