-- İşaretSes: veritabanlarını ve uygulama kullanıcısını oluşturur.
-- MySQL Workbench'te root bağlantısıyla BİR KEZ çalıştırılır.
-- Önce CHANGE_ME yerine kendi parolanızı yazın ve aynı parolayı .env dosyasına ekleyin.
-- Parolayı yazdıktan sonra bu dosyayı KAYDETMEYİN / commit'lemeyin.

CREATE DATABASE IF NOT EXISTS isaretses_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_tr_0900_ai_ci;

-- Otomatik testlerin kullandığı ayrı veritabanı
CREATE DATABASE IF NOT EXISTS isaretses_test
  CHARACTER SET utf8mb4 COLLATE utf8mb4_tr_0900_ai_ci;

-- Uygulama root hesabıyla çalışmaz; yalnızca bu iki veritabanına erişir.
CREATE USER IF NOT EXISTS 'isaretses_app'@'localhost' IDENTIFIED BY 'CHANGE_ME';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES
  ON isaretses_db.* TO 'isaretses_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES
  ON isaretses_test.* TO 'isaretses_app'@'localhost';
