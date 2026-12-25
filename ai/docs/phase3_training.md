# Faz 2–3 — Veri hazırlama, LSTM eğitimi ve değerlendirme

**Proje:** İşaretSes  
**Üniversite:** Bartın Üniversitesi  
**Sorumlu:** Ceyda Çay  
**Deney tarihi:** 25.12.2026

## Amaç ve kapsam

Bu deney, günlük iletişimde kullanılan 15 izole Türk İşaret Dili kelimesinin sınıflandırılması için ilk çalışır modeli elde etmeyi amaçlar. Sürekli işaret dili çevirisi, cümle düzeyinde anlam ve yüz noktaları bu deney kapsamında değildir. Sistem kritik sağlık/acil durum iletişimi veya tercümanın yerine kullanılmamalıdır.

## Veri seti ve deney protokolü

OpenHands AUTSL arşivi, 226 sınıfa ait 36.302 örnek ve 43 farklı işaretleyen kişi içerir. Resmi sınıf sözlüğü ve train/val/test etiketleri arşivdeki örnek kimlikleriyle eşleştirilmiştir; kişi kimlikleri sınıf etiketi değildir. Arşiv bütünlüğü MD5 ile, örnek eşleşmeleri ve ayrım sayıları kodla kontrol edilmiştir. Ham videolar kullanılmamıştır.

| Bölüm | Kişi | Tam arşiv örneği | Seçilen 15 sınıf |
|---|---:|---:|---:|
| Eğitim | 31 | 28.142 | 1.857 |
| Doğrulama | 6 | 4.418 | 296 |
| Test | 6 | 3.742 | 248 |
| Toplam | 43 | 36.302 | 2.401 |

Kişi kümeleri kesişmez. Sözlük test performansına göre belirlenmemiştir. Gerçek sınıf numaraları ve Türkçe yazılışlar [labels.json](../results/baseline_2026-12-25/labels.json) ve [model_config.json](../results/baseline_2026-12-25/model_config.json) dosyalarındadır.

| İşaret | Eğitim | Doğrulama | Test |
|---|---:|---:|---:|
| Selam | 127 | 20 | 17 |
| Hoşça kal | 127 | 20 | 17 |
| Teşekkür | 126 | 20 | 17 |
| Özür dilemek | 127 | 20 | 17 |
| Evet | 125 | 20 | 15 |
| Hayır | 121 | 20 | 17 |
| Tamam | 96 | 20 | 16 |
| Yardım | 127 | 20 | 14 |
| Nasıl | 126 | 20 | 16 |
| Nerede | 127 | 20 | 17 |
| Ben | 127 | 20 | 17 |
| Sen | 124 | 18 | 17 |
| Yemek | 127 | 20 | 17 |
| İçmek | 123 | 19 | 17 |
| Tuvalet | 127 | 19 | 17 |

## Ön işleme

Her hareket; 33 vücut, 21 sol el ve 21 sağ el noktası ile temsil edilir. Gerçek arşivde bir Selam örneği 55 × 75 × 2 koordinat ve 55 × 75 güven dizisi biçimindedir. Ön işleme işaret dizisini 30 kareye örnekler, omuz merkezine göre öteleme ve omuz mesafesine göre ölçekleme yapar, düşük güvenli noktaları sıfırlar ve varlık kanalını ekler. Nihai model girişi 30 × 225'tir. 2B ve 3B girdi için aynı x,y temsili uygulanır. 2.401 seçilmiş örnek işlenmiş, atlanan örnek bulunmamıştır.

Kaynak kod: [ön işleme](../scripts/openhands_features.py), [eğitim defteri](../notebooks/03_IsaretSes_OpenHands_AUTSL.ipynb).

## İlk model mimarisi

| Katman | Çıktı |
|---|---|
| Giriş | 30 × 225 |
| LSTM (128) | 30 × 128 |
| Dropout (0,30) | 30 × 128 |
| LSTM (64) | 64 |
| Dense (64, ReLU) | 64 |
| Dropout (0,25) | 64 |
| Dense (15, Softmax) | 15 |

