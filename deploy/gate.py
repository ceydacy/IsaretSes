"""Small HTTPS-only outer access gate for a private academic demonstration.

The production reverse proxy must terminate HTTPS and never expose the
application port directly. Credentials are not part of the Flask database.
"""
import base64
import binascii
import hmac


class AcademicDemoGate:
    def __init__(self, app, username, password):
        if not username or ":" in username or len(password) < 24:
            raise ValueError("Configure a demo username and a random password of at least 24 characters.")
        self.app = app
        self.expected = (username + ":" + password).encode("utf-8")

    def __call__(self, environ, start_response):
        if environ.get("wsgi.url_scheme") != "https":
            return self._error(start_response, "403 Forbidden", b"HTTPS required.")
        scheme, _, token = environ.get("HTTP_AUTHORIZATION", "").partition(" ")
        supplied = b""
        if scheme.lower() == "basic" and len(token) <= 4096:
            try:
                supplied = base64.b64decode(token, validate=True)
            except (ValueError, binascii.Error):
                pass
        if not hmac.compare_digest(supplied, self.expected):
            return self._error(
                start_response, "401 Unauthorized", b"Private academic demonstration.",
                [("WWW-Authenticate", 'Basic realm="IsaretSes academic demo", charset="UTF-8"')],
            )
        # The inner app owns its existing session/login; do not pass outer credentials on.
        clean_environ = dict(environ)
        clean_environ.pop("HTTP_AUTHORIZATION", None)
        return self.app(clean_environ, start_response)

    @staticmethod
    def _error(start_response, status, body, extra=()):
        start_response(status, [
            ("Content-Type", "text/plain; charset=utf-8"),
            ("Content-Length", str(len(body))),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
            ("X-Frame-Options", "DENY"),
            ("Strict-Transport-Security", "max-age=31536000"),
            *extra,
        ])
        return [body]
