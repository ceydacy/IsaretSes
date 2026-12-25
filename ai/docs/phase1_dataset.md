# Faz 1 — Veri seti kararı ve erişim planı

## Nihai karar ve doğrulama (25.12.2026)

Seçilen kaynak **OpenHands AUTSL**, Zenodo v7 (DOI: [10.5281/zenodo.6674324](https://doi.org/10.5281/zenodo.6674324)). Akademik ve ticari olmayan prototip kullanımı; özgün AUTSL koşulları ayrıca geçerlidir. Veri arşivi anılan kaynaktan indirildi ve MD5 doğrulaması başarılı oldu. 36.302 koordinat örneği gerçek etiketlerle birebir eşlendi; 226 sınıf, 43 farklı kişi, resmi 31/6/6 kişi ayrımı doğrulandı. 15 günlük iletişim işareti seçildi ve 2.401 örnek ön işlemden geçirildi. İlk LSTM ve CNN + BiLSTM iyileştirme deneyleri tamamlandı; [deney ve gerçek ölçümler](phase3_training.md). Ham veri ve model ağırlıkları açık depoda paylaşılmaz.

**Kesin sözlük:** Selam, Hoşça kal, Teşekkür, Özür dilemek, Evet, Hayır, Tamam, Yardım, Nasıl, Nerede, Ben, Sen, Yemek, İçmek, Tuvalet. Resmi sözlükte Merhaba ve Su ayrı sınıf olarak yer almadığı için seçime eklenmedi.

Aşağıdaki 23–24 Aralık tarihli içerik, alternatifleri değerlendirme sürecinin tarihsel kaydıdır; bekleyen işaretler o tarihteki durumu yansıtır, 25 Aralık güncel kararını geçersiz kılmaz.

**Durum (24.12.2026):** Ekip, TurkSign446 araştırmacısının devam eden çalışma nedeniyle şu anda veri paylaşamadığını bildirdi. AUTSL Mini, Kaggle'daki bir alternatif aday olarak incelendi; erişim ve kaynak kullanım koşulları henüz netleşmedi. Gerçek veri indirilmedi; sınıf seçimi, envanter ve eğitim bekliyor.

## Karşılaştırma

| Kaynak | Sınıf | İşaretleyen kişi | Örnek | Koşul ve karar |
|---|---:|---:|---:|---|
| AUTSL (orijinal) | 226 | 43 | 38.336 | Akademik/araştırma kullanımına sınırlı; ticari kullanım yok. |
| AUTSL (ChaLearn 2021) | 226 | 43 | 36.302 | Resmi 31/6/6 kişi ayrımı, kayıt/şartlar ve arşiv anahtarı; alternatif. |
| TurkSign446 | 446 | 10 | 44.600 | MediaPipe Holistic 1662 özellik/kare. Zenodo kaydında CC BY 4.0; dosyalar erişime kapalı. Ekip, şu an paylaşım yapılamadığı yanıtını aldı. |
| BosphorusSign22k | 744 | 6 | 22.542 | Araştırma için yazarlara EULA sunulması gerekiyor; alternatif. |
| AUTSL Mini (Kaggle) | Kartta 20; kesin sayı doğrulanmadı | Klasörlerde 31/6/6; CSV'de kişi kimliği var, ayrımlar doğrulanmadı | 3.322 dosya (örnek sayısı değil) | 3,46 GB; hazır Parquet + CSV; Apache 2.0 etiketi var ancak kaynak izinleri doğrulanmadı. |

## Güncel aday: AUTSL Mini

[Kaggle sayfası](https://www.kaggle.com/datasets/trnvngquct/autsl-mini-20-actions-mediapipe-landmarks) üzerinde `AUSTL_processed_landmark_small/{train,val,test}.csv`, `participant_id`, `sequence_id`, `sign`, `path` alanları ve `.parquet` örnek dosyaları görüldü. Sayısal işaret etiketlerinin Türkçe sözlüğü ve landmark şeması bilinmiyor; veri kartının başlığındaki 20 işaret ve CSV önizlemesindeki 0–20 aralığı, gerçek sınıf sayısı olarak kabul edilmez. [Envanter notebook'u](../notebooks/02_AUTSL_Mini_Inventory.ipynb) bu aday için ayrılmıştır; iki kurgusal denetim yerel ortamda çalıştırıldı. Gerçek veri hücresi, kullanım koşulları doğrulanana kadar pasiftir. Kaynak izinleri, bulut işleme koşulları ve veri setine özgü etiket eşlemesi netleşmeden model eğitilmez. Orijinal AUTSL'nin [akademik kullanım sınırı](https://www.sign-lang.uni-hamburg.de/lrec/data/autsl.html) korunur.

## İlk seçim gerekçesi (23.12.2026)

TurkSign446, hazır MediaPipe özellikleri sayesinde dört haftalık süre içinde ön işleme yükünü azaltma potansiyeli taşıdığı için öncelikli aday olarak seçildi. Zenodo kaydında CC BY 4.0 görünmekle birlikte dosyalar Restricted durumunda; lisans erişim yetkisi yerine geçmez. Ekip, veri yöneticisine 23.12.2026 tarihinde erişim isteğini e-postayla ilettiğini bildirdi. Ekip 24.12.2026 tarihinde veri sahibinin şimdilik paylaşım yapamadığını bildirdi; bunun üzerine alternatif AUTSL Mini incelendi. Yerel kamera prototipi paralel geliştirilebilir. Gerçek dosya düzeni, özellik şeması, Türkçe sınıf etiketleri ve kişi kimlikleri görülmeden uyum varsayılmaz. AUTSL ChaLearn RGB sürümü alternatif olarak korunur; orijinal sürüm ve yarışma alt kümesinin örnek sayıları farklıdır. Resmi split korunmalıdır. Her iki kaynağın da gerçek verileri henüz indirilmedi.

## Kullanım sınırı

- TurkSign446 kaynak: [Zenodo V1](https://zenodo.org/records/17267294); [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.tr). Kişisel veri ve kurum koşulları ayrıca değerlendirilir.
- AUTSL alternatif kaynak: [Ankara Üniversitesi](https://cvml.ankara.edu.tr/datasets/), [ChaLearn veri sayfası](https://chalearnlap.cvc.uab.cat/dataset/40/description/).
- [Sınıf karşılıkları](https://chalearnlap.cvc.uab.cat/dataset/40/data/70/description/) ve indirme alanı kayıt/giriş isteyebilir. Şartlar ve erişim işlemleri sağlayıcı üzerinden tamamlanır; bu proje erişim kısıtlarını atlamaz.
- TurkSign446 lisansı doğrulanmış, dosya erişimi henüz sağlanmamıştır. AUTSL'nin akademik kullanım koşulları ayrıdır. Ham veri, kişilerin videoları, türetilmiş koordinatlar ve model ağırlıkları dağıtılmaz; halka açık demo ve model paylaşımı ayrıca lisans ve kurum izni yönünden değerlendirilir.
- Gönüllü veri toplanması gerekiyorsa kurumsal izin ve uygun bilgilendirme/izin sağlanmadan veri toplanmaz.
- Gerekirse veriyi özel yerel dizinde işleyin. Google Drive/Colab kullanımı ancak koşullar izin veriyorsa.
- GitHub'a yalnızca kaynak kod ve kişisel veri içermeyen dokümanlar eklenir.

## 15 aday ifade (kesinleşmedi)

Merhaba, teşekkürler, evet, hayır, su, yemek, yardım, günaydın, iyi, kötü, tamam, anlamadım, lütfen, bekle, hoşça kal.

Her aday resmi Türkçe etiket listesiyle ve mümkünse TİD eğitmeniyle karşılaştırılır. Bulunmayan kelimeler için resmi listeden uygun günlük alternatif seçilir. İlk 15 sınıfın tümünde her üç split'te örnek olmalıdır. Test verisi model/eşik seçiminde kullanılmaz. Veri dengesizliği ölçülür; gerekirse yalnızca train üzerinde dengeleme yapılır. Gerçek sayım yapılmadan hiçbir sınıf sayısı veya başarı sonucu yayımlanmaz.

## Çalıştırma (yalnız AUTSL alternatifi)

TurkSign446 dosya düzeni AUTSL ile aynı değildir. Erişimden sonra ayrı envanter kodu hazırlanacaktır. Bu komutlar TurkSign446 için kullanılmaz.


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
- [x] TurkSign446 kaydındaki CC BY 4.0 lisansı görüldü.
- [x] Ekip erişim talebi gönderdiğini bildirdi.
- [x] TurkSign446 erişim talebine olumsuz yanıt alındığı ekip tarafından bildirildi.
- [x] AUTSL Mini kamuya açık veri kartı ve CSV şeması incelendi; kurgusal denetim notebook'u hazır.
- [ ] Seçilecek veri kaynağının dosya erişim izni ve ek kullanım koşulları doğrulandı.
- [ ] Resmi dosyalar indirildi.
- [ ] 15 sınıf kesinleşti.
- [ ] Gerçek veri envanteri başarılı.

Gerçek veriye dayalı Faz 2'ye geçiş koşulu: yukarıdaki bekleyen maddeler tamamlanmalı; [kamera prototipi](phase1_camera.md) paralel geliştirilebilir. %85 doğruluk, 0,80 Macro F1 ve 500 ms gecikme ölçülmemiş proje hedefleridir.

