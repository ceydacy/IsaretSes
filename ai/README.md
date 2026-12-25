# İşaretSes - Yapay Zekâ Modülü

Geliştirici: Ceyda Çay

## Kullanılacak Teknolojiler
- Python
- Google Colab
- MediaPipe
- TensorFlow
- Keras
- LSTM

## Görevler
- Veri seti hazırlama
- Veri ön işleme
- Model eğitimi
- Model değerlendirme
- Backend entegrasyonu


## Geliştirme durumu

- Faz 0: Yerel Python ortamı ve GitHub kurulumu hazır; [Colab ortam kontrolü](notebooks/00_Environment_Setup.ipynb) eklendi.
- Faz 1: [Veri seti kararı ve koşullar](docs/phase1_dataset.md) güncellendi: TurkSign446 araştırmacısının devam eden çalışma nedeniyle veri paylaşamadığı ekip tarafından bildirildi. [AUTSL Mini envanteri](notebooks/02_AUTSL_Mini_Inventory.ipynb) hazır; iki kurgusal denetim geçti. Kaggle adayının izinleri ve Türkçe etiket eşlemesi henüz doğrulanmadı. [AUTSL envanteri](notebooks/01_Dataset_Inventory.ipynb) ve [betiği](scripts/prepare_autsl.py) alternatif için korunuyor. Gerçek veri ve 15 sınıf henüz doğrulanmadı.
- Faz 1 kamera prototipi: [MediaPipe özellik çıkarıcı](scripts/holistic_features.py), [yerel kamera demosu](scripts/camera_demo.py), [testler](scripts/test_holistic_features.py) ve [çalıştırma kılavuzu](docs/phase1_camera.md) hazır. 15 sentetik test geçti; ekip 23.12.2026 tarihinde temel canlı kamera ve anahtar nokta algılama testlerinin çalıştığını bildirdi. Ayrıntılı kabul ve performans testleri bekliyor.
- Faz 2–4: [Düzeltilmiş AUTSL Mini eğitim notebook'u](notebooks/03_IsaretSes_AUTSL_V2.ipynb) hazır. Ekipçe sunulan 24.12.2026 tarihli ilk deney katılımcı klasörlerini işaret etiketi sanarak eğitilmiş; %100 sonuç TİD başarısı olarak geçerli değildir. Yeni defter CSV `sign` alanını ve bağımsız ayrımları kullanır. Yerel kurgusal ön işleme testleri geçti; gerçek veri eğitim/ değerlendirmesi, Türkçe etiket sözlüğü ve izin koşulları beklemede.
- Faz 5–7: Canlı kelime tanıma, entegrasyon ve final testleri henüz yapılmadı.

Windows requirements.txt dosyasını Colab'a doğrudan kurmayın. Ham görüntüleri, kişisel verileri ve kullanım izni belirsiz model dosyalarını herkese açık depoya eklemeyin.
