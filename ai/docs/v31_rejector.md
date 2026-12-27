# İşaretSes V3.1 — kapsam dışı işaret reddi deneyi

## Gerekçe
V3'ün 30 sınıfı üzerinde kapalı küme doğruluğu %86, Macro F1 0,857558'dir. Ancak tanısal testte kapsam dışı işaretlerin %61,05'i yanlış kabul edilmiştir. Doğrulama grid'indeki en düşük yanlış kabul %49,66 olup %20 deney hedefi karşılanmamıştır. Sadece güven eşiği yükseltmek yeterli değildir.

## Deney
- V3'ün SHA-256 değeri doğrulanan Keras modeli **dondurulur** (ağırlık değişikliği yok).
- 64 boyutlu gizli temsil, 30 sınıf olasılığı ve 6 güven/merkez-uzaklığı özelliğiyle 100 boyutlu reddetme girdisi üretilir. Merkezler ve ölçekler yalnız bilinen eğitim örnekleriyle hesaplanır.
- Bilinmeyen 196 sınıf, sabit tohumla 98 eğitim, 49 doğrulama, 49 test sınıfına ayrılır; kişi ayrımı 31/6/6 olarak korunur. Sınıf başına 35 eğitim, 10 doğrulama ve 10 test örneği seçilir. Test özellikleri doğrulama kararı dondurulmadan oluşturulmaz.
- Lojistik regresyon ve HistGradientBoosting adayları bilinen/bilinmeyen eğitim örnekleriyle eğitilir; aday ve iki eşik yalnız doğrulamayla seçilir. Hedefler: bilinen kabul doğruluğu ≥ %90, kapsama ≥ %60, kapsam dışı yanlış kabul ≤ %20.
- Doğrulama koşullarının tümünü sağlayan aday yoksa test çalıştırılmaz. Varsa aynı 49 tutulmuş test sınıfında önceki tanısal V3 kuralı ve yeni kural karşılaştırılır. Eşikler testten sonra değiştirilemez.
- V3'ün bilinen test skorları tekrar hesaplanıp referans ile uyuşması aranır. Karşılaştırma keşifseldir; önceki V3 geliştirme sürecinde aynı AUTSL test işaretleyicileri kullanılmıştır. Canlı kamera, boş kamera, gecikme ve erişilebilirlik ayrıca test edilmeden dağıtım yapılmaz.

## Çalıştırma
[Colab notebook](https://colab.research.google.com/github/ceydacy/IsaretSes/blob/feature/ai-v3-30/ai/notebooks/05_IsaretSes_AUTSL_V31_Rejector.ipynb) üzerinden tüm hücreleri sırayla çalıştırın. Eski çalışma zamanında arşiv ve V3 ZIP'i bulunuyorsa yeniden kullanılabilir; yoksa doğrulanmış arşiv indirilir ve V3 ZIP'i yüklenir. Sonuç paketini yerelde tutun. ZIP içindeki joblib dosyası yalnız kendi güvenilir eğitim çıktısından yüklenebilir; model ağırlığı veya ham veri GitHub'a eklenmez.

## Durum
Kod hazırlandı; 9 sentetik protokol testi geçti ve notebook kod hücreleri Python sözdizimi bakımından doğrulandı. TensorFlow yerel ortamda bulunmadığından gerçek eğitim/çıkarım bu ortamda yapılmadı. V3.1 başarısı henüz ölçülmemiştir. V2 üretim dalı ve V3 model ağırlıkları korunur.
