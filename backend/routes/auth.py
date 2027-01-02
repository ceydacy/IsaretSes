"""Kayıt, giriş, çıkış ve oturum bilgisi."""
import hashlib

from flask import Blueprint, request, session
from flask_limiter.util import get_remote_address
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf.csrf import generate_csrf

from backend.extensions import limiter
from backend.services.auth_service import (
    authenticate,
    change_password,
    create_user,
    rename_user,
    request_password_reset,
    reset_password,
)
from backend.utils.responses import success_response
from backend.utils.serializers import user_data
from backend.utils.validators import (
    get_json_object,
    normalize_email,
    validate_login,
    validate_registration,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _login_key():
    """Giriş sınırı IP + e-posta için tutulur; e-posta açık olarak saklanmaz."""
    data = request.get_json(silent=True)
    email = normalize_email(data.get("email")) if isinstance(data, dict) else ""
    digest = hashlib.sha256(email.encode()).hexdigest()
    return f"{get_remote_address()}:{digest}"


def _login_failed(response):
    return response.status_code == 401


def _start_session(user):
    session.clear()  # önceki oturum bilgisi taşınmaz
    session.permanent = True  # süre: PERMANENT_SESSION_LIFETIME
    login_user(user)


@auth_bp.get("/csrf-token")
def csrf_token():
    """POST, PUT, PATCH ve DELETE isteklerinde X-CSRFToken başlığına yazılır."""
    return success_response({"csrf_token": generate_csrf()})


@auth_bp.post("/register")
@limiter.limit("30 per hour")
def register():
    user = create_user(**validate_registration(get_json_object()))
    return success_response(
        {"user": user_data(user)}, "Kayıt başarılı. Giriş yapabilirsiniz.", 201
    )


@auth_bp.post("/login")
# Yalnızca hatalı denemeler sayılır.
@limiter.limit("5 per 15 minutes", key_func=_login_key, deduct_when=_login_failed)
@limiter.limit("50 per 15 minutes", deduct_when=_login_failed)
def login():
    user = authenticate(*validate_login(get_json_object()))
    _start_session(user)
    # Oturum yenilendiği için eski CSRF token geçersizdir; yenisi gönderilir.
    return success_response(
        {"user": user_data(user), "csrf_token": generate_csrf()}, "Giriş başarılı."
    )


@auth_bp.post("/forgot-password")
@limiter.limit("3 per 15 minutes", key_func=_login_key)
@limiter.limit("20 per hour")
def forgot_password():
    request_password_reset(get_json_object().get("email"))
    # Kayıtlı olmayan adres için de aynı yanıt verilir.
    return success_response(
        message="Bu adrese ait etkin bir hesap varsa parola yenileme bağlantısı "
        "gönderildi. Gereksiz (spam) klasörünü de kontrol edin."
    )


@auth_bp.post("/reset-password")
@limiter.limit("20 per hour")
def reset_password_with_link():
    user = reset_password(get_json_object())
    # Oturum burada açılır; aksi hâlde parolasını unutup 5 kez yanlış deneyen kişi
    # yeni parolasıyla da 15 dakika beklerdi.
    _start_session(user)
    return success_response(
        {"user": user_data(user), "csrf_token": generate_csrf()},
        "Parolanız yenilendi.",
    )


@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    return success_response(message="Çıkış yapıldı.")


@auth_bp.get("/me")
@login_required
def me():
    return success_response({"user": user_data(current_user)})


@auth_bp.patch("/me")
@login_required
def update_me():
    """Kullanıcının kendi adını değiştirmesi. Diğer alanlar yok sayılır."""
    rename_user(current_user, get_json_object().get("full_name"))
    return success_response({"user": user_data(current_user)}, "Bilgiler güncellendi.")


@auth_bp.post("/change-password")
@limiter.limit("10 per hour")
@login_required
def update_password():
    user = current_user._get_current_object()
    change_password(user, get_json_object())
    _start_session(user)  # bu oturum sürer, diğer cihazlardaki oturumlar kapanır
    return success_response(
        {"csrf_token": generate_csrf()}, "Parolanız değiştirildi."
    )
