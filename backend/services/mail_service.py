"""E-posta gönderimi. Ayarlar .env dosyasındaki MAIL_* değişkenlerinden gelir."""
import smtplib
import ssl
from email.message import EmailMessage
from threading import Thread

import click
from flask import current_app

from backend.utils.exceptions import ApiError


def ensure_mail_available():
    """Yayın ortamında e-posta ayarlanmadıysa bunu herkese aynı şekilde bildirir."""
    if not current_app.config["MAIL"] and current_app.config["ENV_NAME"] == "production":
        current_app.logger.error("MAIL_HOST tanımlı değil; e-posta gönderilemiyor.")
        raise ApiError(
            "E-posta gönderimi şu anda kullanılamıyor.", "MAIL_UNAVAILABLE", 503
        )


def _deliver(settings, message):
    context = ssl.create_default_context()
    if settings["port"] == 465:
        server = smtplib.SMTP_SSL(
            settings["host"], settings["port"], timeout=15, context=context
        )
    else:
        server = smtplib.SMTP(settings["host"], settings["port"], timeout=15)
    with server:
        if settings["port"] != 465:
            server.starttls(context=context)  # parola şifresiz gönderilmez
        server.login(settings["username"], settings["password"])
        server.send_message(message)


def _deliver_safely(settings, message, logger):
    try:
        _deliver(settings, message)
    except Exception as error:
        # Alıcı adresi ve bağlantı loglara yazılmaz.
        logger.error("E-posta gönderilemedi: %s", type(error).__name__)


def send_mail(to, subject, body):
    """E-postayı arka planda gönderir.

    Beklenseydi, yanıt süresinden bir e-postanın kayıtlı olup olmadığı anlaşılırdı.
    """
    settings = current_app.config["MAIL"]
    if not settings:
        # Yerel geliştirme: gönderim yerine yalnızca terminale yazılır.
        click.echo(f"\n--- E-posta (gönderilmedi, MAIL_HOST boş) ---\n{subject}\n\n{body}\n---")
        return
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings["sender"]
    message["To"] = to
    message.set_content(body)
    Thread(
        target=_deliver_safely, args=(settings, message, current_app.logger), daemon=True
    ).start()
