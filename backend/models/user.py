import hashlib

from flask_login import UserMixin
from sqlalchemy import Enum, String, true
from sqlalchemy.orm import validates
from werkzeug.security import check_password_hash, generate_password_hash

from backend.extensions import db, login_manager
from backend.models.base import (
    TABLE_OPTIONS,
    created_at_column,
    primary_key,
    updated_at_column,
)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = TABLE_OPTIONS

    id = primary_key()
    full_name = db.Column(String(100), nullable=False)
    # Türkçe sıralamada I ve i farklı harftir; e-posta için genel kural kullanılır.
    email = db.Column(
        String(254, collation="utf8mb4_unicode_ci"), nullable=False, unique=True
    )
    password_hash = db.Column(String(255), nullable=False)
    role = db.Column(
        Enum("user", "admin", name="user_role"), nullable=False, server_default="user"
    )
    is_active = db.Column(db.Boolean, nullable=False, server_default=true())
    created_at = created_at_column()
    updated_at = updated_at_column()

    # passive_deletes: silme kuralını Python değil, MySQL yabancı anahtarı uygular.
    lessons = db.relationship("Lesson", back_populates="creator", passive_deletes="all")
    events = db.relationship("Event", back_populates="creator", passive_deletes="all")
    attempts = db.relationship(
        "Attempt", back_populates="user", cascade="all, delete", passive_deletes=True
    )
    feedback = db.relationship("Feedback", back_populates="user", passive_deletes=True)

    @validates("email")
    def _normalize_email(self, _key, value):
        return value.strip().lower()

    @property
    def is_admin(self):
        return self.role == "admin"

    def get_id(self):
        """Oturum çerezine yazılan kimlik.

        Parola özetinden bir parça içerir: parola değişince eski oturumlar kapanır.
        """
        fingerprint = hashlib.sha256(self.password_hash.encode()).hexdigest()[:16]
        return f"{self.id}:{fingerprint}"

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.id}>"  # loglara e-posta yazılmaz


@login_manager.user_loader
def load_user(session_id):
    user_id = session_id.partition(":")[0]
    user = db.session.get(User, int(user_id)) if user_id.isdigit() else None
    # Pasife alınan veya parolası değişen hesabın açık oturumu geçersizdir.
    if user and user.is_active and user.get_id() == session_id:
        return user
    return None
