import base64
import unittest

from deploy.gate import AcademicDemoGate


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


if __name__ == "__main__":
    unittest.main()
