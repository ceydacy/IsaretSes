# İşaretSes - Veritabanı

| Dosya | Görevi |
|---|---|
| `create_database.sql` | Veritabanlarını ve uygulama kullanıcısını oluşturur |
| `schema.sql` | Yedi tablonun açıklamalı SQL şeması |
| `seed_data.json` | `flask seed-demo` komutunun eklediği demo verileri |
| `er_diagram.drawio` | ER diyagramı (https://app.diagrams.net ile açılır) |

Tablo ayrıntıları ve tasarım kararları: [docs/database.md](../docs/database.md)

## İlk kurulum

1. MySQL Workbench'i açın ve root kullanıcısıyla yerel sunucuya bağlanın.
2. **File > Open SQL Script** ile `create_database.sql` dosyasını açın.
3. `CHANGE_ME` yerine kendi parolanızı yazın, şimşek simgesine basın.
   Dosyayı parolayla birlikte kaydetmeyin.
4. Aynı parolayı `.env` dosyasındaki `DB_PASSWORD` alanına yazın.
5. Proje klasöründe `flask db upgrade` ve `flask seed-demo` çalıştırın.

## Yedekleme

Yedek almak (dosya `backups/` klasörüne yazılır):

```cmd
flask backup-db
```

Geri yüklemek:

```cmd
flask restore-db backups\DOSYA_ADI.sql
```

- Yedek, kullanıcıların ad ve e-postalarını içerir. `backups/` klasörü GitHub'a
  yüklenmez; dosyayı kimseyle paylaşmayın.
- Geri yükleme mevcut verileri siler. Komut onay ister ve önce mevcut hâlin yedeğini alır.
- Yalnızca kendi aldığınız yedeği yükleyin; başkasının SQL dosyası zararlı komut içerebilir.
- `mysqldump bulunamadı` hatası çıkarsa `.env` dosyasındaki `MYSQL_BIN_DIR` alanına
  MySQL'in `bin` klasörünü yazın.

Asıl veritabanına dokunmadan denemek için yedeği test veritabanına yükleyin:

```cmd
set DB_NAME=isaretses_test
flask restore-db backups\DOSYA_ADI.sql
set DB_NAME=
```

## Şema nasıl değiştirilir?

Tabloların tek kaynağı `migrations/` klasörüdür:

```cmd
flask db migrate -m "degisiklik aciklamasi"
flask db upgrade
```

Oluşan migration dosyasını çalıştırmadan önce okuyun. Ardından `schema.sql`
dosyasını da güncelleyin; `test_schema_sql_matches_migrations` testi ikisi
arasındaki farkı yakalar.

`schema.sql` belge ve ders teslimi içindir. Tabloları Workbench'te bu dosyayla
oluşturduysanız `flask db upgrade` yerine bir kez `flask db stamp head` çalıştırın.
İkisini birlikte kullanmayın.