Toplam 235.791 eğitilebilir parametre. Adam (başlangıç öğrenme hızı 0,001); sparse categorical crossentropy; sınıf ağırlıkları yalnız eğitim örneklerinden hesaplanmıştır. 45 epoch üst sınırı ve 32 batch size belirlenmiştir. Doğrulama kaybı izlenerek erken durdurma (patience=8, en iyi ağırlıkları geri yükleme) ve öğrenme hızı azaltma uygulanmıştır. Colab çıktısı TensorFlow 2.22.0, GPU bulunmadığını (CPU) göstermiştir. Eğitim 19. epoch'ta durmuştur; en düşük doğrulama kaybı 11. epoch'ta 0,8522'dir. Son epoch eğitim doğruluğu %89,77, doğrulama doğruluğu %74,66'dır; son epoch değerleri geri yüklenen modelin test skoruyla karıştırılmamalıdır.

## Gerçek ölçümler

| Ölçüt | Gerçek sonuç | Proje hedefi | Durum |
|---|---:|---:|---|
| Kelime sınıfı | 15 | ≥15 | Karşılandı |
| Kişi bağımsız test doğruluğu | %66,53 (165/248) | ≥%85 | Karşılanmadı |
| Macro F1 | 0,6463 | ≥0,80 | Karşılanmadı |
| Güven eşiği adayı | 0,65 | Doğrulama ile kalibre | Deneysel |
| Eşikli test kapsaması | %61,29 (152/248) | Belirlenmedi | Ölçüldü |
| Kabul edilenlerde doğruluk | %80,92 (123/152) | Belirlenmedi | Ölçüldü |
| Canlı çıktı gecikmesi | Ölçülmedi | <500 ms | Bekliyor |
| Gönüllü katılımcı | Ölçülmedi | ≥10 | Bekliyor |
| Kullanıcı memnuniyeti | Ölçülmedi | ≥%80 | Bekliyor |

Macro F1, sınıflar arası eşit ağırlıklı F1 ortalamasıdır. Kabul edilen örneklerde doğruluk, tüm test örneklerindeki doğruluk değildir. Eşik, yalnız doğrulama tahminlerinden seçilmiştir; bilinmeyen hareketleri güvenilir şekilde reddettiği henüz kanıtlanmamıştır. Sonuçlar, gerçek Colab çıktısı ve [sonuç dosyalarına](../results/baseline_2026-12-25/README.md) dayanır.

![Eğitim ve doğrulama grafikleri](../results/baseline_2026-12-25/training.png)

![Kişi bağımsız test karmaşıklık matrisi](../results/baseline_2026-12-25/confusion_matrix.png)

Test sınıfı recall değerleri Özür dilemek için %100, Hayır, Selam ve Nerede için %94,12'dir. Tamam için %12,50, Hoşça kal, Sen ve Tuvalet için %29,41'dir. Bu sınıflarda yanlış tanımalar dikkate alınmalıdır. Eğitim ve doğrulama eğrilerinin ayrışması aşırı öğrenme göstergesidir.

## İkinci deney — CNN + BiLSTM (25.12.2026, tamamlandı)

İlk deneyin aşırı öğrenme göstergesi nedeniyle [iyileştirme betiği](../scripts/colab_improve_autsl.py), Conv1D, çift yönlü LSTM, dropout, L2 ve yalnız eğitim verisinde hafif geometrik dönüşümler kullanır. 1.857 özgün eğitim örneğine birer artırılmış örnek eklenerek 3.714 eğitim girdisi elde edildi; doğrulama ve test verileri değişmedi. 198.319 toplam parametre (198.127 eğitilebilir) bulunur. 35 epoch üst sınırından 28 epoch tamamlandı. En iyi doğrulama Macro F1 20. epoch'ta elde edildi (0,8849); ilk modelin doğrulama Macro F1 değeri 0,7015'tir. Seçim test skorlarına göre yapılmadı.

