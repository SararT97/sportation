# Sportation

<p align="center">
  <strong>Modüler Bilgisayarlı Görü (CV) ve Makine Öğrenmesi (ML) Tabanlı Futbol Analitik Platformu</strong>
</p>

<p align="center">
  🇬🇧 <a href="README.md">English</a> | 🇹🇷 <strong>Türkçe</strong>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-AGPL--3.0-blue.svg" alt="Lisans: AGPL-3.0"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg" alt="Katkılar Açık"></a>
  <a href="docs/ROADMAP.md"><img src="https://img.shields.io/badge/Durum-Aktif%20Yeniden%20Yap%C4%B1land%C4%B1rma-orange.svg" alt="Durum"></a>
</p>

---

## Proje Özeti

**Sportation**, 1–2 yıllık araştırma ve geliştirme çalışmasının ürünü olan açık kaynaklı bir futbol video ve takip (tracking) analitik platformudur. Maç videolarını yapılandırılmış 2B saha koordinatlarına, fiziksel performans metriklerine, taktiksel görselleştirmelere ve doğal dil destekli taktiksel soru-cevap (RAG) çıktılarına dönüştürür.

Depo modüler bir monorepo yapısıyla tasarlanmıştır:
- **`cv/` — Bilgisayarlı Görü (Computer Vision) Hattı**: Oyuncu, kaleci, hakem, top ve saha köşe/çizgi (keypoint) tespiti; homografi ile 2B saha düzlemine projeksiyon; takım sınıflandırması (CLIP + HSV + UMAP/KMeans); takım bazlı çoklu nesne takibi (ByteTrack); Kalman filtresiyle top takibi; gerçek dünya hız ve mesafe hesaplaması.
- **`ml/` — Makine Öğrenmesi ve Taktiksel Analitik**: Pas tespiti, şut ve orta tespiti, topa sahip olma analizi, koşu mesafesi hesaplamaları, ısı haritaları (heatmaps), pas ağları, ortalama pozisyonlar, Kloppy entegrasyonu ve opsiyonel RAG tabanlı taktiksel soru-cevap sistemi.
- **`rl/` — Pekiştirmeli Öğrenme *(Planlanan — Faz 3)***: Taktiksel simülasyon ve karar alma modülleri, CV ve ML modülleri kararlı hale getirildikten sonra sonraki fazda entegre edilecektir.

> **Güncel Geliştirme Durumu:** Depo altyapısı kurulmuştur; ilk herkese açık `v0.1.0` sürümü öncesinde `cv/` ve `ml/` modülleri baştan modülerleştirilip temizlenmektedir. Detaylar için [docs/ROADMAP.md](docs/ROADMAP.md) dosyasına göz atabilirsiniz.

---

## Sistem Mimarisi

```mermaid
flowchart LR
    V["Maç Videosu\n(Kullanıcı Tarafından Sağlanır)"] --> CV["cv/\nTespit, Homografi,\nTakım ID ve Takip"]
    CV -->|"Yapılandırılmış Takip CSV\n(2B Saha Koordinatları)"| ML["ml/\nPas/Şut/Topa Sahip Olma,\nIsı Haritası ve RAG"]
    CV -.->|"Planlanan (Gelecek Faz)"| RL["rl/\nReinforcement Learning"]
    ML -.->|"Planlanan (Gelecek Faz)"| RL
```

Modül sınırları ve veri kontratı için [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) dosyasına bakabilirsiniz.

---

## Depo Yapısı

