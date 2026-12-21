<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/logo-light.png" />
    <img src="docs/assets/logo-dark.png" alt="Sportation Logosu" width="360" />
  </picture>
</p>

<h3 align="center">
  Açık Kaynaklı Bilgisayarlı Görü (CV), Makine Öğrenmesi (ML) ve Futbol Maç Analiz Stüdyosu
</h3>

<p align="center">
  🇬🇧 <a href="README.md">English</a> &nbsp;|&nbsp; 🇹🇷 <strong>Türkçe</strong>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-AGPL--3.0-blue.svg" alt="Lisans: AGPL-3.0"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-Welcome-brightgreen.svg" alt="Katkılar Açık"></a>
  <a href="#h%C4%B1zl%C4%B1-kurulum"><img src="https://img.shields.io/badge/Kurulum-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Docker-528dff.svg" alt="Kurulum"></a>
  <a href="#g%C3%B6rsel-vitrin"><img src="https://img.shields.io/badge/Mimari-CV%20%2B%20ML%20%2B%20Yerel%20St%C3%BCdyo-51d9c1.svg" alt="Mimari"></a>
</p>

---

<p align="center">
  <img src="docs/assets/cv_tracking_demo.gif" alt="Sportation Canlı Bilgisayarlı Görü Takip ve Taktiksel Radar Önizlemesi" width="820" />
  <br />
  <em>Gerçek zamanlı oyuncu, kaleci, hakem ve top takibi; sabit 1–12 forma ID ataması; hız/mesafe hesaplaması ve 2B taktiksel radar projeksiyonu.</em>
</p>

---

## Neden Sportation?

**Sportation**, ham futbol maç videolarını eyleme geçirilebilir fiziksel ve taktiksel içgörülere dönüştürür — üstelik **%100 kulübün kendi bilgisayarında veya GPU sunucusunda** çalışır; böylece maç görüntüleri, oyuncu kadroları ve kulüp verileri tamamen gizli kalır.

- **Bilgisayarlı Görü Motoru (`cv/`)**: Oyuncu, kaleci, hakem, top (`InferenceSlicer` + Kalman filtresi) ve saha köşe/homografi tespiti; otomatik takım sınıflandırması (CLIP + HSV + UMAP/KMeans + `TeamTracker`); takım başına sabit `1..12` forma ID'si (`StableIDAllocator`) ve 105m × 68m 2B taktiksel radar projeksiyonu.
- **Makine Öğrenmesi & Taktiksel Analitik (`ml/`)**: Oyuncu ve takım bazlı koşu mesafeleri, topa sahip olma yüzdeleri, pas haritaları, ağırlıklı pas ağları, saha 3 bölgesi pas dağılımı (savunma / orta / hücum), ısı haritaları, ortalama diziliş pozisyonları, şut & orta tespiti, savunmaya geçiş dizilimi ve doğal dil destekli taktiksel soru-cevap.
- **Kulüplere Özel Maç Analiz Stüdyosu (`app/`)**: Sürükle-bırak video yükleme (veya 2–6 GB maçlar için doğrudan disk yolu), GPU gerektirmeyen hızlı CSV modu, tek tıkla örnek maç demosu, **Kulüp Logosu & Kadro Kişiselleştirme Stüdyosu**, CV Tracker ID → gerçek oyuncu eşleştirme, zaman damgalı işaretçili video oynatıcı ve EN/TR arayüz.

---

