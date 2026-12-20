import sqlite3

import pytest

import db

pytestmark = pytest.mark.usefixtures('test_db')


def test_get_shift() -> None:
    for i in range(2):
        db.create_shift(8)
        result = db.get_shift(i + 1)
        assert result == {'id': i + 1, 'duration': 8}


def test_get_nonexistent_shift() -> None:
    result = db.get_shift(1)
    assert result is None


def test_update_existing_shift() -> None:
    db.create_shift(8)
    shift = db.update_shift(1, 5)

    assert shift == {'id': 1, 'duration': 5}
    assert shift == db.get_shift(1)


def test_update_nonexistent_shift() -> None:
    shift = db.update_shift(1, 5)
    assert shift is None


@pytest.mark.parametrize('duration', [0, -5])
def test_update_invalid_duration(duration: int) -> None:
    shift = db.create_shift(8)
    with pytest.raises(sqlite3.IntegrityError):
        db.update_shift(1, duration)
    assert shift == db.get_shift(1)


def test_delete_existing_shift() -> None:
    for _ in range(2):
        db.create_shift(8)
    result = db.delete_shift(2)

    assert result
    assert db.get_shift(1) is not None
    assert db.get_shift(2) is None


def test_delete_nonexistent_shift() -> None:
    db.create_shift(8)
    result = db.delete_shift(2)

    assert not result
    assert db.get_shift(1) is not None
