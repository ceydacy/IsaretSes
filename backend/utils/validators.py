"""Kullanıcıdan gelen verilerin sunucu tarafında doğrulanması."""
import re
from datetime import datetime, timedelta, timezone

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


def validate_email(value):
    """(temiz e-posta, hata) döndürür."""
    email = normalize_email(value)
    if len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
        return email, "Geçerli bir e-posta adresi girin."
    return email, None


def validate_registration(data):
    """Temizlenmiş kayıt alanlarını döndürür.

    Yalnızca beklenen alanlar okunur; istekteki "role" gibi alanlar yok sayılır.
    """
    errors = {}

    full_name, name_error = validate_full_name(data.get("full_name"))
    if name_error:
        errors["full_name"] = name_error

    email, email_error = validate_email(data.get("email"))
    if email_error:
        errors["email"] = email_error

    password = data.get("password")
    password_error = validate_new_password(password)
    if password_error:
        errors["password"] = password_error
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


# --- Alan kuralları ---------------------------------------------------------
# Her kural, değeri temizleyip döndüren bir fonksiyondur; geçersizse ValueError
# fırlatır. validate_fields() bunları sözlüğe uygulayıp hataları birlikte bildirir.

TURKEY = timezone(timedelta(hours=3))


def text_field(max_length, required=True):
    def check(value):
        if value is None or (isinstance(value, str) and not value.strip()):
            if required:
                raise ValueError("Bu alan zorunludur.")
            return None
        if not isinstance(value, str):
            raise ValueError("Bu alan metin olmalıdır.")
        value = value.strip()
        if len(value) > max_length:
            raise ValueError(f"En fazla {max_length} karakter olabilir.")
        return value

    return check


def url_field(max_length=500):
    text = text_field(max_length, required=False)

    def check(value):
        value = text(value)
        # javascript: gibi tehlikeli adresler kabul edilmez.
        if value and not re.match(r"(https?://[^\s/]|/static/)\S*$", value):
            raise ValueError("Adres http://, https:// veya /static/ ile başlamalıdır.")
        return value

    return check


def choice_field(*choices, default=None):
    def check(value):
        if value is None and default is not None:
            return default
        if not isinstance(value, str) or value not in choices:
            raise ValueError("Geçerli değerler: " + ", ".join(choices))
        return value

    return check


def boolean_field(default=None):
    def check(value):
        if value is None and default is not None:
            return default
        if not isinstance(value, bool):
            raise ValueError("Bu alan true veya false olmalıdır.")
        return value

    return check


def integer_field(minimum, maximum, required=True):
    def check(value):
        if value is None and not required:
            return None
        # bool, Python'da int sayıldığı için ayrıca elenir.
        if type(value) is not int or not minimum <= value <= maximum:
            raise ValueError(f"{minimum}-{maximum} arasında bir tam sayı olmalıdır.")
        return value

    return check


def datetime_field():
    """ISO 8601 tarih. Saat dilimi yoksa Türkiye saati sayılır, UTC'ye çevrilir."""

    def check(value):
        try:
            parsed = datetime.fromisoformat(value)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=TURKEY)
            parsed = parsed.astimezone(timezone.utc)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("Geçerli bir tarih girin (ör. 2027-01-15T14:00).") from None
        if not 2000 <= parsed.year <= 2100:
            raise ValueError("Tarih 2000-2100 yılları arasında olmalıdır.")
        return parsed.replace(tzinfo=None, microsecond=0)

    return check


def validate_fields(data, rules):
    """Yalnızca rules içindeki alanları okur; diğer alanlar yok sayılır."""
    cleaned, errors = {}, {}
    for name, rule in rules.items():
        try:
            cleaned[name] = rule(data.get(name))
        except ValueError as error:
            errors[name] = str(error)
    if errors:
        raise ValidationError(errors)
    return cleaned


def validate_new_password(password):
    """Hata mesajını veya None döndürür."""
    if not isinstance(password, str) or not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        return f"Parola {PASSWORD_MIN}-{PASSWORD_MAX} karakter olmalıdır."
    if not password.strip():
        return "Parola yalnızca boşluklardan oluşamaz."
    return None


def validate_full_name(value):
    """(temiz ad, hata mesajı) döndürür."""
    name = " ".join(value.split()) if isinstance(value, str) else ""
    if not 2 <= len(name) <= 100:
        return name, "Ad soyad 2-100 karakter olmalıdır."
    if not name.isprintable() or re.search(r"[<>]", name):
        return name, "Ad soyad geçersiz karakter içeriyor."
    return name, None
