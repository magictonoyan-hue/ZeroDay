import json


def parse_api_response(status_code: int, body: str) -> dict:
    # TODO: верни {'ok': True, 'user': ...} или {'ok': False, 'code': status_code}
    return {'ok': False, 'code': status_code}