```text
Sportation/
├── .github/                # CODEOWNERS, PR/Issue şablonları, CI iş akışı
├── cv/                     # Bilgisayarlı Görü modülü (tespit, homografi, takip)
│   └── models/             # Yerel model ağırlıkları klasörü (Git dışı; bkz. cv/models/README.md)
├── ml/                     # Makine Öğrenmesi, analitik, görselleştirme ve RAG
│   └── data/               # Yerel takip CSV klasörü (Git dışı; bkz. ml/data/README.md)
├── docs/                   # Mimari ve proje yol haritası
├── .env.example            # Ortam değişkeni şablonu (.env kesinlikle commit edilmez)
├── CONTRIBUTING.md         # Katkı rehberi ve PR onay süreci
├── CODE_OF_CONDUCT.md      # Topluluk davranış kuralları
├── SECURITY.md             # Güvenlik açığı bildirim politikası
├── LICENSE                 # GNU AGPL-3.0 Lisansı
├── README.md               # İngilizce ana dokümantasyon
└── README.tr.md            # Türkçe dokümantasyon
```

---

## Başlangıç

1. **Depoyu klonlayın**
   ```bash
   git clone https://github.com/SararT97/Sportation.git
   cd Sportation
   ```

2. **Ortam değişkenlerini ayarlayın**
   ```bash
   cp .env.example .env
   ```
   `.env` dosyasını yerel model yollarınız ve opsiyonel LLM API anahtarlarınız (`GEMINI_API_KEY` / `OPENAI_API_KEY`) ile doldurun. **`.env` dosyasını asla commit etmeyin.**

3. **Modül kurulum rehberlerini inceleyin**
   - Bilgisayarlı Görü (CV): [cv/README.md](cv/README.md)
   - Makine Öğrenmesi ve Analitik (ML): [ml/README.md](ml/README.md)

---

## Veri, Medya ve Üçüncü Parti Lisans Bildirimi

- **Telifli Yayın Görüntüsü veya Veri Seti İçermez:** Bu depo maç videoları, videolardan kesilmiş ham kareler (frame) veya telifli yayın veri setleri **dağıtmaz**. Kullanıcılar kendi yasal/lisanslı maç videolarını ve veri setlerini sağlamalıdır.
- **Model Ağırlıkları:** Eğitilmiş model ağırlıkları (`.pt`, `.onnx` vb.) Git sürüm kontrolü dışında tutulur. Beklenen model arayüzleri için [cv/models/README.md](cv/models/README.md) dosyasına bakın.
- **Lisans:** Sportation, **GNU Affero General Public License v3.0 (AGPL-3.0)** altında lisanslanmıştır — bkz. [LICENSE](LICENSE). Üçüncü parti kütüphaneler (AGPL-3.0 lisanslı `ultralytics` YOLO dahil) kendi lisans koşullarına tabidir.

---

## Katkıda Bulunma

Dışarıdan geliştirici katkılarına açığız! Tüm katkılar **Fork → Branch → Pull Request** akışıyla kabul edilir ve `main` dalına birleştirilmeden önce depo sorumlusu ([@SararT97](https://github.com/SararT97)) tarafından incelenip onaylanır.

Issue veya Pull Request açmadan önce lütfen [CONTRIBUTING.md](CONTRIBUTING.md) rehberini okuyun.

---

## Katkı Sağlayanlar ve Ekip (Contributors)

Sportation aşağıdaki ekibin ortak çalışmasıyla geliştirilmiştir:

| Katkı Sağlayan | GitHub | Katkı Alanı |
| :--- | :--- | :--- |
| **SararT97** | [@SararT97](https://github.com/SararT97) | Proje Lideri & Sorumlusu (Maintainer) |
| **Mevlüt Kaya** | [@Kayamev](https://github.com/Kayamev) | Bilgisayarlı Görü (Computer Vision) |
| **Mehmet Gür** | [@mehmettgur](https://github.com/mehmettgur) | Bilgisayarlı Görü & RL |
| **Tuana Canal** | [@tuanacanal](https://github.com/tuanacanal) | Bilgisayarlı Görü (Saha / Keypoint Tespiti) |
| **Yusuf Emir Cömert** | [@yusufemircomert](https://github.com/yusufemircomert) | Makine Öğrenmesi, Taktiksel Analitik & RAG |

*Sportation'ın geliştirilmesine katkı sunan herkese teşekkürler.*
