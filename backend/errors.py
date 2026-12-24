"""Merkezi hata yönetimi. /api altındaki hatalar JSON olarak döner."""
import traceback

from flask import current_app, request
from flask_wtf.csrf import CSRFError
from sqlalchemy.exc import OperationalError
from werkzeug.exceptions import HTTPException

from backend.extensions import db, login_manager
from backend.utils.exceptions import ApiError
from backend.utils.responses import error_response

HTTP_ERRORS = {
    400: ("BAD_REQUEST", "Geçersiz istek."),
    401: ("UNAUTHORIZED", "Bu işlem için giriş yapmalısınız."),
    403: ("FORBIDDEN", "Bu işlem için yetkiniz yok."),
    404: ("NOT_FOUND", "Kayıt bulunamadı."),
    405: ("METHOD_NOT_ALLOWED", "Bu adres için HTTP metodu geçersiz."),
    409: ("CONFLICT", "Veri çakışması oluştu."),
    413: ("PAYLOAD_TOO_LARGE", "Gönderilen veri çok büyük."),
    415: ("UNSUPPORTED_MEDIA_TYPE", "İstek JSON formatında olmalıdır."),
    429: ("TOO_MANY_REQUESTS", "Çok fazla istek gönderildi."),
    500: ("INTERNAL_ERROR", "Sunucu hatası oluştu."),
    503: ("SERVICE_UNAVAILABLE", "Servis şu anda kullanılamıyor."),
}


def _is_api_request():
    return request.path.startswith("/api/")


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return error_response(
            error.message, error.error_code, error.status, error.data
        )

    @app.errorhandler(CSRFError)
    def handle_csrf(error):
        return error_response("CSRF doğrulaması başarısız.", "CSRF_ERROR", 400)

    @app.errorhandler(HTTPException)
    def handle_http(error):
        # Yönlendirmeler ve normal sayfalar Flask'ın kendi yanıtını kullanır.
        if not _is_api_request() or error.code is None or error.code < 400:
            return error
        code, message = HTTP_ERRORS.get(error.code, ("HTTP_ERROR", "İstek başarısız."))
        return error_response(message, code, error.code)

    @app.errorhandler(OperationalError)
    def handle_database(error):
        db.session.rollback()
        # Ayrıntı (SQL, parametre) kişisel veri içerebilir; yalnızca türü logla.
        current_app.logger.error("Veritabanı hatası: %s", type(error.orig).__name__)
        return error_response(
            "Veritabanına şu anda ulaşılamıyor.", "DATABASE_UNAVAILABLE", 503
        )

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        if current_app.debug:
            raise error
        # Hata metni kişisel veri içerebilir; yalnızca türünü ve yerini logla.
        current_app.logger.error(
            "Beklenmeyen hata: %s\n%s",
            type(error).__name__,
            "".join(traceback.format_tb(error.__traceback__)),
        )
        return error_response("Sunucu hatası oluştu.", "INTERNAL_ERROR", 500)

    @login_manager.unauthorized_handler
    def handle_unauthorized():
        code, message = HTTP_ERRORS[401]
        return error_response(message, code, 401)
