import json
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock
from wsgiref.types import WSGIEnvironment

import pytest

import app
import db


@pytest.fixture
def test_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / 'test.db'
    monkeypatch.setattr(db, 'DB', str(path))
    db.init_db()


def test_get_root() -> None:
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'GET',
        'PATH_INFO': '/',
    }
    response = app.do_request(environ)
    headers = dict(response.headers)
    expected_body = b'Hello, world!'

    assert response.status == '200 OK'
    assert headers['Content-Type'] == 'text/plain'
    assert headers['Content-Length'] == str(len(expected_body))
    assert response.body == expected_body


def test_delete_shifts() -> None:
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'DELETE',
        'PATH_INFO': '/shifts/',
    }
    response = app.do_request(environ)
    headers = dict(response.headers)
    expected_body = b'Method not allowed'

    assert response.status == '405 Method Not Allowed'
    assert headers['Content-Type'] == 'text/plain'
    assert headers['Content-Length'] == str(len(expected_body))
    assert headers.get('Allow') == 'GET, POST'
    assert response.body == expected_body


def test_get_not_found() -> None:
    environ = {
        'REQUEST_METHOD': 'GET',
        'PATH_INFO': '/abracadabra/',
    }
    response = app.do_request(environ)
    headers = dict(response.headers)
    expected_body = b'Not found'

    assert response.status == '404 Not Found'
    assert headers['Content-Type'] == 'text/plain'
    assert headers['Content-Length'] == str(len(expected_body))
    assert response.body == expected_body


@pytest.mark.usefixtures('test_db')
def test_create_shift() -> None:
    body = json.dumps({'duration': 8}).encode('utf-8')
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'POST',
        'PATH_INFO': '/shifts/',
        'CONTENT_LENGTH': str(len(body)),
        'CONTENT_TYPE': 'application/json',
        'wsgi.input': BytesIO(body),
    }

    response = app.do_request(environ)
    headers = dict(response.headers)

    assert response.status == '201 Created'
    assert headers['Content-Type'] == 'application/json'
    assert headers['Content-Length'] == str(len(response.body))

    expected_data = {'id': 1, 'duration': 8}
    data = json.loads(response.body)
    assert expected_data == data
    assert db.get_shifts() == [data]


@pytest.mark.usefixtures('test_db')
def test_empty_shifts() -> None:
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'GET',
        'PATH_INFO': '/shifts/',
    }
    response = app.do_request(environ)
    headers = dict(response.headers)

    assert response.status == '200 OK'
    assert headers['Content-Type'] == 'application/json'
    assert json.loads(response.body) == []


@pytest.mark.usefixtures('test_db')
@pytest.mark.parametrize(
    'body, expected_body',
    [
        (b'{"duration": 8', 'Invalid JSON'),
        (b'{"duration": -5}', '"duration" must be positive'),
        (b'{"duration": 0}', '"duration" must be positive'),
        (b'{"duration": true}', '"duration" must be int'),
        (b'{"duration": "8"}', '"duration" must be int'),
        (b'{"duration": null}', '"duration" must be int'),
        (b'{}', '"duration" must be in dict'),
        (b'', 'Content length must be positive'),
        (b'[]', 'Object must be dict'),
    ],
)
def test_invalid_create_shift(body: bytes, expected_body: str) -> None:
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'POST',
        'PATH_INFO': '/shifts/',
        'CONTENT_LENGTH': str(len(body)),
        'CONTENT_TYPE': 'application/json',
        'wsgi.input': BytesIO(body),
    }

    response = app.do_request(environ)
    headers = dict(response.headers)

    assert response.status == '400 Bad Request'
    assert response.body == expected_body.encode('utf-8')
    assert headers['Content-Type'] == 'text/plain'
    assert headers['Content-Length'] == str(len(response.body))

    assert db.get_shifts() == []


@pytest.mark.usefixtures('test_db')
def test_get_shift() -> None:
    for i in range(5):
        db.create_shift(8)
        result = db.get_shift(i + 1)
        assert result == {'id': i + 1, 'duration': 8}


@pytest.mark.usefixtures('test_db')
def test_get_nonexistent_shift() -> None:
    result = db.get_shift(1)
    assert result is None


@pytest.mark.usefixtures('test_db')
def test_get_shifts() -> None:
    db.create_shift(8)
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'GET',
        'PATH_INFO': '/shifts/',
    }
    response = app.do_request(environ)
    headers = dict(response.headers)

    assert response.status == '200 OK'
    assert headers['Content-Type'] == 'application/json'

    expected_data = [{'id': 1, 'duration': 8}]
    data = json.loads(response.body)
    assert expected_data == data


def test_start_response() -> None:
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'GET',
        'PATH_INFO': '/',
    }
    response = app.do_request(environ)

    mock = Mock()
    body = app.application(environ, mock)

    mock.assert_called_once_with(response.status, response.headers)
    assert response.body == b''.join(body)
