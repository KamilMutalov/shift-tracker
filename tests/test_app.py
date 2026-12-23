import json
from io import BytesIO
from unittest.mock import Mock
from wsgiref.types import WSGIEnvironment

import pytest

import app
import db


def test_unknown_route() -> None:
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
def test_wsgi_application() -> None:
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'GET',
        'PATH_INFO': '/shifts/',
    }
    response = app.do_request(environ)

    mock = Mock()
    body = app.application(environ, mock)

    mock.assert_called_once_with(response.status, response.headers)
    assert response.body == b''.join(body)


@pytest.mark.usefixtures('test_db')
def test_get_shifts_empty() -> None:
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
def test_get_shifts_nonempty() -> None:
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


@pytest.mark.usefixtures('test_db')
@pytest.mark.parametrize('duration', [8, 2**63 - 1])
def test_create_shift(duration: int) -> None:
    body = json.dumps({'duration': duration}).encode('utf-8')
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

    expected_data = {'id': 1, 'duration': duration}
    data = json.loads(response.body)
    assert expected_data == data
    assert db.get_shifts() == [data]


@pytest.mark.usefixtures('test_db')
@pytest.mark.parametrize(
    'body, expected_body',
    [
        (b'{"duration": 8', 'Invalid JSON'),
        (b'{"duration": -5}', '"duration" must be positive'),
        (b'{"duration": 0}', '"duration" must be positive'),
        (
            b'{"duration": 9223372036854775808}',
            '"duration" must be lower than 2^63',
        ),
        (b'{"duration": true}', '"duration" must be int'),
        (b'{"duration": "8"}', '"duration" must be int'),
        (b'{"duration": null}', '"duration" must be int'),
        (b'{}', '"duration" must be in dict'),
        (b'', 'Content length must be positive'),
        (b'[]', 'Object must be dict'),
    ],
)
def test_create_shift_invalid_body(body: bytes, expected_body: str) -> None:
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


def test_shifts_method_not_allowed() -> None:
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


@pytest.mark.usefixtures('test_db')
def test_get_existing_shift() -> None:
    db.create_shift(8)
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'GET',
        'PATH_INFO': '/shifts/1/',
    }
    response = app.do_request(environ)

    assert response.status == '200 OK'
    assert ('Content-Type', 'application/json') in response.headers
    assert json.loads(response.body) == {'id': 1, 'duration': 8}


@pytest.mark.usefixtures('test_db')
@pytest.mark.parametrize(
    'method, path_info, expected_status, expected_body',
    [
        ('GET', '/shifts/999/', '404 Not Found', b'Not found'),
        (
            'POST',
            '/shifts/1/',
            '405 Method Not Allowed',
            b'Method not allowed',
        ),
        ('GET', '/shifts/abc/', '404 Not Found', b'Not found'),
        ('GET', '/shifts/1/edit/', '404 Not Found', b'Not found'),
        ('GET', '/shifts/0/', '404 Not Found', b'Not found'),
        ('GET', f'/shifts/{2**63}/', '404 Not Found', b'Not found'),
        ('GET', f'/shifts/{"9" * 4400}/', '404 Not Found', b'Not found'),
        ('DELETE', '/shifts/0/', '404 Not Found', b'Not found'),
        ('DELETE', f'/shifts/{2**63}/', '404 Not Found', b'Not found'),
        ('DELETE', f'/shifts/{"9" * 4400}/', '404 Not Found', b'Not found'),
        ('PATCH', '/shifts/0/', '404 Not Found', b'Not found'),
        ('PATCH', f'/shifts/{2**63}/', '404 Not Found', b'Not found'),
        ('PATCH', f'/shifts/{"9" * 4400}/', '404 Not Found', b'Not found'),
    ],
)
def test_shift_route_errors(
    method: str, path_info: str, expected_status: str, expected_body: bytes
) -> None:
    db.create_shift(8)
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': method,
        'PATH_INFO': path_info,
    }
    response = app.do_request(environ)

    assert response.status == expected_status
    assert response.body == expected_body
    if expected_status == '405 Method Not Allowed':
        assert ('Allow', 'GET, PATCH, DELETE') in response.headers


@pytest.mark.usefixtures('test_db')
@pytest.mark.parametrize('duration', [5, 2**63 - 1])
def test_update_existing_shift(duration: int) -> None:
    db.create_shift(8)
    body = json.dumps({'duration': duration}).encode('utf-8')
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'PATCH',
        'PATH_INFO': '/shifts/1/',
        'CONTENT_LENGTH': str(len(body)),
        'CONTENT_TYPE': 'application/json',
        'wsgi.input': BytesIO(body),
    }
    response = app.do_request(environ)

    assert response.status == '200 OK'
    assert ('Content-Type', 'application/json') in response.headers
    assert json.loads(response.body) == db.get_shift(1)
    assert db.get_shift(1) == {'id': 1, 'duration': duration}


@pytest.mark.usefixtures('test_db')
def test_update_nonexistent_shift() -> None:
    db.create_shift(8)
    body = json.dumps({'duration': 5}).encode('utf-8')
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'PATCH',
        'PATH_INFO': '/shifts/2/',
        'CONTENT_LENGTH': str(len(body)),
        'CONTENT_TYPE': 'application/json',
        'wsgi.input': BytesIO(body),
    }
    response = app.do_request(environ)

    assert response.status == '404 Not Found'


@pytest.mark.usefixtures('test_db')
@pytest.mark.parametrize(
    'body',
    [
        b'{"duration": null}',
        b'{"boba": 5}',
        b'{}',
        b'[]',
        b'"aboba"',
        b'{"duration": 0}',
        b'{"duration": -5}',
        b'{"duration": true}',
        b'{"duration": "8"}',
        b'agsagfafa',
    ],
)
def test_update_shift_invalid_body(body: bytes) -> None:
    shift = db.create_shift(8)
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'PATCH',
        'PATH_INFO': '/shifts/1/',
        'CONTENT_TYPE': 'application/json',
        'CONTENT_LENGTH': str(len(body)),
        'wsgi.input': BytesIO(body),
    }
    response = app.do_request(environ)

    assert response.status == '400 Bad Request'
    assert shift == db.get_shift(1)


@pytest.mark.usefixtures('test_db')
def test_delete_existing_shift() -> None:
    db.create_shift(8)
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'DELETE',
        'PATH_INFO': '/shifts/1/',
    }
    response = app.do_request(environ)

    assert response.status == '204 No Content'
    assert response.body == b''
    assert 'Content-Length' not in dict(response.headers)
    assert db.get_shifts() == []


@pytest.mark.usefixtures('test_db')
def test_delete_nonexistent_shift() -> None:
    shift = db.create_shift(8)
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'DELETE',
        'PATH_INFO': '/shifts/2/',
    }
    response = app.do_request(environ)

    assert response.status == '404 Not Found'
    assert response.body == b'Not found'
    assert db.get_shift(1) == shift


@pytest.mark.usefixtures('test_db')
@pytest.mark.parametrize(
    'body_size, expected_status',
    [(1024, '201 Created'), (1025, '413 Content Too Large')],
)
def test_validate_request_body_size(
    body_size: int, expected_status: str
) -> None:
    body = b'{"duration": 8}'.ljust(body_size)
    environ: WSGIEnvironment = {
        'REQUEST_METHOD': 'POST',
        'PATH_INFO': '/shifts/',
        'CONTENT_TYPE': 'application/json',
        'CONTENT_LENGTH': str(len(body)),
        'wsgi.input': BytesIO(body),
    }
    response = app.do_request(environ)

    assert response.status == expected_status
