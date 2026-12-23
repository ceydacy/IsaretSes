# Faz 1 — Veri seti kararı ve erişim planı

**Durum:** Araştırma ve lisans incelemesi tamamlandı; ekip beyanına göre TurkSign446 erişim talebi araştırmacıya e-posta ile gönderildi. İzin, gerçek veri, sınıf seçimi ve envanter bekleniyor. (23.12.2026)

## Karşılaştırma

| Kaynak | Sınıf | İşaretleyen kişi | Örnek | Koşul ve karar |
|---|---:|---:|---:|---|
| AUTSL (orijinal) | 226 | 43 | 38.336 | Akademik/araştırma kullanımına sınırlı; ticari kullanım yok. |
| AUTSL (ChaLearn 2021) | 226 | 43 | 36.302 | Resmi 31/6/6 kişi ayrımı, kayıt/şartlar ve arşiv anahtarı; alternatif. |
| TurkSign446 | 446 | 10 | 44.600 | MediaPipe Holistic 1662 özellik/kare. Zenodo kaydında CC BY 4.0; dosyalar erişime kapalı. Öncelikli aday; izin bekleniyor. |
| BosphorusSign22k | 744 | 6 | 22.542 | Araştırma için yazarlara EULA sunulması gerekiyor; alternatif. |

## Seçim gerekçesi

TurkSign446, hazır MediaPipe özellikleri sayesinde dört haftalık süre içinde ön işleme yükünü azaltma potansiyeli taşıdığı için öncelikli aday olarak seçildi. Zenodo kaydında CC BY 4.0 görünmekle birlikte dosyalar Restricted durumunda; lisans erişim yetkisi yerine geçmez. Ekip, veri yöneticisine 23.12.2026 tarihinde erişim isteğini e-postayla ilettiğini bildirdi. İzin gelene kadar yerel kamera prototipi geliştirilebilir. Gerçek dosya düzeni, özellik şeması, Türkçe sınıf etiketleri ve kişi kimlikleri görülmeden uyum varsayılmaz. AUTSL ChaLearn RGB sürümü alternatif olarak korunur; orijinal sürüm ve yarışma alt kümesinin örnek sayıları farklıdır. Resmi split korunmalıdır. Her iki kaynağın da gerçek verileri henüz indirilmedi.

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
- [ ] Dosya erişim izni ve ek kullanım koşulları doğrulandı.
- [ ] Resmi dosyalar indirildi.
- [ ] 15 sınıf kesinleşti.
- [ ] Gerçek veri envanteri başarılı.

Gerçek veriye dayalı Faz 2'ye geçiş koşulu: yukarıdaki bekleyen maddeler tamamlanmalı; [kamera prototipi](phase1_camera.md) paralel geliştirilebilir. %85 doğruluk, 0,80 Macro F1 ve 500 ms gecikme ölçülmemiş proje hedefleridir.
