# Faz 1 — Veri seti kararı ve erişim planı

**Durum:** Araştırma ve hazırlık tamamlandı; gerçek veri erişimi, sınıf seçimi ve envanter bekliyor. (23.12.2026)

## Karşılaştırma

| Kaynak | Sınıf | İşaretleyen kişi | Örnek | Koşul ve karar |
|---|---:|---:|---:|---|
| AUTSL (orijinal) | 226 | 43 | 38.336 | Akademik/araştırma kullanımına sınırlı; ticari kullanım yok. |
| AUTSL (ChaLearn 2021) | 226 | 43 | 36.302 | Resmi 31/6/6 kişi ayrımı, kayıt/şartlar ve arşiv anahtarı; birinci tercih. |
| TurkSign446 | 446 | 10 | 44.600 | MediaPipe Holistic 1662 özellik/kare. Zenodo kaydı var; tam lisans ve erişim teyidi bekliyor. |
| BosphorusSign22k | 744 | 6 | 22.542 | Araştırma için yazarlara EULA sunulması gerekiyor; alternatif. |

## Seçim gerekçesi

AUTSL ChaLearn RGB sürümü raporla uyumlu ve kişi bağımsız değerlendirme için uygun. Orijinal sürüm ile yarışma alt kümesinin örnek sayıları farklıdır. RGB videolar yeterli; Kinect'e ihtiyaç yok. Resmi sınıf karşılıkları ve kişi bazlı ayrım korunur. Veri erişimi sağlanmazsa TurkSign446 lisansı, dosya yapısı ve kişi etiketleri doğrulanarak alternatif olarak değerlendirilir; aynı işleme hattı olduğu varsayılmaz.

## Kullanım sınırı

- Kaynak: [Ankara Üniversitesi](https://cvml.ankara.edu.tr/datasets/), [ChaLearn veri sayfası](https://chalearnlap.cvc.uab.cat/dataset/40/description/).
- [Sınıf karşılıkları](https://chalearnlap.cvc.uab.cat/dataset/40/data/70/description/) ve indirme alanı kayıt/giriş isteyebilir. Şartlar ve erişim işlemleri sağlayıcı üzerinden tamamlanır; bu proje erişim kısıtlarını atlamaz.
- Eğitim/araştırma amaçlı kullanım koşulları belirlenmiş olsa da dosya erişim izni henüz alınmamıştır. Ham veri, kişilerin videoları, türetilmiş koordinatlar ve model ağırlıkları dağıtılmaz; halka açık demo ve model paylaşımı ayrıca lisans ve kurum izni yönünden değerlendirilir.
- Gönüllü veri toplanması gerekiyorsa kurumsal izin ve uygun bilgilendirme/izin sağlanmadan veri toplanmaz.
- Gerekirse veriyi özel yerel dizinde işleyin. Google Drive/Colab kullanımı ancak koşullar izin veriyorsa.
- GitHub'a yalnızca kaynak kod ve kişisel veri içermeyen dokümanlar eklenir.

## 15 aday ifade (kesinleşmedi)

Merhaba, teşekkürler, evet, hayır, su, yemek, yardım, günaydın, iyi, kötü, tamam, anlamadım, lütfen, bekle, hoşça kal.

Her aday resmi Türkçe etiket listesiyle ve mümkünse TİD eğitmeniyle karşılaştırılır. Bulunmayan kelimeler için resmi listeden uygun günlük alternatif seçilir. İlk 15 sınıfın tümünde her üç split'te örnek olmalıdır. Test verisi model/eşik seçiminde kullanılmaz. Veri dengesizliği ölçülür; gerekirse yalnızca train üzerinde dengeleme yapılır. Gerçek sayım yapılmadan hiçbir sınıf sayısı veya başarı sonucu yayımlanmaz.

## Çalıştırma

[Colab notebook](../notebooks/01_Dataset_Inventory.ipynb) adımları takip edilir. Yerel ortamda da standart Python ile:

```cmd
python ai/scripts/prepare_autsl.py --root data/raw/AUTSL --confirm-use-terms
```

Onaylanmış 15 gerçek sınıf ID'siyle yeniden çalıştırırken `--class-ids` ve `--out data/processed/autsl15` seçeneklerini ekleyin. Dosya düzeni notebook'ta açıklanmıştır. Kişi çakışması, eksik sınıf veya seçilen RGB dosyaları bulunamazsa işlem hata verir. Çıktılar özel kalır, mevcut manifest üzerine yazılmaz.

## Kaynaklar
- Sincan, O. M. & Keles, H. Y. (2020). AUTSL: A Large Scale Multi-modal Turkish Sign Language Dataset and Baseline Methods. IEEE Access 8, 181340–181355. https://arxiv.org/abs/2008.00932
- ChaLearn. 2021 Signer Independent Isolated SLR Dataset. https://chalearnlap.cvc.uab.cat/dataset/40/description/
- TurkSign446. Zenodo, V1 (2025). https://zenodo.org/records/17267294
- Özdemir ve diğerleri (2020). BosphorusSign22k. https://ogulcanozdemir.github.io/bosphorussign22k/

## Kontrol listesi
- [x] Kaynaklar karşılaştırıldı; birincil aday seçildi.
- [x] Veri envanteri ve kurgusal testlerle doğrulanan kod hazırlandı.
- [ ] Veri erişimi/şartları onaylandı.
- [ ] Resmi dosyalar indirildi.
- [ ] 15 sınıf kesinleşti.
- [ ] Gerçek veri envanteri başarılı.

Faz 2'ye geçiş koşulu: yukarıdaki bekleyen maddeler tamamlanmalı. %85 doğruluk, 0,80 Macro F1 ve 500 ms gecikme ölçülmemiş proje hedefleridir.
