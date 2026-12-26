"""Tarayıcı güvenlik başlıkları ve güvenli JSON okuma."""
import re

from flask import request
from flask.json.provider import DefaultJSONProvider

CDN = "https://cdn.jsdelivr.net"

# Sayfanın hangi kaynaklardan dosya yükleyebileceği. Satır içi <script> çalışmaz.
CONTENT_POLICY = {
    "default-src": "'self'",
    "script-src": f"'self' {CDN}",
    # Şablonlardaki style="..." nitelikleri için 'unsafe-inline' gereklidir.
    "style-src": f"'self' 'unsafe-inline' {CDN} https://fonts.googleapis.com",
    "font-src": f"'self' {CDN} https://fonts.gstatic.com",
    # Sözlük ve eğitim görselleri başka https adreslerinde bulunabilir.
    "img-src": "'self' data: https:",
    "media-src": "'self' blob: https:",
    "connect-src": "'self'",
    "object-src": "'none'",
    "base-uri": "'none'",
    "form-action": "'self'",
    "frame-ancestors": "'none'",
}

# MediaPipe tarayıcıda derlenen kod (WebAssembly) kullanır ve dosyalarını CDN'den
# indirir. Bu izinler yalnızca kamera sayfasında verilir.
RECOGNITION_POLICY = {
    **CONTENT_POLICY,
    "script-src": f"'self' {CDN} 'unsafe-eval' blob:",
    "connect-src": f"'self' {CDN}",
    "worker-src": "'self' blob:",
}


def _policy_text(policy):
    return "; ".join(f"{name} {value}" for name, value in policy.items())


class SafeJSONProvider(DefaultJSONProvider):
    """Geçersiz JSON'un sunucu hatasına (500) yol açmasını önler."""

    ensure_ascii = False  # Türkçe karakterler JSON'da okunur kalsın

    def loads(self, s, **kwargs):
        try:
            value = super().loads(s, **kwargs)
        except RecursionError:
            raise ValueError("JSON çok fazla iç içe.") from None
        text = s.decode("utf-8", "ignore") if isinstance(s, bytes) else s
        if re.search(r"\\ud[89a-f]", text, re.IGNORECASE):
            # Eşi olmayan \ud800 gibi karakterler veritabanına yazılamaz.
            # UnicodeEncodeError bir ValueError'dır; istek 400 ile reddedilir.
            self.dumps(value).encode("utf-8")
        return value


def init_security(app):
    app.json = SafeJSONProvider(app)
    default_policy = _policy_text(CONTENT_POLICY)
    recognition_policy = _policy_text(RECOGNITION_POLICY)

    @app.after_request
    def add_headers(response):
        headers = response.headers
        headers["Content-Security-Policy"] = (
            recognition_policy
            if request.endpoint == "main.recognition"
            else default_policy
        )
        headers["X-Content-Type-Options"] = "nosniff"
        headers["X-Frame-Options"] = "DENY"
        headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
        if app.config["ENV_NAME"] == "production":
            headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.endpoint != "static":
            # Ad, CSRF token ve hesap bilgisi tarayıcı önbelleğinde kalmasın.
            headers["Cache-Control"] = "no-store"
        return response
