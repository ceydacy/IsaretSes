"""Yedekten geri yüklemenin verileri eksiksiz döndürdüğünü doğrular."""
import pytest
from sqlalchemy import inspect, select, text

from backend.extensions import db
from backend.models import Sign
from backend.services.backup_service import (
    BackupError,
    create_backup,
    restore_backup,
)

WORD = "Çığ 'öğün' \\ \"şüphe\" 🤟"


def rows():
    db.session.rollback()
    return {
        table.name: [tuple(row) for row in db.session.execute(table.select())]
        for table in db.metadata.sorted_tables
    }


def test_backup_and_restore(session, lesson, tmp_path):
    session.add(Sign(word=WORD, category="genel", description="satır 1\nsatır 2"))
    session.commit()
    before = rows()
    backup = create_backup(tmp_path)

    session.execute(text("UPDATE users SET full_name = 'Bozuk'"))
    session.execute(text("DELETE FROM signs"))
    session.execute(text("DROP TABLE questions"))
    session.execute(text("CREATE TABLE sonradan_eklendi (id INT)"))
    session.commit()

    safety_copy = restore_backup(backup, tmp_path)

    assert rows() == before
    assert before["signs"][0][1] == WORD
    assert "sonradan_eklendi" not in inspect(db.engine).get_table_names()
    assert "Bozuk" in safety_copy.read_text(encoding="utf-8")


def test_incomplete_file_does_not_touch_the_database(session, lesson, tmp_path):
    before = rows()
    broken = tmp_path / "yarim.sql"
    broken.write_text("DROP TABLE `users`;\n", encoding="utf-8")
    with pytest.raises(BackupError, match="eksiksiz"):
        restore_backup(broken, tmp_path)
    assert rows() == before


def test_failed_restore_brings_back_the_old_data(session, lesson, tmp_path):
    before = rows()
    broken = tmp_path / "hatali.sql"
    broken.write_text("BU SQL DEGIL;\n-- Dump completed\n", encoding="utf-8")
    with pytest.raises(BackupError, match="geri getirildi"):
        restore_backup(broken, tmp_path)
    assert rows() == before


def test_failed_backup_leaves_no_file(session, tmp_path, monkeypatch):
    monkeypatch.setenv("MYSQL_BIN_DIR", str(tmp_path))
    monkeypatch.setattr("backend.services.backup_service.SEARCH_DIRS", ())
    with pytest.raises(BackupError, match="MYSQL_BIN_DIR"):
        create_backup(tmp_path / "yedek")
    assert not list((tmp_path / "yedek").iterdir())


def test_restore_command_needs_the_database_name(clean_app, tmp_path):
    with clean_app.app_context():
        backup = create_backup(tmp_path)
    runner = clean_app.test_cli_runner()
    result = runner.invoke(args=["restore-db", str(backup)], input="yanlis\n")
    assert result.exit_code == 1
    assert "hiçbir şey değiştirilmedi" in result.output
    with clean_app.app_context():
        assert db.session.scalars(select(Sign)).all() == []
