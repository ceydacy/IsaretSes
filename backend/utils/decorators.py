"""Yetki kontrolleri."""
from functools import wraps

from flask import abort
from flask_login import current_user


def admin_required(view):
    """Yalnızca yöneticiler. Giriş yoksa 401, yönetici değilse 403 döner.

    Route tanımının ALTINA yazılır:

        @admin_bp.get("/api/admin/users")
        @admin_required
        def list_users(): ...
    """

    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            abort(401)
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)

    return wrapper
