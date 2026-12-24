"""Servislerin fırlattığı, errors.py'nin JSON'a çevirdiği hatalar."""


class ApiError(Exception):
    def __init__(self, message, error_code, status, data=None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status = status
        self.data = data


class ValidationError(ApiError):
    """fields: {"alan_adi": "Kullanıcıya gösterilecek mesaj"}"""

    def __init__(self, fields):
        super().__init__(
            "Lütfen formdaki hataları düzeltin.",
            "VALIDATION_ERROR",
            400,
            data={"fields": fields},
        )
