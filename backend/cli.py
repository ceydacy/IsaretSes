"""Terminalden çalıştırılan yönetim komutları (flask <komut>)."""
import json
import secrets
from datetime import datetime, timedelta, timezone

import click
from flask import current_app
from sqlalchemy import select

from backend.config import BASE_DIR
from backend.extensions import db
from backend.models import Event, Lesson, Question, Sign, User
from backend.services.auth_service import create_user
from backend.services.backup_service import (
    BACKUP_DIR,
    BackupError,
    create_backup,
    restore_backup,
)
from backend.utils.exceptions import ApiError, ValidationError
from backend.utils.validators import validate_registration

SEED_FILE = BASE_DIR / "database" / "seed_data.json"
SEED_EMAIL = "demo-icerik@example.invalid"


def _demo_owner():
    """Demo içeriklerin sahibi. Pasiftir ve parolası bilinmez; giriş yapamaz."""
    owner = db.session.scalar(select(User).filter_by(email=SEED_EMAIL))
    if owner is None:
        owner = User(full_name="Demo İçerik", email=SEED_EMAIL, is_active=False)
        owner.set_password(secrets.token_urlsafe(32))
        db.session.add(owner)
        db.session.flush()
    return owner


def seed_demo_data():
    """Eksik demo kayıtlarını ekler.

    Mevcut kayıtlarda yalnızca boş olan model etiketini tamamlar.
    """
    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    owner = _demo_owner()
    added = 0

    signs = {}
    for item in data["signs"]:
        sign = db.session.scalar(
            select(Sign).filter_by(word=item["word"], category=item["category"])
        )
        if sign is None:
            sign = Sign(**item)
            db.session.add(sign)
            added += 1
        elif item.get("model_label") and sign.model_label is None:
            sign.model_label = item["model_label"]
            sign.is_recognizable = True
            added += 1
        signs[item["word"]] = sign

    for item in data["lessons"]:
        questions = item.pop("questions")
        if db.session.scalar(select(Lesson).filter_by(title=item["title"])):
            continue
        lesson = Lesson(**item, creator=owner)
        for question in questions:
            word = question.pop("sign", None)
            lesson.questions.append(Question(**question, sign=signs.get(word)))
        db.session.add(lesson)
        added += 1 + len(questions)

    for item in data["events"]:
        days = item.pop("days_from_now")
        if db.session.scalar(select(Event).filter_by(title=item["title"])):
            continue
        date = datetime.now(timezone.utc).replace(
            tzinfo=None, hour=11, minute=0, second=0, microsecond=0
        ) + timedelta(days=days)
        db.session.add(Event(**item, event_date=date, creator=owner))
        added += 1

    db.session.commit()
    return added


def register_commands(app):
    @app.cli.command("create-admin")
    @click.option("--name", prompt="Ad soyad")
    @click.option("--email", prompt="E-posta")
    @click.password_option(prompt="Parola", confirmation_prompt="Parola tekrar")
    def create_admin(name, email, password):
        """Yönetici hesabı oluşturur. Parola ekranda görünmez."""
        try:
            fields = validate_registration(
                {"full_name": name, "email": email, "password": password}
            )
            create_user(**fields, role="admin")
        except ValidationError as error:
            raise click.ClickException(" ".join(error.data["fields"].values()))
        except ApiError as error:
            raise click.ClickException(error.message)
        click.echo("Yönetici hesabı oluşturuldu.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Demo verilerini ekler (tekrar çalıştırılabilir)."""
        if current_app.config["ENV_NAME"] == "production":
            raise click.ClickException("Demo verisi yayın ortamına eklenemez.")
        click.echo(
            f"Demo verisi hazır. Eklenen veya tamamlanan kayıt: {seed_demo_data()}"
        )

    @app.cli.command("backup-db")
    @click.option(
        "--folder", default=str(BACKUP_DIR), show_default=True,
        type=click.Path(file_okay=False), help="Yedeğin yazılacağı klasör.",
    )
    def backup_db(folder):
        """Veritabanının yedeğini alır. Dosya kişisel veri içerir!"""
        try:
            path = create_backup(folder)
        except BackupError as error:
            raise click.ClickException(str(error))
        click.echo(f"Yedek alındı: {path}")
        click.echo("Bu dosya kişisel veri içerir. GitHub'a yüklemeyin, paylaşmayın.")

    @app.cli.command("restore-db")
    @click.argument("file", type=click.Path(exists=True, dir_okay=False))
    def restore_db(file):
        """Veritabanını yedekteki hâline döndürür. Yalnızca kendi yedeğinizi kullanın."""
        name = db.engine.url.database
        click.echo(f"{name} içindeki veriler silinip yedektekiler yazılacak.")
        if click.prompt("Onaylamak için veritabanının adını yazın") != name:
            raise click.ClickException("Ad eşleşmedi, hiçbir şey değiştirilmedi.")
        try:
            safety_copy = restore_backup(file)
        except BackupError as error:
            raise click.ClickException(str(error))
        click.echo(f"Geri yükleme tamamlandı. Önceki hâlin yedeği: {safety_copy}")
