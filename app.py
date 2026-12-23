import json
import re
from collections.abc import Callable
from typing import cast
from wsgiref.simple_server import make_server
from wsgiref.types import StartResponse, WSGIEnvironment

import db


class Response:
    def __init__(
        self,
        status: str,
        body: str | bytes,
        content_type: str = 'text/plain',
    ) -> None:
        self.status = status
        self.body = body.encode('utf-8') if isinstance(body, str) else body
        self.headers = [('Content-Type', content_type)]
        if status != '204 No Content':
            self.headers.append(('Content-Length', str(len(self.body))))


def get_shifts(environ: WSGIEnvironment) -> Response:
    body = json.dumps(db.get_shifts())
    return Response('200 OK', body, content_type='application/json')


def get_selected_shift(environ: WSGIEnvironment, shift_id: int) -> Response:
    body = db.get_shift(shift_id)
    if body is not None:
        json_body = json.dumps(body)
        return Response('200 OK', json_body, content_type='application/json')
    return Response('404 Not Found', 'Not found')


MAX_REQUEST_BODY_SIZE = 1024


def validate_duration_request(environ: WSGIEnvironment) -> Response | int:
    content_length = environ.get('CONTENT_LENGTH')
    if not content_length:
        return Response('400 Bad Request', 'Empty Body')

    try:
        content_length = int(content_length)
    except ValueError:
        return Response('400 Bad Request', 'Content length must be int')

    if content_length < 1:
        return Response('400 Bad Request', 'Content length must be positive')
    if content_length > MAX_REQUEST_BODY_SIZE:
        return Response('413 Content Too Large', 'Content too large')

    stream = environ['wsgi.input']
    body = stream.read(content_length)
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        return Response('400 Bad Request', 'Invalid JSON')
    except UnicodeDecodeError:
        return Response('400 Bad Request', 'Invalid JSON encoding')

    if not isinstance(data, dict):
        return Response('400 Bad Request', 'Object must be dict')
    data = cast(dict[str, object], data)

    if 'duration' not in data:
        return Response('400 Bad Request', '"duration" must be in dict')

    duration = data['duration']
    if type(duration) is not int:
        return Response('400 Bad Request', '"duration" must be int')

    if duration <= 0:
        return Response('400 Bad Request', '"duration" must be positive')

    if duration >= 2**63:
        return Response(
            '400 Bad Request', '"duration" must be lower than 2^63'
        )

    return duration


def create_shift(environ: WSGIEnvironment) -> Response:
    result = validate_duration_request(environ)
    if isinstance(result, Response):
        return result

    new_shift = db.create_shift(result)
    return Response(
        '201 Created',
        json.dumps(new_shift),
        'application/json',
    )


def not_allowed(environ: WSGIEnvironment) -> Response:
    return Response('405 Method Not Allowed', 'Method not allowed')


def not_found(environ: WSGIEnvironment) -> Response:
    return Response('404 Not Found', 'Not found')


def update_selected_shift(environ: WSGIEnvironment, shift_id: int) -> Response:
    result = validate_duration_request(environ)
    if isinstance(result, Response):
        return result

    updated_shift = db.update_shift(shift_id, result)
    if updated_shift is not None:
        return Response(
            '200 OK',
            json.dumps(updated_shift),
            'application/json',
        )
    return Response('404 Not Found', 'Not found')


def delete_selected_shift(environ: WSGIEnvironment, shift_id: int) -> Response:
    result = db.delete_shift(shift_id)
    if result:
        return Response('204 No Content', '')
    return Response('404 Not Found', 'Not found')


type Handler = Callable[..., Response]

ROUTES: dict[str, dict[str, Handler]] = {
    r'/shifts/': {
        'GET': get_shifts,
        'POST': create_shift,
    },
    r'/shifts/(\d+)/': {
        'GET': get_selected_shift,
        'PATCH': update_selected_shift,
        'DELETE': delete_selected_shift,
    },
}


def do_request(environ: WSGIEnvironment) -> Response:
    method = environ['REQUEST_METHOD']
    path_info = environ['PATH_INFO']

    for pattern, allowed_methods in ROUTES.items():
        found = re.fullmatch(pattern, path_info)
        if found is None:
            continue

        handler = allowed_methods.get(method)
        if handler is None:
            response = not_allowed(environ)
            response.headers.append(
                ('Allow', ', '.join(allowed_methods.keys()))
            )
            return response

        try:
            args = tuple(int(i) for i in found.groups())
        except ValueError:
            pass
        else:
            if all(1 <= i <= 2**63 - 1 for i in args):
                return handler(environ, *args)

    return not_found(environ)


def application(
    environ: WSGIEnvironment,
    start_response: StartResponse,
) -> tuple[bytes]:
    response = do_request(environ)
    start_response(response.status, response.headers)
    return (response.body,)


if __name__ == '__main__':
    db.init_db()
    with make_server('127.0.0.1', 8000, application) as server:
        server.serve_forever()
