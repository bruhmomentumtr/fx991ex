# FX-991EX Omni Studio

**Casio fx-991EX ClassWiz + Photomath + WolframAlpha — Hepsi Bir Arada Masaüstü Bilimsel Hesap Makinesi & Sembolik Matematik Stüdyosu**

[![CI & Cross-Platform Build](https://github.com/bruhmomentumtr/fx991ex/actions/workflows/build.yml/badge.svg)](https://github.com/bruhmomentumtr/fx991ex/actions/workflows/build.yml)

---

## Özellikler

- **Akıllı Hesapla (ClassWiz + Photomath + WolframAlpha Modu)**
  - Etkileşimli **Casio fx-991EX ClassWiz tuş takımı** (`SHIFT`, `ALPHA`, `S⇔D`, `ENG`, `FACT`, `° ′ ″`, `Ans`, `PreAns`, `A–F`, `M`, `DEG/RAD/GRAD`, `NORM/FIX/SCI/ENG`)
  - **Doğal Görünüm (Natural Textbook Display)** — çevrimdışı, sıfır TeX kurulumu gerektiren yüksek çözünürlüklü LaTeX matematik işleme
  - **WolframAlpha tarzı evrensel sorgu çubuğu**: tek satıra istediğinizi yazın:
    - `x^2 - 5x + 6 = 0` (Denklem çözümü + kök grafiği)
    - `türev x^3 * sin(x)` veya `diff x^3 * sin(x)`
    - `integrate sin(x) from 0 to pi` (Belirli integral + taralı alan grafiği)
    - `limit (sin(x))/x as x->0` (L'Hôpital tespiti ile adım adım)
    - `ode y'' + 4*y = 0` (Adi diferansiyel denklem)
    - `120 km/h to m/s`, `100 F to C` (Doğal dil birim dönüşümü)
    - `mol kütlesi H2SO4` veya `molar mass CuSO4·5H2O` (Kimya mol kütlesi)
    - `det [[1,2],[3,4]]`, `eigen [[2,1],[1,2]]` (Hızlı matris işlemleri)
    - `prime factors 2520` (Asal çarpanlara ayırma)
  - **Photomath tarzı Adım Adım Çözüm**: her adım numaralı kartlar ve LaTeX formülleriyle açıklanır
- **Denklem, Polinom, Lineer Sistem, Eşitsizlik & ODE Stüdyosu**
  - 6. dereceye kadar polinom kökleri, diskriminant, tepe/ekstremum noktaları ve grafik
  - 6 bilinmeyene kadar lineer denklem sistemleri (adım adım Gauss-Jordan RREF satır işlemleri)
  - Eşitsizlik çözüm kümesi, ODE çözücü ve Casio `SHIFT+SOLVE` Newton-Raphson sayısal çözücü
- **Kalkülüs & Analiz Stüdyosu**: 1–12. mertebe türev, belirsiz/belirli integral, limit, Taylor/Maclaurin serisi, `∑` / `∏`, Laplace & Ters Laplace dönüşümü, basit kesirler
- **Grafik & Tablo Modu**: 2D (`f(x)`, `g(x)` + Casio değer tablosu ve CSV dışa aktarma), Polar, Parametrik ve 3D Yüzey (`z = f(x, y)`)
- **Matris (6×6) & Vektör (2D/3D)**: Determinant, ters matris, RREF, rank, iz, özdeğer/özvektör, LU, SVD, iç/dış çarpım, açı, izdüşüm
- **İstatistik & Olasılık Dağılımları**: 1-Değişken istatistik + histogram, 6 farklı regresyon modeli ($R^2$, tahmin, grafik), Normal / Binom / Poisson / Student-t / Chi-Square dağılımları
- **Kompleks Sayılar & Base-N Programcı Modu**: `a+bi ↔ r∠θ`, De Moivre $n$. kökler + Argand düzlemi, 8/16/32/64-bit DEC/HEX/BIN/OCT, bitsel operatörler ve IEEE-754 Float32/Float64 bit çözümleyici
- **Elektronik Tablo (Spreadsheet)**: `=SUM(A1:A10)`, `=AVG(...)`, `=STDEV(...)`, hücre formülleri ve CSV içe/dışa aktarma
- **47 CODATA Fiziksel Sabit, Birim Dönüştürücü, 118 Element Periyodik Tablo & Elektronik/Finans Araçları**
- **Çift Dil (Türkçe / English)**, **Karanlık & Aydınlık Tema**, **Kalıcı Geçmiş & Markdown Dışa Aktarma**

---

## Kurulum & Çalıştırma (Geliştirici)

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
python run.py
```

## Testler & Yerel Build

```bash
pip install -r requirements-dev.txt
ruff check src tests run.py
pytest -v

# Tek dosya masaüstü uygulaması oluşturma:
pyinstaller --clean --noconfirm fx991ex.spec
```

## Hazır İndirilebilir Build (GitHub Actions)

Her `main` güncellemesinde ve `v*` etiketinde GitHub Actions otomatik olarak:
1. `ruff` kod kalitesi kontrolü ve `pytest` (CAS + GUI offscreen) testlerini çalıştırır.
2. **Windows (`.exe`)**, **Linux (binary `.tar.gz`)** ve **macOS (`.app.zip`)** sürümlerini derleyip Actions Artifacts (ve etiketlerde GitHub Release) olarak yayınlar.
