from pathlib import Path

import pytest

import db


@pytest.fixture
def test_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / 'test.db'
    monkeypatch.setattr(db, 'DB', str(path))
    db.init_db()
