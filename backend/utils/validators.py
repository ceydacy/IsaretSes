"""Kullanıcıdan gelen verilerin sunucu tarafında doğrulanması."""
import re

from flask import request

from backend.utils.exceptions import ApiError, ValidationError

PASSWORD_MIN = 8
PASSWORD_MAX = 128  # çok uzun parolayla hash işlemini yavaşlatmayı önler

EMAIL_PATTERN = re.compile(
    r"[a-z0-9_%+-]+(\.[a-z0-9_%+-]+)*@([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}"
)


def get_json_object():
    """İstek gövdesini sözlük olarak döndürür."""
    data = request.get_json()
    if not isinstance(data, dict):
        raise ApiError("İstek bir JSON nesnesi olmalıdır.", "VALIDATION_ERROR", 400)
    return data


def normalize_email(value):
    return value.strip().lower() if isinstance(value, str) else ""


def validate_registration(data):
    """Temizlenmiş kayıt alanlarını döndürür.

    Yalnızca beklenen alanlar okunur; istekteki "role" gibi alanlar yok sayılır.
    """
    errors = {}

    full_name = data.get("full_name")
    full_name = " ".join(full_name.split()) if isinstance(full_name, str) else ""
    if not 2 <= len(full_name) <= 100:
        errors["full_name"] = "Ad soyad 2-100 karakter olmalıdır."
    elif not full_name.isprintable() or re.search(r"[<>]", full_name):
        errors["full_name"] = "Ad soyad geçersiz karakter içeriyor."

    email = normalize_email(data.get("email"))
    if len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
        errors["email"] = "Geçerli bir e-posta adresi girin."

    password = data.get("password")
    if not isinstance(password, str) or not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        errors["password"] = (
            f"Parola {PASSWORD_MIN}-{PASSWORD_MAX} karakter olmalıdır."
        )
    elif not password.strip():
        errors["password"] = "Parola yalnızca boşluklardan oluşamaz."
    elif "password_confirm" in data and data["password_confirm"] != password:
        errors["password_confirm"] = "Parolalar eşleşmiyor."

    if errors:
        raise ValidationError(errors)
    return {"full_name": full_name, "email": email, "password": password}


def validate_login(data):
    email = normalize_email(data.get("email"))
    password = data.get("password")
    errors = {}
    if not email:
        errors["email"] = "E-posta zorunludur."
    if not isinstance(password, str) or not password:
        errors["password"] = "Parola zorunludur."
    if errors:
        raise ValidationError(errors)
    return email, password
