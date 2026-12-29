# İşaretSes — kısa süreli, sınırlı akademik cihaz testi

Bu yöntem GitHub Codespaces'in **geliştirme/test ortamını** kullanır. Kalıcı barındırma, üretim, herkese açık hizmet veya 7/24 çalışan bir uygulama değildir. Yalnızca ekip ve öğretim elemanıyla kısa süreli, planlı kabul testi içindir. 15 sınıflı V2 korunur; ana dal, yerel Windows ortamı ve kullanıcı veritabanı değiştirilmez. Model ve veri kullanım koşullarının harici akademik test için doğrulandığı ekip tarafından bildirilmiştir; koşullar değişirse yayın yapılmaz.

## 1. Codespace oluşturma (hesap sahibi)

- GitHub'da [feature/phase7-private-pwa dalı](https://github.com/ceydacy/IsaretSes/tree/feature/phase7-private-pwa) seçilir.
- Önce mevcut ücretsiz kullanım kotası kontrol edilir. Ücretli kullanım, ödeme yöntemi veya ek hizmet alınması gerekmez. Kota yeterli değilse durulur. Küçük (2 çekirdekli) geliştirme makinesi tercih edilir.
- Code > Codespaces > Create codespace on feature/phase7-private-pwa. Bu işlem kota tüketir. Varsayılan geliştirme ortamı açılır.
- Codespace terminalinde `docker compose version` çalıştırılır. Docker/Compose erişimi veya kaynaklar yetersizse durulur; varsayılan ortamın Linux sürümü ve paket uyumluluğu ayrıca kontrol edilir.
- PORTS panelinde tüm portlar **Private** tutulur. 3306 ve başka yönetim portları paylaşılmaz.

## 2. Yalnız yetkili V2 paketini özel çalışma alanına yükleme

Terminal:

```bash
mkdir -p deploy/private
chmod 700 deploy/private
git check-ignore deploy/private/results_v2_20261225_161807_paket.zip
```

Explorer'da `deploy/private` üzerine sağ tıklayıp Upload ile kendi bilgisayarınızdaki `results_v2_20261225_161807_paket.zip` dosyasını seçin. Model ham veri seti değildir; yine de ağırlıklar kamuya açık depoya konmaz. Gösterilen yol tam olarak `deploy/private/results_v2_20261225_161807_paket.zip` olmalı. Model, gizli ayar ve veritabanı hiçbir commit'e eklenmez. Gerçek katılımcı verisi, yerel .env veya yedek aktarılmaz.

## 3. Hazırlama ve doğrulama

```bash
python3 deploy/codespaces_demo.py start --approved
```

Betik yalnız Codespaces ortamında çalışır; ZIP SHA-256 doğrulanır. Birbirinden bağımsız rastgele güçlü değerleri `deploy/.env.academic` (0600, git dışı) içinde üretir. Ayrı Docker MySQL veritabanı, migration, örnek ders içeriği ve gerçek V2 modelini kullanan Gunicorn web uygulamasını başlatır. İlk imaj indirme/kurulum süresi ve sürüm uyumu garanti edilmez.

Yerel proxy simülasyonu gerçek Flask/MySQL durumu, 15 sınıf, PWA dosyaları, HTTP reddi, eksik/yanlış parola ve korunan statik/API rotalarını denetler. Kontrol başarısız olursa uygulama durdurulur; port açılmaz. Model veya dependency hatasında PIN/sürüm rastgele değiştirilmez, hata ekiple incelenir.

```bash
python3 deploy/codespaces_demo.py credentials
```

Bu çıktıyı **sohbete, ekran görüntüsüne, GitHub'a veya rapora yapıştırmayın.** Sadece hesap sahibinin kendi terminalinde gösterilir; öğretim elemanı ve ekip üyelerine özel kanaldan iletilir. Bu dış erişim parolası, uygulama içi üyelik/yönetici parolası değildir.

## 4. Gerçek HTTPS ve PWA kabulü — önce Private

