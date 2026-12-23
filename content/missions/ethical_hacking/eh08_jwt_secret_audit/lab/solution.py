import base64, json


def audit_jwt_header(token: str) -> dict:
    return {'alg': '', 'safe': False}
