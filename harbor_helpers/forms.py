import secrets

from flask import request, session


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(32)
    return session["csrf"]


def valid_csrf():
    token = session.get("csrf")
    return bool(token) and secrets.compare_digest(
        token.encode(), request.form.get("csrf", "").encode()
    )
