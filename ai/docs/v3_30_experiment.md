# İşaretSes V3 – 30 sınıflı araştırma deneyi

**27.12.2026 · Bartın Üniversitesi · Ceyda Çay**

Durum: Notebook ve deney protokolü hazır; gerçek V3 eğitimi/ölçümü henüz çalıştırılmadı. `feature/ai-v3-30` dalı deneysel, `main` üzerinde çalışan V2'yi değiştirmez. V3 paketi V2 uygulamasında kullanılmamalıdır.

## Vokabüler ve kaynak

[OpenHands AUTSL (Zenodo, 6674324)](https://doi.org/10.5281/zenodo.6674324), [AUTSL araştırma kullanım koşulları](https://cvml.ankara.edu.tr/datasets/). Mevcut arşiv 36.302 örnek, 43 kişi; arşiv MD5: `9ab967b75be4359833e7602895461ba5`. Resmi sınıf sözlüğü ve aynı sözlüğün [akademik proje kopyası](https://github.com/HasaNSaygili/Turkish_Sign_Language_Recognition/blob/main/SignList_ClassId_TR_EN.csv) kullanılır. Kopyanın Git blob SHA-1 değeri `20c7c33c8784c0e5c1e109e181282a7e7c69d6ab`; 226 sınıfın kanonik SHA-256 değeri `2f69837605ef0254b063473831dfbcccaa95a6e650ff093ad6c1b7ab5022883f`. Resmi bölüm etiketleri önceki çalışmada kaydedilen SHA-256 özetleri veya doğrulanmış kopya blob özetleriyle kontrol edilir. Uyuşmazlıkta çalışma durur.

İlk 15 sınıf ve sıra V2 ile aynı: Selam, Hoşça kal, Teşekkür, Özür dilemek, Evet, Hayır, Tamam, Yardım, Nasıl, Nerede, Ben, Sen, Yemek, İçmek, Tuvalet.

| Sınıf ID | Kaynak TR | Yeni etiket |
|---:|---|---|
| 15 | arkadas | Arkadaş |
| 144 | okul | Okul |
| 64 | ev | Ev |
| 212 | yarin | Yarın |
| 100 | iyi | İyi |
| 122 | kotu | Kötü |
| 29 | beklemek | Beklemek |
| 111 | kim | Kim |
| 137 | neden | Neden |
| 164 | rica_etmek | Rica etmek |
| 34 | biz | Biz |
| 182 | siz | Siz |
| 193 | telefon | Telefon |
| 204 | var | Var |
| 220 | yok | Yok |

Su/Lütfen/Günaydın gibi öneriler resmî sınıf sözlüğünde ayrı etiket değildir; uydurulmadı. Rica etmek sınıfı kendi adıyla kullanılır.

## Deney

- Eğitim/doğrulama/test: resmi kişi bağımsız 31/6/6 ayrımı. Tam arşiv ve etiketlerde 43 farklı kişi, örtüşme olmamalı. Seçili sınıfların gerçek örnek sayıları çalışma sırasında raporlanır.
- V2 ile aynı 75 nokta / 30 × 225 özellik şeması ve benzer CNN+BiLSTM; 30 çıkış, yalnız eğitim örneğine bir hafif geometrik varyant. Aynalama yapılmaz; dilsel doğruluğu doğrulanmamış olabilir.
- 40 epoch üst sınırı, erken durdurma, en iyi doğrulama Macro F1 checkpoint'i; test seçimi/ayar değişikliği amacıyla kullanılmaz.
- Doğrulama ve testte kapsam dışı 196 sınıfın her birinden üç ayrı örnek önceden sabit tohumla seçilir; ön işleme kalitesine göre atlananlar ayrıca sayılır. Bu yalnız **desteklenmeyen izole AUTSL işaretleri** deneyi, boş kamera, nötr duruş veya gerçek kullanıcı testi değildir.
- Deneysel karar kuralı: maksimum softmax olasılığı + ilk iki olasılık farkı. Seçim yalnız doğrulamada yapılır. Ekip hedefi olmayan yeni tanısal amaçlar: kabul edilen bilinen örneklerde ≥ %90 doğruluk, bilinenlerde ≥ %60 kapsama, kapsam dışında ≤ %20 yanlış kabul. Hepsi sağlanmazsa önerilen eşik yoktur. Önceden sabit 0,85/0,15 kuralı yalnız tanısal ölçüm için raporlanır.
- Test: tüm bilinenlerde accuracy ve Macro F1, sınıf metrikleri, karmaşıklık matrisi, eşikli sonuçlar, kapsam dışı yanlış kabul. 15 eski ve 15 yeni sınıfın 30 çıkış içinde başarısı ayrıca raporlanır. V2 ile aynı test kişileri daha önce görüldüğünden sonuçlar keşifsel/karşılaştırmalı; bağımsız saha doğrulaması değildir.

## Colab

[30 sınıflı notebook'u aç](https://colab.research.google.com/github/ceydacy/IsaretSes/blob/feature/ai-v3-30/ai/notebooks/04_IsaretSes_AUTSL_V3_30.ipynb).

Çalışma zamanı → çalışma zamanı türünü değiştir → mümkünse T4 GPU; tüm hücreleri çalıştır. CPU mümkün, süre donanım/ağ ve erken durdurmaya bağlıdır. Aynı runtime'da `/content/isaretses_openhands/AUTSL.zip` varsa bütünlüğü kontrol edilerek kullanılır; yoksa yaklaşık 1,5 GB indirilir. Metadata cache de doğrulanır. Önceki model ve veri setinin üzerine yazılmaz.

Son hücre `results_v3_..._paket.zip` indirir. Paket: `isaretses_autsl_30.keras`, gerçek metrikler, `labels.json`, `vocabulary.json`, `model_config.json`, sınıf seviyesinde sayılar, sınıflandırma raporu, kalibrasyon tablosu, grafikler, confusion matrix ve kaynak özetleri. Ham koordinat ve kişi/örnek kimliği eklenmez. Model ağırlıkları ve arşiv yetkili yerel akademik kullanımda kalır; GitHub'a yalnız uygun toplu ölçümler aktarılır.

## Kabul ölçütleri ve sonraki adım

- 30 sınıf, kişi sızıntısı yok; çevrimdışı accuracy ≥ %85 ve Macro F1 ≥ 0,80 hedefleri.
- Deneysel belirsizlik hedefleri doğrulama/testte ayrı değerlendirilir. Aday eşik yoksa / sonuç yetersizse V2 korunur.
- Yeni karar kuralının V2 koduna uyarlanması, paket şemasının doğrulanması, sözlük/DB/UI uyumu, testler, gerçek kamera doğruluğu ve uçtan uca gecikme doğrulanmadan V3 dağıtılmaz. Yalnızca yüksek çevrimdışı skor dağıtım kabulü değildir.

Yerel kontrol: `python -m unittest ai.scripts.test_autsl_v3_protocol -v` — 9/9 sentetik test başarılı; notebook kod hücrelerinin tamamı derlendi, 226 sınıfın kaynak özeti doğrulandı. Yerel geliştirme ortamında TensorFlow ve tam AUTSL arşivi bulunmadığından gerçek eğitim yapılmadı; bu testler model başarısı değildir.
