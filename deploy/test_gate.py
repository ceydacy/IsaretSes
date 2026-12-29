import base64
import unittest

from deploy.gate import AcademicDemoGate, CodespacesCanonicalHost


def header(value):
    return "Basic " + base64.b64encode(value.encode()).decode()


class GateTests(unittest.TestCase):
    def setUp(self):
        self.executed = []
        self.password = "test-only-password-123456789"
        def inner(env, start):
            self.executed.append(env)
            start("200 OK", [])
            return [b"ok"]
        self.gate = AcademicDemoGate(inner, "demo", self.password)

    def request(self, protocol, authorization=None):
        env = {"wsgi.url_scheme": protocol}
        if authorization is not None:
            env["HTTP_AUTHORIZATION"] = authorization
        result = {}
        def start(status, headers):
            result.update(status=status, headers=dict(headers))
        result["body"] = b"".join(self.gate(env, start))
        return result

    def test_http_never_enters_application(self):
        self.assertEqual(self.request("http", header("demo:" + self.password))["status"], "403 Forbidden")
        self.assertFalse(self.executed)

    def test_missing_wrong_or_malformed(self):
        for value in (None, header("demo:wrong"), "Basic ???", "Bearer secret"):
            with self.subTest(value=value):
                response = self.request("https", value)
                self.assertEqual(response["status"], "401 Unauthorized")
                self.assertIn("WWW-Authenticate", response["headers"])
                self.assertEqual(response["headers"]["Cache-Control"], "no-store")
        self.assertFalse(self.executed)

    def test_valid_and_secret_removed_before_inner_app(self):
        self.assertEqual(self.request("https", header("demo:" + self.password))["status"], "200 OK")
        self.assertNotIn("HTTP_AUTHORIZATION", self.executed[0])

    def test_reject_weak_or_bad_username(self):
        with self.assertRaises(ValueError):
            AcademicDemoGate(lambda *_: [], "demo", "short")
        with self.assertRaises(ValueError):
            AcademicDemoGate(lambda *_: [], "demo:bad", self.password)


class CodespacesHostTests(unittest.TestCase):
    def setUp(self):
        self.seen = []
        self.host = "demo-8000.app.github.dev"
        def inner(env, start):
            self.seen.append(env)
            start("200 OK", [])
            return [b"ok"]
        self.gate = AcademicDemoGate(
            CodespacesCanonicalHost(inner, self.host), "demo", "test-only-password-123456789")

    def request(self, host, scheme="https", auth=True):
        env = {"wsgi.url_scheme": scheme, "HTTP_HOST": host,
               "HTTP_X_FORWARDED_HOST": "untrusted.invalid"}
        if auth:
            env["HTTP_AUTHORIZATION"] = header("demo:test-only-password-123456789")
        result = {}
        def start(status, headers):
            result["status"] = status
        b"".join(self.gate(env, start))
        return result["status"]

    def test_observed_proxy_host_mapped_to_exact_https_origin(self):
        for host in ("localhost:8000", self.host, self.host + ":443"):
            self.assertEqual(self.request(host), "200 OK")
            self.assertEqual(self.seen[-1]["HTTP_HOST"], self.host)
            self.assertEqual(self.seen[-1]["SERVER_PORT"], "443")
            self.assertNotIn("HTTP_X_FORWARDED_HOST", self.seen[-1])
            self.assertNotIn("HTTP_AUTHORIZATION", self.seen[-1])

    def test_untrusted_host_and_port_rejected(self):
        for host in ("untrusted.invalid", "localhost:9000", "localhost",
                     "other-8000.app.github.dev"):
            self.assertEqual(self.request(host), "400 Bad Request")
        self.assertEqual(self.seen, [])

    def test_https_and_outer_password_still_required(self):
        self.assertEqual(self.request("localhost:8000", auth=False), "401 Unauthorized")
        self.assertEqual(self.request("localhost:8000", scheme="http"), "403 Forbidden")
        self.assertEqual(self.seen, [])

    def test_explicit_codespaces_origin_only(self):
        for host in ("*.app.github.dev", "example.invalid", "demo-9000.app.github.dev"):
            with self.assertRaises(ValueError):
                CodespacesCanonicalHost(lambda *_: [], host)


if __name__ == "__main__":
    unittest.main()
