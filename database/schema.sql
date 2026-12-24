-- İşaretSes veritabanı şeması (MySQL 8.4)
--
-- Bu dosya belge ve ders teslimi içindir. Uygulama tabloları "flask db upgrade"
-- ile oluşturur; ikisinin aynı olduğunu tests/test_database.py doğrular.
-- Workbench'te çalıştırmadan önce create_database.sql çalıştırılmış olmalıdır.

USE isaretses_db;

-- 1. Kullanıcılar. Parola açık metin olarak değil, hash olarak saklanır.
CREATE TABLE users (
  id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  full_name     VARCHAR(100) NOT NULL,
  email         VARCHAR(254) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role          ENUM('user','admin') NOT NULL DEFAULT 'user',
  is_active     BOOLEAN NOT NULL DEFAULT TRUE,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_tr_0900_ai_ci;

-- 2. Türk İşaret Dili sözlüğü.
--    model_label: yapay zekâ modelinin sınıf etiketi; tanınmayan kelimede NULL.
CREATE TABLE signs (
  id              INT UNSIGNED NOT NULL AUTO_INCREMENT,
  word            VARCHAR(100) NOT NULL,
  category        VARCHAR(100) NOT NULL,
  description     TEXT,
  media_url       VARCHAR(500),
  model_label     VARCHAR(100),
  is_recognizable BOOLEAN NOT NULL DEFAULT FALSE,
  source_url      VARCHAR(500),
  license_info    VARCHAR(255),
  is_active       BOOLEAN NOT NULL DEFAULT TRUE,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_signs_model_label (model_label),
  UNIQUE KEY uq_signs_word_category (word, category),
  KEY ix_signs_category (category),
  -- Tanınabilir kelimenin mutlaka bir model etiketi olmalıdır.
  CONSTRAINT ck_signs_recognizable_has_label
    CHECK (is_recognizable = 0 OR model_label IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_tr_0900_ai_ci;

-- 3. Eğitim içerikleri. Yeni içerik taslak olarak başlar.
CREATE TABLE lessons (
  id           INT UNSIGNED NOT NULL AUTO_INCREMENT,
  title        VARCHAR(150) NOT NULL,
  description  TEXT,
  content      TEXT NOT NULL,
  difficulty   ENUM('beginner','intermediate','advanced') NOT NULL DEFAULT 'beginner',
  media_url    VARCHAR(500),
  created_by   INT UNSIGNED NOT NULL,
  is_published BOOLEAN NOT NULL DEFAULT FALSE,
  created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY ix_lessons_created_by (created_by),
  KEY ix_lessons_is_published (is_published),
  CONSTRAINT fk_lessons_created_by_users
    FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_tr_0900_ai_ci;

-- 4. Mini test soruları. Ders silinirse soruları da silinir.
CREATE TABLE questions (
  id             INT UNSIGNED NOT NULL AUTO_INCREMENT,
  lesson_id      INT UNSIGNED NOT NULL,
  sign_id        INT UNSIGNED,
  question_text  TEXT NOT NULL,
  option_a       VARCHAR(255) NOT NULL,
  option_b       VARCHAR(255) NOT NULL,
  option_c       VARCHAR(255) NOT NULL,
  option_d       VARCHAR(255) NOT NULL,
  correct_option ENUM('A','B','C','D') NOT NULL,
  explanation    TEXT,
  created_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY ix_questions_lesson_id (lesson_id),
  KEY ix_questions_sign_id (sign_id),
  CONSTRAINT fk_questions_lesson_id_lessons
    FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE CASCADE,
  CONSTRAINT fk_questions_sign_id_signs
    FOREIGN KEY (sign_id) REFERENCES signs (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_tr_0900_ai_ci;

-- 5. Kullanıcı test sonuçları. Puanı backend hesaplar.
CREATE TABLE attempts (
  id              INT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id         INT UNSIGNED NOT NULL,
  lesson_id       INT UNSIGNED NOT NULL,
  total_questions SMALLINT UNSIGNED NOT NULL,
  correct_answers SMALLINT UNSIGNED NOT NULL,
  score           DECIMAL(5,2) NOT NULL,
  completed_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY ix_attempts_lesson_id (lesson_id),
  KEY ix_attempts_user_id_completed_at (user_id, completed_at),
  CONSTRAINT fk_attempts_lesson_id_lessons
    FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE RESTRICT,
  CONSTRAINT fk_attempts_user_id_users
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT ck_attempts_correct_in_range CHECK (correct_answers <= total_questions),
  CONSTRAINT ck_attempts_score_range CHECK (score BETWEEN 0 AND 100),
  CONSTRAINT ck_attempts_total_positive CHECK (total_questions > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_tr_0900_ai_ci;

-- 6. Gönüllülük etkinlikleri. Yeni etkinlik "planned" olarak başlar.
CREATE TABLE events (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  title       VARCHAR(150) NOT NULL,
  description TEXT,
  location    VARCHAR(255),
  event_date  DATETIME NOT NULL,
  status      ENUM('planned','completed','cancelled') NOT NULL DEFAULT 'planned',
  created_by  INT UNSIGNED NOT NULL,
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY ix_events_created_by (created_by),
  KEY ix_events_event_date (event_date),
  CONSTRAINT fk_events_created_by_users
    FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_tr_0900_ai_ci;

-- 7. Geri bildirimler. user_id NULL ise geri bildirim anonimdir.
CREATE TABLE feedback (
  id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id    INT UNSIGNED,
  rating     TINYINT UNSIGNED NOT NULL,
  comment    TEXT,
  status     ENUM('pending','reviewed') NOT NULL DEFAULT 'pending',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY ix_feedback_status (status),
  KEY ix_feedback_user_id (user_id),
  CONSTRAINT fk_feedback_user_id_users
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL,
  CONSTRAINT ck_feedback_rating_range CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_tr_0900_ai_ci;
