"""Kayıt ve giriş kuralları. HTTP ve oturum ayrıntıları routes/auth.py'dedir."""
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from backend.extensions import db
from backend.models import User
from backend.utils.exceptions import ApiError, ValidationError
from backend.utils.validators import (
    PASSWORD_MAX,
    validate_full_name,
    validate_new_password,
)


@lru_cache(maxsize=1)
def _dummy_hash():
    return generate_password_hash("kayitsiz-kullanici")


def find_user(email):
    return db.session.scalar(select(User).filter_by(email=email))


def create_user(full_name, email, password, role="user"):
    """Kullanıcı oluşturur. role yalnızca CLI komutundan verilir, istekten değil."""
    user = User(full_name=full_name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        # Benzersizliği MySQL garanti eder; aynı anda gelen iki kayıt da yakalanır.
        db.session.rollback()
        raise ApiError(
            "Bu e-posta adresi zaten kayıtlı.", "EMAIL_ALREADY_EXISTS", 409
        ) from None
    return user


def authenticate(email, password):
    """Bilgiler doğruysa kullanıcıyı döndürür."""
    user = find_user(email)
    # Kullanıcı yoksa da hash hesaplanır. Böylece yanıt süresinden bir e-postanın
    # kayıtlı olup olmadığı anlaşılmaz.
    password_hash = user.password_hash if user else _dummy_hash()
    valid = len(password) <= PASSWORD_MAX and check_password_hash(
        password_hash, password
    )
    if user is None or not valid:
        raise ApiError("E-posta veya parola hatalı.", "INVALID_CREDENTIALS", 401)
    if not user.is_active:
        # Yalnızca doğru parolayı bilen kişi hesabın pasif olduğunu öğrenir.
        raise ApiError("Hesabınız pasif durumda.", "ACCOUNT_DISABLED", 403)
    return user


def rename_user(user, full_name):
    full_name, error = validate_full_name(full_name)
    if error:
        raise ValidationError({"full_name": error})
    user.full_name = full_name
    db.session.commit()


def change_password(user, data):
    current = data.get("current_password")
    if (
        not isinstance(current, str)
        or len(current) > PASSWORD_MAX
        or not user.check_password(current)
    ):
        raise ValidationError({"current_password": "Mevcut parola hatalı."})
    error = validate_new_password(data.get("new_password"))
    if error:
        raise ValidationError({"new_password": error})
    user.set_password(data["new_password"])
    db.session.commit()
