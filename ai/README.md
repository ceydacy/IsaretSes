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

## 25.12.2026 — Seçilen veri seti: OpenHands AUTSL

- [Yeni eğitim notebook'u](notebooks/03_IsaretSes_OpenHands_AUTSL.ipynb) (Faz 2–4; [Colab'da aç](https://colab.research.google.com/github/ceydacy/IsaretSes/blob/feature/ai/ai/notebooks/03_IsaretSes_OpenHands_AUTSL.ipynb)). Önceki AUTSL Mini defteri artık tercih edilen yol değildir.
- Kaynak: [Zenodo v7](https://doi.org/10.5281/zenodo.6674324), [OpenHands makalesi](https://aclanthology.org/2022.acl-long.150/) Ek A.1 ve [AUTSL kullanım koşulları](https://cvml.ankara.edu.tr/datasets/). Orijinal sınırlama: akademik/araştırma, ticari kullanım yok. Arşivin resmi özeti MD5 ile doğrulanır. Veri setini veya model ağırlıklarını açık depoya eklemeyin.
- 15 gerçek Türkçe kelime; 75 el/vücut noktası, 30 kare × 225 özellik. Yüz noktası bulunmadığından ilk modelde yüz kullanılmaz. CSV'den gerçek etiket eşleme ve kişi bağımsız ayrım zorunludur.
- Notebook sözdizimi, kurgusal arşivde 15 sınıfın eşlenmesi ve 30×225 ön işleme yerelde geçti. Gerçek arşiv indirme, eğitim, test ve canlı entegrasyon **henüz gerçekleştirilmedi**.
