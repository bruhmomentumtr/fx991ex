# FX-991EX Omni Studio

**Casio fx-991EX ClassWiz + Photomath + WolframAlpha — Hepsi Bir Arada Masaüstü Bilimsel Hesap Makinesi & Sembolik Matematik Stüdyosu**

[![CI & Cross-Platform Build](https://github.com/bruhmomentumtr/fx991ex/actions/workflows/build.yml/badge.svg)](https://github.com/bruhmomentumtr/fx991ex/actions/workflows/build.yml)

---

## Özellikler

- **Akıllı Hesapla (Gerçek 2D Kitap Editörü + Photomath + WolframAlpha Modu)**
  - **2D Doğal Kitap Ekranı (Casio Natural-V.P.A.M. / Photomath Kutucuk Mantığı)**: Kesir (`a/b`), karekök (`√□`), n. kök (`ⁿ√□`), üs (`x^□`), tabanlı logaritma (`log□(□)`), mutlak değer (`|□|`), türev (`d/dx`), belirli/belirsiz integral (`∫ₐᵇ`, `∫ dx`), limit (`lim`), toplam/çarpım (`∑`, `∏`) ve matris (`[2×2]`, `[3×3]`) şablonlarına **tıklayın, boş kutucukların içine doğrudan yazın**!
  - **Canlı Çöz (Photomath Modu)** & **"Ne Yapalım?" Tek Tık Aksiyonları**: Kutucukları doldurduğunuz anda otomatik çözer; `x` içeren ifadelerde tek tıkla **Çöz (= 0)**, **Çarpanlara Ayır**, **Türev Al**, **İntegral Al**, **Grafik Çiz**, **Sadeleştir** butonları sunar
  - **Çift Yönlü LaTeX Çubuğu**: Görsel editörde yazdığınız formülün canlı LaTeX çıktısını görün/kopyalayın veya doğrudan LaTeX yapıştırıp düzenlenebilir 2D kutucuklara çevirin
  - **Etkileşimli Casio fx-991EX ClassWiz Tuş Takımı + 4 Yönlü D-Pad (`▲ ▼ ◄ ► ⇥`)**: Fareyle veya ok tuşlarıyla pay/payda ve integral sınırları arasında kolayca gezinin (`SHIFT`, `ALPHA`, `S⇔D`, `FACT`, `DEG/RAD/GRAD`, `NORM/FIX/SCI/ENG`)
  - **WolframAlpha tarzı evrensel sorgu çubuğu**: `120 km/h to m/s`, `molar mass H2SO4`, `ode y'' + 4*y = 0` gibi doğal sorguları da anında çözer
  - **Photomath tarzı Adım Adım Çözüm**: Her adım numaralı kartlar ve LaTeX formülleriyle açıklanır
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
2. Şu platformlar için hazır paketler üretip Actions Artifacts (ve etiketlerde GitHub Release) olarak yayınlar:
   - **Windows (x64):** `FX991EX-Omni-windows-x64.zip` (`FX991EX-Omni.exe`)
   - **Linux (x64):** `FX991EX-Omni-linux-x64.tar.gz`
   - **macOS (arm64):** `FX991EX-Omni-macos-arm64.zip` (`FX991EX-Omni.app`)
   - **Raspberry Pi 64-bit (`arm64` — Pi 3 / 4 / 5 / Zero 2 W):** `FX991EX-Omni-rpi-arm64.tar.gz`
   - **Raspberry Pi 32-bit (`armv6` — Pi Zero / Pi 1 / Pi 2 / Pi 3 / Pi 4):** `FX991EX-Omni-rpi-armv6.tar.gz` (`Tag_CPU_arch: v6` ELF doğrulamalı)
   - **Raspberry Pi OS / Debian Paketi (`.deb` — ARMv6 / ARMv7 / ARM64 / x64):** `fx991ex-omni_1.0.0_all.deb`

### Raspberry Pi Kurulumu (Pi Zero / Pi 1 ARMv6 dahil)

Özellikle **512 MB RAM'li Raspberry Pi Zero / Pi 1** cihazlarda sistemin kendi yerel ARMv6 Qt6/NumPy/SciPy paketlerini kullanan `.deb` paketi en hızlı açılış ve en düşük bellek kullanımını sağlar:

```bash
sudo apt update
sudo apt install ./fx991ex-omni_1.0.0_all.deb
fx991ex-omni
```

Veya kurulum gerektirmeyen tek dosya ikili (standalone binary) kullanmak için:

```bash
# 32-bit Raspberry Pi OS (ARMv6 — Pi Zero / 1 / 2 / 3 / 4, düşük RAM dostu onedir):
tar -xzf FX991EX-Omni-rpi-armv6.tar.gz && ./FX991EX-Omni/FX991EX-Omni

# 64-bit Raspberry Pi OS (ARM64 — Pi 3 / 4 / 5 / Zero 2 W):
tar -xzf FX991EX-Omni-rpi-arm64.tar.gz && ./FX991EX-Omni
```