| Ölçüt | İlk LSTM | İkinci CNN + BiLSTM | Hedef / yorum |
|---|---:|---:|---|
| Doğrulama doğruluğu | %70,95 | %88,51 | Aynı doğrulama kümesi |
| Doğrulama Macro F1 | 0,7015 | 0,8849 | Model seçim ölçütü |
| Test doğruluğu | %66,53 | %88,71 (220/248) | %85 hedefi karşılandı |
| Test Macro F1 | 0,6463 | 0,8896 | 0,80 hedefi karşılandı |
| Güven eşiği adayı | 0,65 | 0,65 | Doğrulamada seçildi |
| Test kapsaması | %61,29 | %91,13 (226/248) | Eşikli |
| Kabul edilen örneklerde doğruluk | %80,92 | %92,92 (210/226) | Genel doğruluk değildir |

Test doğruluğunda 22,18 yüzde puan ve Macro F1'da 0,2433 mutlak artış gözlemlendi. İkinci modelde Özür dilemek, Tamam, Yardım ve Nerede sınıfları test örneklerinin tamamında doğru sınıflandırılmıştır. Yemek sınıfında recall %52,94 olup iyileştirme gerektirir; sınıf başına test örnekleri azdır. Sonuçlar kontrollü veri kümesine aittir. Aynı test kümesi ilk deneyde değerlendirilmiş olduğundan bu sonuç karşılaştırmalı/keşifsel nitelikte raporlanır; tamamen yeni bağımsız bir test değildir.

![İkinci model eğitim ve doğrulama grafikleri](../results/improved_2026-12-25/training.png)

![İkinci model kişi bağımsız karmaşıklık matrisi](../results/improved_2026-12-25/confusion_matrix.png)

[İkinci deneyin doğrulanan çıktı paketi](../results/improved_2026-12-25/README.md) — gerçek Colab ZIP dosyasından alınan ölçümler ve sınıf bazında rapor. Seçilen model `v2_conv_bilstm` olarak kayıtlıdır. Modelin giriş şeması ilk LSTM ile aynıdır. Faz 3 model geliştirme hedefleri bu kontrollü testte sağlandı; Faz 4 canlı performans hedefleri henüz ölçülmedi.

## Faz 4 entegrasyon planı

1. İzinli özel yerel/kurum ortamında model paketini sakla. GitHub'a model veya veri yükleme.
2. Canlı MediaPipe 75 nokta çıkarıcısını, eğitimde kullanılan 30 × 225 giriş şemasıyla eşleştir; önceki 1662 boyutlu kamera prototipi doğrudan uyumlu değildir.
3. Tek izole işareti yakala, düşük güven/eksik landmark durumunda belirsizlik uyarısı ver; çıktı metnini ve Türkçe seslendirmeyi bağla.
4. Gerçek TİD işaretleri ve negatif örneklerle canlı test; gecikmeyi işaret tamamlandıktan sonra ölç.
5. Kullanıcı geri bildirimini ve gönüllü testlerini kurumun veri koruma sürecine uygun yürüt. İşaret görüntüsü veya kişisel koordinat depolamadan çalışmayı doğrula.

Faz 4 canlı kamera prototipi kodu hazırlanmış ve 20 sentetik/şema testi geçmiştir. 25.12.2026 tarihinde gerçek Keras yükleme ve yerel kamera çalışması Ceyda tarafından doğrulandı. [Faz 4 gerçekleştirim ve kabul kılavuzu](phase4_live_recognition.md). [API sözleşmesi](phase4_api_contract.md) ayrı entegrasyon dalında uygulandı; [Faz 5 web kabul kaydı](phase5_web_integration.md) bir gerçek tahmin ve manuel Türkçe seslendirme kanıtını içerir. Sistematik canlı doğruluk, gecikme ve tam ekip uygulaması testleri Faz 6'da beklemektedir.

## Kaynaklar

- [AUTSL veri seti](https://cvml.ankara.edu.tr/datasets/)
- [OpenHands Zenodo kaydı, v7](https://doi.org/10.5281/zenodo.6674324)
- [OpenHands, ACL 2022](https://aclanthology.org/2022.acl-long.150/)
- [Etiket dosyalarının kaynak URL ve SHA-256 kayıtları](../results/baseline_2026-12-25/label_sources.json)

