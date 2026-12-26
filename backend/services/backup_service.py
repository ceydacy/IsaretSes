"""MySQL yedeği alma ve geri yükleme (mysqldump ve mysql programlarıyla)."""
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from sqlalchemy import inspect, text

from backend.config import BASE_DIR
from backend.extensions import db

BACKUP_DIR = BASE_DIR / "backups"  # .gitignore içindedir; kişisel veri içerir
SEARCH_DIRS = (
    ("C:/Program Files/MySQL", "MySQL Server */bin"),
    ("C:/xampp/mysql", "bin"),
)


class BackupError(RuntimeError):
    """Kullanıcıya gösterilebilecek yedekleme hatası."""


def _find_program(name):
    folder = os.getenv("MYSQL_BIN_DIR", "").strip()
    found = shutil.which(name, path=folder) if folder else shutil.which(name)
    if found:
        return found
    for root, pattern in SEARCH_DIRS:
        for candidate in sorted(Path(root).glob(f"{pattern}/{name}.exe"), reverse=True):
            return str(candidate)
    raise BackupError(
        f"{name} bulunamadı. MySQL'in bin klasörünü .env dosyasında "
        "MYSQL_BIN_DIR olarak yazın."
    )


def _run(program, *arguments, **options):
    url = db.engine.url
    command = [
        _find_program(program),
        f"--host={url.host}",
        f"--port={url.port}",
        f"--user={url.username}",
        "--default-character-set=utf8mb4",
        *arguments,
        url.database,
    ]
    # Parola komut satırında görünmesin diye ortam değişkeniyle verilir.
    environment = {**os.environ, "MYSQL_PWD": url.password}
    result = subprocess.run(command, env=environment, stderr=subprocess.PIPE, **options)
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise BackupError(f"{program} başarısız oldu: {message}")


def _is_complete(path):
    """mysqldump, yedeği eksiksiz yazdıysa son satıra bunu ekler."""
    with open(path, "rb") as file:
        file.seek(max(path.stat().st_size - 200, 0))
        return b"-- Dump completed" in file.read()


def create_backup(folder=None):
    folder = Path(folder or BACKUP_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    path = folder / f"{db.engine.url.database}_{stamp}.sql"
    try:
        _run(
            "mysqldump",
            "--single-transaction",  # site çalışırken tutarlı yedek alır
            # Uygulama kullanıcısında bulunmayan ek yetkileri gerektirmesin:
            "--no-tablespaces",
            "--skip-add-locks",
            f"--result-file={path}",
        )
        if not _is_complete(path):
            raise BackupError("Yedek dosyası eksik yazıldı.")
    except BackupError:
        path.unlink(missing_ok=True)  # yarım dosya yedek sanılmasın
        raise
    return path


def _load(path):
    """Bütün tabloları silip dosyadaki tabloları ve kayıtları yükler."""
    db.session.remove()
    with db.engine.begin() as connection:
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in inspect(connection).get_table_names():
            connection.execute(text(f"DROP TABLE `{table}`"))
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    with open(path, "rb") as file:
        _run("mysql", stdin=file, stdout=subprocess.DEVNULL)


def restore_backup(path, safety_folder=None):
    """Veritabanını yedekteki hâline döndürür; önce mevcut hâlini yedekler."""
    path = Path(path)
    if not _is_complete(path):
        raise BackupError("Dosya eksiksiz bir mysqldump yedeği değil.")
    safety_copy = create_backup(safety_folder)
    try:
        _load(path)
    except BackupError as error:
        _load(safety_copy)
        raise BackupError(f"{error}\nÖnceki veriler geri getirildi.") from None
    return safety_copy
