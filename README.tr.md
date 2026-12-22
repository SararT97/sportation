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
  <a href="https://github.com/SararT97/sportation/actions/workflows/ci.yml"><img src="https://github.com/SararT97/sportation/actions/workflows/ci.yml/badge.svg" alt="CI Checks"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-Welcome-brightgreen.svg" alt="Katkılar Açık"></a>
  <a href="#h%C4%B1zl%C4%B1-kurulum"><img src="https://img.shields.io/badge/Kurulum-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Docker-528dff.svg" alt="Kurulum"></a>
  <a href="#g%C3%B6rsel-vitrin"><img src="https://img.shields.io/badge/RTX%204090-26%2B%20FPS%20TensorRT%20FP16-51d9c1.svg" alt="TensorRT FP16 Hızı"></a>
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

- **Gerçek Zamanlı Bilgisayarlı Görü Motoru (`cv/`)**: Oyuncu, kaleci, hakem, top (Kalman ROI + sıfır kayıplı `InferenceSlicer` yedeği) ve **gerçek stadyum ölçülerine kalibreli** 32 saha köşesi tespiti (Anfield `101×68 m`, Stamford Bridge `103×67 m`, Recep Tayyip Erdoğan `104×68 m`, RAMS Park `105×68 m`). TensorRT FP16 + tek geçişli önbellekli CLIP + Lab forma rengi eşleme (`TeamTracker`) + sabit `1..12` `StableIDAllocator` + NVENC H.264 ile RTX 4090 üzerinde **tam 1080p `stride=1` ayarında 26+ FPS (gerçek zamandan hızlı)** çalışır.
- **Makine Öğrenmesi & Taktiksel Analitik (`ml/`)**: Stadyum kalibreli koşu mesafeleri, 5 hız bölgesi ve sprint sayıları, topa sahip olma momentum zaman çizelgesi, otomatik kaleci hücum yönü tespiti, ağırlıklı pas ağları, 3 bölge pas dağılımı, takım genişliği/derinliği/kompaktlığı (convex hull m²), savunma hattı yüksekliği, şut & orta tespiti ve taktiksel soru-cevap asistanı.
- **Kulüplere Özel Maç Analiz Stüdyosu (`app/`)**:
  - **Kulüp Merkezi (`#/hub`) & Serbest Analist Modu**: İlk açılışta kulübünüzü seçin; tema renkleri, canlı puan durumu, tüm sezon haftalık fikstürü (tek tıkla video yükleme) ve haftalık performans trend grafiği otomatik gelsin.
  - **Canlı Oyuncu Kadrosu & Tracker ID Eşleştirme**: Takımların güncel kadrolarını internetten otomatik çekip yerel önbellekte saklar (`↻ Güncelle` + `+ Manuel Oyuncu Ekle`) ve gerçek oyuncu küçük resimleriyle eşleştirir.
  - **Yerleşik Stadyum & Saha Ölçüleri Yönetimi**: 98+ hazır stadyum (TFF Süper Lig & 1. Lig ve Avrupa ligleri dahil) + uygulama içinden özel saha/stadyum ekleme, düzenleme ve silme.

---

## Görsel Vitrin

### Match Analyzer Stüdyosu — Canlı Uygulama Ekran Görüntüleri

<p align="center">
  <img src="docs/assets/ui/tactical_replay.png" alt="Yayın Videosuyla Senkron 2B Taktik Replay" width="920" />
  <br />
  <strong>Video ile Senkron 2B Taktik Replay</strong> — <em>İşlenmiş maç videosu ile yan yana çalışan, stadyum ölçülerine kalibreli 2B saha üzerinde convex hull, savunma hattı, hareket izleri, pas okları ve tıklanabilir oyuncu profilleri.</em>
</p>

<table>
  <tr>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/ui/match_overview.png" alt="Maç Paneli Özeti" width="100%" />
      <br />
      <strong>Maç Paneli Özeti</strong><br />
      <sub>Anlık KPI kartları, tıklanabilir Topa Sahip Olma Zaman Çizelgesi, Takım Taktik Şekil Ortalamaları, stadyum kalibrasyon rozeti ve tek tıkla PDF/JSON/CSV dışa aktarma.</sub>
    </td>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/ui/club_hub.png" alt="Canlı Puan Durumu ve Haftalık Fikstürlü Kulüp Merkezi" width="100%" />
      <br />
      <strong>Canlı Kulüp Merkezi &amp; Haftalık Fikstür Takibi</strong><br />
      <sub>Otomatik kulüp teması, canlı lig puan durumu, gerçek stadyum ölçüleri ve sezon boyunca her haftaya tek tıkla video yükleyip analiz bağlama.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/ui/interactive_charts.png" alt="Etkileşimli Isı Haritaları, Pas Ağı ve Savunma Hattı Grafiği" width="100%" />
      <br />
      <strong>Etkileşimli Isı Haritası, Pas Ağı &amp; Takım Şekli</strong><br />
      <sub>Çevrimdışı Apache ECharts 5 ile zaman aralığı kaydırıcılı ısı haritaları, tıklanabilir oyuncu pas ağı ve dakika dakika savunma hattı yüksekliği.</sub>
    </td>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/ui/players_squad.png" alt="Gerçek Oyuncu Küçük Resimleri ve Canlı Kadro Eşleştirme" width="100%" />
      <br />
      <strong>Oyuncular, Gerçek Küçük Resimler &amp; Canlı Kadro Eşleme</strong><br />
      <sub>İnternetten otomatik çekilen kadroların CV Tracker ID'leri ile eşlenmesi; koşu mesafesi, ort./maks. hız, sprint, pas isabeti ve ikili radar karşılaştırması.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/ui/analyze_wizard.png" alt="3 Adımlı Yerel Maç Analizi Sihirbazı" width="100%" />
      <br />
      <strong>3 Adımlı Yerel Maç Analizi Sihirbazı</strong><br />
      <sub>Ülke → Lig → Takım kataloğu, otomatik forma çakışması tespiti, kayıtlı stadyum ölçü seçici (düzenlenebilir), damlalık renk seçici ve kalite ön ayarları.</sub>
    </td>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/coach_assistant.jpg" alt="Antrenörler İçin Sportation Taktiksel Asistan" width="100%" />
      <br />
      <strong>Taktiksel Maç Asistanı (Çevrimdışı + Opsiyonel LLM)</strong><br />
      <sub>Analiz edilen gerçek maç metrikleri üzerinden topa sahip olma, en çok koşanlar, pas isabeti ve bölge dağılımı sorularını tıklanabilir <code>#oyuncu</code> bağlantılarıyla yanıtlar.</sub>
    </td>
  </tr>
</table>

<details>
<summary><strong>Yüksek Çözünürlüklü Dışa Aktarılabilir Taktik Grafikleri (PNG Galerisini Aç)</strong></summary>
<br />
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
</details>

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