## Görsel Vitrin

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/assets/heatmaps_top4.png" alt="Öne Çıkan 4 Oyuncu Isı Haritaları" width="100%" />
      <br />
      <strong>Öne Çıkan 4 Oyuncu — Isı Haritaları</strong>
    </td>
    <td align="center" width="50%">
      <img src="docs/assets/passing_network.png" alt="Takım Pas Ağı" width="100%" />
      <br />
      <strong>Ağırlıklı Takım Pas Ağı (Passing Network)</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/assets/average_positions.png" alt="Ortalama Oyuncu Konumları" width="100%" />
      <br />
      <strong>Ortalama Diziliş Konumları</strong>
    </td>
    <td align="center" width="50%">
      <img src="docs/assets/pass_zones.png" alt="Saha Bölgelerine Göre Pas Dağılımı" width="100%" />
      <br />
      <strong>Saha 3 Bölgesine Göre Başarılı Pas Dağılımı</strong>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/assets/coach_assistant.jpg" alt="Antrenörler İçin Sportation Taktiksel Asistan" width="680" />
  <br />
  <em>Dahili Taktiksel Asistana analiz edilen maç verileri üzerinden topa sahip olma, en çok koşan oyuncular, pas isabeti ve bölge dağılımı hakkında doğrudan soru sorun.</em>
</p>

---

## Takımlar Sportation'ı Nasıl Kullanır? (3 Basit Adım)

```mermaid
flowchart LR
    S1["1. Kulübünü Kişiselleştir\nKulüp Logosu, Forma Renkleri\nve Oyuncu Kadrosunu Ekle"] --> S2["2. Maç Analizi Başlat\nVideo (.mp4), Takip CSV\nveya Tek Tık Demo Seç"]
    S2 --> S3["3. İncele & Dışa Aktar\nIsı Haritaları, Pas Ağları,\nKoşu Mesafesi, Video & Asistan"]
```

1. **Kulübünüzü Kişiselleştirin (`Kulüp & Kadro Stüdyosu`)**: Kulüp logonuzu yükleyin, forma renklerinizi ayarlayın ve kendi takımlarınız ile oyuncu kadronuzu (`#Forma No`, İsim, `GK/DEF/MID/FWD`) kaydedin. Tüm veriler yalnızca sizin bilgisayarınızda (`outputs/workspace/`) gizli tutulur.
2. **Maç Analizini Başlatın (`Yeni Maç Analizi`)**:
   - **Tam Video Modu (CV → ML)**: Maç `.mp4` dosyasını sürükleyip bırakın (veya 2–6 GB maçlar için disk yolunu verin) ve canlı ilerlemeyi takip edin.
   - **Hızlı CSV Modu (GPU Gerektirmez)**: 2B takip CSV'si yükleyip saniyeler içinde tüm analizleri çıkarın.
   - **Tek Tıkla Örnek Maç Demosu**: Kurulum sonrası sentetik maç verisiyle tüm ekranları anında canlı test edin.
3. **Analizleri İnceleyin ve Oyuncuları Eşleştirin (`Maç Paneli`)**: Isı haritaları, pas ağları, ortalama konumlar ve koşu mesafelerini inceleyin; işlenmiş video üzerinde taktiksel işaretçiler ekleyin; CV'nin bulduğu `#1..12` Tracker ID'lerini kadronuzdaki gerçek oyuncularla eşleştirin ve Taktiksel Asistana soru sorun.

---

## Hızlı Kurulum

### Yöntem 1 — Windows Komutsuz Çift-Tık Kurulum (Takımlar & Analistler İçin Önerilen)
1. Depoyu indirin (**Code → Download ZIP** ile klasöre çıkarın veya `git clone https://github.com/SararT97/sportation.git`).
2. **`start_sportation.bat` dosyasına çift tıklayın** — ilk açılışta otomatik olarak `.venv` kurar, **NVIDIA ekran kartınızı algılayıp** CUDA PyTorch yükler, `cv/` + `ml/` + `app/` modüllerini kurar, resmi YOLO ağırlıklarını (`v0.1.0-models`) otomatik indirir ve Sportation Match Analyzer'ı `http://127.0.0.1:8000` adresinde açar!
   - *Opsiyonel PowerShell seçenekleri:* `.\install.ps1 -LightMode` (sadece hızlı CPU/CSV/Demo kurulumu) veya `.\install.ps1 -DesktopWindow` (yerel masaüstü penceresi).