1. PORTS > 8000 görünürlüğü Private. Gerekirse Add Port > 8000. GitHub'ın verdiği gerçek HTTPS bağlantısını açın. Standart dış bağlantı GitHub tarafından TLS ile korunur, iç uygulama HTTP üzerinden tek güvenilir proxy varsayar.
2. GitHub oturumu sonrası uygulamanın ayrı Basic Auth parola istemi görünmelidir. Eksik/yanlış parola ile ana sayfa **açılmamalıdır**. Doğru parolayla ana sayfa, kullanıcı oturumu, model durumu, sözlük ve kamera açılabilmelidir. Uygulama 403 verirse HTTPS proxy başlıkları bu ortamda uyumsuz olabilir; korumayı kaldırmayın ve paylaşmayın.
3. Gerçek V2 modelle bir kamera denemesi, metin ve Türkçe seslendirmeyi kontrol edin. Farklı adı olan veya kapsam dışı hareketlere güvenli yanıt ihtiyacı devam eder.
4. Chrome/Edge (masaüstü), Chrome (Android), Safari (iOS) yükleme/ana ekrana ekleme davranışlarını ayrı ayrı doğrulayın. PWA tarayıcı ve işletim sistemine bağlıdır. Basic Auth bazı PWA kurulum akışlarını etkileyebilir; giriş ekranı veya yükleme çalışmazsa cihaz desteği doğrulanmamış sayılır.

## 5. Yalnız kısa süreli ekip kabul testi

Kota, izin ve önceki kontroller olumlu olduğunda zaten şifreyle korunan uygulamanın **yalnızca 8000 numaralı** portunu PORTS panelinden Public yapmak teknik olarak mümkün. GitHub Public port internetten erişilebilir; *uygulama* parola isteyerek erişimi sınırlar. Bu adım hiçbir betik tarafından otomatik yapılmaz. Gerçek dış bağlantıda gizli/incognito oturumdan parola olmadan 401, yanlış parola ile 401, doğru parola ile uygulama ve HTTPS kontrolü yapılmalıdır. HTTPS zorunluluğu ve proxy davranışı doğrulanamazsa hemen Private'a dönülür. GitHub/kurum erişim politikası izin vermiyorsa Public açılmaz. Üretim sunucusu olarak kullanılmaz. Test boyunca gerçek kimlik bilgisi, sağlık bilgisi veya katılımcı verisi girilmez.

Öğretim elemanı ve iki ekip üyesi için URL ve ayrı demo erişim parolası özel paylaşılır. PWA simgesi dış sunucuya bağımlıdır; internet veya Codespace kapalıysa tahmin çalışmaz. Tarayıcı, model ve veritabanının gerçek test sonuçları not alınır. Veritabanındaki örnek içerikler doğrulanmış TİD eğitimi/gerçek etkinlik olarak sunulmaz.

## 6. Test bitince

Port 8000'i Private'a alın, terminalde:

```bash
python3 deploy/codespaces_demo.py stop
```

GitHub Codespaces sayfasından ayrıca Stop yapın (tarayıcı sekmesini kapatmak yetmez). Depolama kotası da tüketilebilir. Kullanılmayacak Codespace'i silmeden önce yalnız gerekli, kişisel bilgi içermeyen test notlarını güvenli şekilde koruyun; modelin kendi bilgisayarınızda yedeği bulunmalıdır. Dış demo bağlantısı kapanır. Ana dalın ve Windows kurulumunun çalışması etkilenmez.

## Test kaydı ve kaynaklar

29.12.2026: Başlatma yardımcısı + erişim kapısı 8/8 çevrimdışı birim testi, 5/5 PWA önbellek testi; orijinal kullanıcı ZIP özeti doğrulandı. Bu ortamda Docker yürütme desteği bulunmadığından gerçek Linux build, Codespaces proxy, gerçek HTTPS, dış cihaz ve kamera testi yapılmadı. Canlı URL henüz yok.

- [Codespaces kullanım koşulları](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features)
- [Codespaces port yönlendirme](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace)
- [Codespaces kullanım kotası](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces)
- [Codespaces durdurma](https://docs.github.com/en/codespaces/developing-in-a-codespace/stopping-and-starting-a-codespace)
- [PWA ve dağıtım altyapısı](phase7_deployment_pwa.md)
