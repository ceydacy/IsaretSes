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
- Faz 2–7: Gerçek verinin ön işlenmesi, model eğitimi, değerlendirme, canlı kelime tanıma, entegrasyon ve final testleri henüz yapılmadı.

Windows requirements.txt dosyasını Colab'a doğrudan kurmayın. Ham görüntüleri, kişisel verileri ve kullanım izni belirsiz model dosyalarını herkese açık depoya eklemeyin.