### Yöntem 2 — macOS / Linux Kurulumu
```bash
git clone https://github.com/SararT97/sportation.git
cd sportation
bash ./install.sh          # veya: bash ./install.sh --light --desktop
bash ./start.sh
```

### Yöntem 3 — Geliştiriciler İçin `pip` Kurulumu
```bash
git clone https://github.com/SararT97/sportation.git
cd sportation
pip install -e ./ml -e ./app        # ML + Match Analyzer Arayüzü
pip install -e ./cv                 # Tam CV video takibi (YOLO + PyTorch)
sportation-app                      # Masaüstü penceresi için --desktop, kulüp ağı için --host 0.0.0.0
```

### Yöntem 4 — Docker Compose
```bash
# Hızlı CPU modu (Match Analyzer Arayüzü + ML Analitik + CSV & Örnek Demo)
docker compose up --build

# Tam NVIDIA GPU modu (CV Video Takibi + ML Analitik)
docker compose --profile gpu up --build
```

---

## YOLO Model Ağırlıkları

Eğitilmiş `.pt` dosyaları GitHub'ın 100 MB dosya sınırını aştığı için ayrı dağıtılır:
- Resmi Sportation ağırlıklarını arayüzden (**Modeller & Sistem → Resmi Modelleri İndir**) veya CLI ile indirebilirsiniz:
  ```bash
  sportation-cv download-models --models-dir ./cv/models
  ```
- Ya da kendi eğittiğiniz özel `.pt` model yollarını doğrudan arayüzden veya `.env` dosyasından tanımlayabilirsiniz (bkz. [cv/models/README.md](cv/models/README.md)).
- **NVIDIA GPU Hızlandırma (Opsiyonel TensorRT FP16):** Yerel `.pt` modellerinizi ekran kartınıza özel TensorRT `.engine` formatına derleyebilirsiniz (CUDA üzerinde otomatik algılanır):
  ```bash
  pip install tensorrt onnx onnxslim
  sportation-cv export-models --models-dir ./cv/models --format engine
  ```

---

## Veri, Medya ve Üçüncü Parti Lisans Bildirimi

- **Telifli Yayın Görüntüsü, Veri Seti veya Kulüp Logosu İçermez:** Bu depo ham maç videoları, veri setleri veya üçüncü parti kulüp kadroları dağıtmaz. Yüklediğiniz tüm videolar, kulüp logoları ve kadrolar yalnızca kendi bilgisayarınızda (`outputs/workspace/`) gizli saklanır.
- **Lisans:** Sportation, **GNU Affero General Public License v3.0 (AGPL-3.0)** ile lisanslanmıştır — bkz. [LICENSE](LICENSE). `ultralytics` (AGPL-3.0) dahil tüm üçüncü parti bağımlılıklar kendi lisanslarına tabidir.

---

## Katkıda Bulunma

Katkılarınız memnuniyetle karşılanır! Tüm değişiklikler **Fork → Branch → Pull Request** akışıyla ilerler ve her PR otomatik CI testlerinden ve `.github/CODEOWNERS` üzerinden [@SararT97](https://github.com/SararT97) onayından geçer. Bkz. [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Katkı Sağlayanlar ve Ekip (Contributors)

| Katkı Sağlayan | GitHub | Katkı Alanı |
| :--- | :--- | :--- |
| **SararT97** | [@SararT97](https://github.com/SararT97) | Proje Lideri & Sorumlusu (Maintainer) |
| **Mevlüt Kaya** | [@Kayamev](https://github.com/Kayamev) | Bilgisayarlı Görü (Computer Vision) |
| **Mehmet Gür** | [@mehmettgur](https://github.com/mehmettgur) | Bilgisayarlı Görü (Computer Vision) |
| **Tuana Canal** | [@tuanacanal](https://github.com/tuanacanal) | Bilgisayarlı Görü (Saha / Keypoint Tespiti) |
| **Yusuf Emir Cömert** | [@yusufemircomert](https://github.com/yusufemircomert) | Makine Öğrenmesi, Taktiksel Analitik & RAG |
