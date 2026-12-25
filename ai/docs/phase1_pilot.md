# İşaretSes — 3 kişilik yerel veri pilotu

**Durum:** AUTSL Mini veri kartında Apache 2.0 görünse de kaynak kullanım koşulları ve Türkçe sınıf eşlemesi doğrulanmadı. Yükleyenin `Isolated SLR ver G` notebook'unda 21 sayısal sınıf ile 2.574 eğitim örneği kullanıldığı görülüyor; Türkçe kelime karşılıkları gösterilmiyor. Veri ve model yeniden indirilmedi/eğitilmedi. Önceki deneyde katılımcı numaraları yanlışlıkla etiket olarak kullanılmıştı. Yerel pilot hazır, dört kurgusal test geçti, gerçek kamera kaydı ve eğitim henüz yapılmadı.

## İzin ve doğrulama

- Her katılımcı için kurumun uygun gördüğü bilgilendirme/izin ve gerekiyorsa veli/onay süreci tamamlanmalı. Katılım gönüllüdür; gerçek adlar yerine p01, p02, p03 gibi takma kimlikler kullanılır.
- Ham görüntü, ses kaydedilmez. Landmark koordinatları da kişisel veri olabilir; özel yerel depoda tutulmalı, GitHub'a veya Colab'a gönderilmemelidir. Örnekler silme/geri çekme talebinde kişinin takma kimlik klasörüyle ilişkilendirilebilir.
- [Resmi Güncel TİD Sözlüğü](https://tidsozluk.aile.gov.tr/) eğitim kaynağı olarak kullanılabilir. Videoları indirme veya eğitim veri seti olarak kopyalama yoktur. Tercihen TİD uzmanı veya akıcı işaret dili kullanıcısıyla her işareti kontrol edin.
- 5 kelime pilot adayları: Merhaba, teşekkür ederim, evet, hayır, su. Bu liste bir doğrulanmış işaret listesi değildir. Doğrulanmış kendi kayıtları ile çalışılır.

## Yerel komutlar (Windows CMD)

```cmd
git checkout feature/ai
git pull origin feature/ai
python -m unittest discover -s ai/scripts -p test_pilot.py -v
```

`ai/scripts/pilot_labels.example.json` dosyasını özel `data/raw/pilot_labels.json` konumuna kopyalayın; işaretler doğrulandığında kaynağı doldurun ve verified alanını true yapın. İzinler tamamlanmadan kayıt başlatmayın.

```cmd
python ai/scripts/pilot.py --labels data/raw/pilot_labels.json --confirm-permission collect --participant p01 --session s1 --reps 10
```

Kamera pencere açıldığında her işaret için SPACE tuşuna basın; kısa geri sayımdan sonra yaklaşık 2,5 saniyelik hareketi yapın. Her sınıfta 10 geçerli kayıt alınana kadar ilerleyin. Hatalı takip kaydedilmez. Q ile çıkış ve sonra aynı komutla kaldığı yerden devam mümkündür. Oturum 2'yi farklı bir çekim zamanı/koşulunda s2 olarak yapın. Diğer izinli kişiler p02 ve p03 ile kendi iki oturumunu aynı protokolle tamamlar.

Plan: 3 × 5 × 2 × 10 = 300 **hedef** örnek. İlk 5 sınıf pilot, 15 uygun kelime ana kapsam hedefidir; sayılar henüz gerçekleşmedi. Etiketleri genişletirken aynı kayıt protokolü korunur.

Eğitim (yalnızca veri ve izin koşulları tamamlandığında; mevcut yerel Python/TensorFlow ortamında):

```cmd
python ai/scripts/pilot.py --labels data/raw/pilot_labels.json --confirm-permission train --epochs 35
```

Her katılımcı bir defa tamamen test dışlama grubu olur. Diğer kişilerin son oturumu doğrulama, önceki oturumlar eğitime ayrılır. Makro F1 ve accuracy, fold bazında ve ortalama raporlanır; model seçimi doğrulama kaybına göre yapılır, test skoruna göre model seçilmez. Üç kişilik pilot genellenebilirlik kanıtı değildir; 15 sınıf, en az 10 gönüllü test katılımcısı, %85 ve Macro F1 0,80 hâlâ hedeflerdir. Gerçek zamanlı performans ölçülmemiştir. Model ve veri özel kalır.
