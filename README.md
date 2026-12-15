# Node Sensor Level Air Tandon Hemat Energi (ESP32 + HC-SR04)

> **Tugas Final Sistem Tertanam — Node Sensor Hemat Energi (Alternatif C: Level Air Tandon)**  
> **Penulis:** Yoga Andreas Hutajulu (`5024241021`) — Departemen Teknik Komputer, Institut Teknologi Sepuluh Nopember  
> **Platform:** ESP32 DevKit (`Arduino-ESP32 Core 3.x`) • **Sensor:** Ultrasonik HC-SR04 (`Pulsa ECHO + Hardware Timer 1 MHz`)  
> **Video Demo:** [Tonton Video Demo di Google Drive](https://drive.google.com/file/d/1JaNgjt7N3I0ANJljkg9jJiGPbEyBuSMv/view?usp=sharing) • **Makalah IEEE:** [PDF](paper/makalah_ieee.pdf) | [Word (.docx)](paper/makalah_ieee.docx) | [LaTeX (.tex)](paper/makalah_ieee.tex)

Node sensor level air tandon berbasis **ESP32 (Arduino-ESP32 Core 3.x)** dan sensor ultrasonik **HC-SR04** yang memadukan **Deep-Sleep (2 menit)** dan **Light-Sleep (±60 ms antar-ping)** untuk menekan konsumsi daya, dilengkapi pengukuran pulsa `ECHO` berbasis **Hardware Timer (`gptimer`)**, **filter median 5 sampel**, pengukuran arus tiap fase dengan multimeter digital seri, serta perhitungan umur baterai **2000 mAh**.

---

## 1. Struktur Repositori

```text
FP-Embedded-Systems/
├── README.md                              # Laporan lengkap, analisis daya, dan dokumentasi proyek
├── assets/
│   └── rangkaian_level_air.jpeg           # Dokumentasi perakitan rangkaian & pengukuran multimeter
├── data/
│   └── power_measurements.csv             # Dataset arus & durasi aktual tiap fase
├── logs/
│   └── serial_monitor_siklus5.txt         # Arsip output asli Serial Monitor (Siklus #5)
├── paper/
│   ├── makalah_ieee.pdf                   # Makalah format IEEE 2-kolom siap cetak/kumpul
│   ├── makalah_ieee.docx                  # Makalah format IEEE versi Microsoft Word (editable)
│   ├── makalah_ieee.tex                   # Source LaTeX IEEEtran (siap kompilasi/Overleaf)
│   ├── fig_arsitektur_siklus.png          # Gambar 2: Diagram blok perangkat keras & siklus tidur
│   └── fig_analisis_daya.png              # Gambar 3: Grafik perbandingan arus & umur baterai
├── scripts/
│   ├── hitung_baterai.py                  # Skrip verifikasi filter median & perhitungan umur baterai 2000 mAh
│   ├── generate_figures.py                # Skrip pembangkit grafik & diagram resolusi 300 DPI
│   └── generate_ieee_docx.py              # Skrip pembangkit dokumen Word format IEEE
└── src/
    ├── level_air_tandon/
    │   └── level_air_tandon.ino           # Source code utama / produksi (Alternatif C: 60 ms Light-Sleep, 2 menit Deep-Sleep)
    └── demo_ukur_arus/
        └── demo_ukur_arus.ino             # Source code demo & pengujian arus 3 fase (5s Aktif -> 5s Light -> 5s Deep)
```

---

## 2. Rangkaian & Dokumentasi Hardware

### Dokumentasi Perakitan & Pengukuran

![Rangkaian Node Sensor Level Air Tandon ESP32 + HC-SR04 dengan Baterai 18650 2S, Step-Down LM2596, dan Multimeter Digital DT-830B](assets/rangkaian_level_air.jpeg)

*Perakitan di breadboard: ESP32 DevKit, sensor ultrasonik HC-SR04, pembagi tegangan resistor metal film (`1 kΩ` & `2 kΩ`) pada jalur `ECHO`, suplai baterai Li-Ion 18650 2S melalui modul step-down DC-DC LM2596 (`5,0 V`), serta multimeter digital `DT-830B` terpasang seri pada jalur catu daya.*

### Daftar Komponen

| No | Komponen | Jumlah | Fungsi |
|---:|---|---:|---|
| 1 | ESP32 DevKit (30/38-pin) | 1 | Mikrokontroler utama (`Arduino-ESP32 Core 3.x`, CPU `80 MHz`) |
| 2 | Sensor Ultrasonik HC-SR04 | 1 | Pengukur jarak permukaan air tandon (`40 kHz`) |
| 3 | Resistor `1 kΩ` & `2 kΩ` (metal film) | 1 set | Pembagi tegangan pin `ECHO` (`5 V → 3,33 V`) agar aman bagi GPIO ESP32 |
| 4 | Breadboard & Kabel Jumper | 1 set | Media perakitan dan interkoneksi rangkaian |
| 5 | Baterai Li-Ion 18650 2S + Step-Down LM2596 | 1 set | Catu daya stabil `5,0 V` saat pengukuran arus tanpa USB |
| 6 | Multimeter Digital (`DT-830B`) | 1 | Pengukuran arus seri pada skala `DCA 200m` & `DCA 20m` |

### Tabel Koneksi Pin (Wiring)

| Pin / Modul | Terhubung ke ESP32 | Keterangan |
|---|---|---|
| Suplai `5,0 V` (Step-Down `OUT+`) | `VIN` (`5V`) ESP32 & `VCC` HC-SR04 | Saat ukur arus, multimeter dipasang **seri** sebelum percabangan `VIN` + `VCC` dan kabel USB dicabut. |
| Ground (`OUT-`) | `GND` ESP32 & `GND` HC-SR04 | Ground bersama (*common ground*). |
| `TRIG` HC-SR04 | `GPIO 26` | Langsung (sinyal logika `3,3 V` terbaca `HIGH` oleh HC-SR04). |
| `ECHO` HC-SR04 | `GPIO 27` **via Voltage Divider** | `ECHO → R1 (1 kΩ) → GPIO 27 → R2 (2 kΩ) → GND` menghasilkan tegangan aman `3,33 V`. |

```text
Pembagi Tegangan Pin ECHO:
HC-SR04 ECHO (5V) ────[ R1: 1 kΩ ]────┬────► ESP32 GPIO 27 (maks 3,33V)
                                      │
                                 [ R2: 2 kΩ ]
                                      │
                                     GND

Pemasangan Multimeter Seri (Kabel USB Dilepas):
Baterai 18650 2S ──► LM2596 (5V) ──► [Probe Merah mA] DT-830B [Probe Hitam COM] ──┬──► ESP32 VIN
                                                                                   └──► HC-SR04 VCC
```

> [!IMPORTANT]
> Saat mengukur arus tiap fase dengan multimeter `DT-830B`, kabel USB ke laptop **harus dilepas** agar seluruh arus node melewati multimeter. Gunakan skala **`DCA 200m`** untuk fase **Aktif** (skala `DCA 20m` akan menampilkan `1` / *over-range* karena arus `> 20 mA`) dan skala **`DCA 20m`** untuk fase **Light-Sleep** serta **Deep-Sleep** agar presisi hingga 2 angka desimal.

---

## 3. Arsitektur Perangkat Lunak & Alasan Sleep

### A. Pengukuran Pulsa `ECHO` dengan Hardware Timer (`Arduino-ESP32 Core 3.x`)

Alih-alih menggunakan `pulseIn()` yang berbasis *busy-polling* lunak, `src/level_air_tandon/level_air_tandon.ino` mengukur lebar pulsa `ECHO` dengan **Hardware Timer 1 MHz (`1 tick = 1 µs`)** memakai API baru **Arduino-ESP32 Core 3.x** (`gptimer`):

- `timerBegin(1000000)` → alokasi timer beresolusi `1 µs`.
- `timerAttachInterrupt()` + `timerAlarm(echoTimer, 30000, false, 0)` → *one-shot timeout* `30 ms` (`~514 cm`, di atas batas maksimal `400 cm` HC-SR04) agar sistem tidak pernah *hang* bila pantulan hilang.
- `attachInterrupt(digitalPinToInterrupt(PIN_ECHO), onEchoChange, CHANGE)` → ISR ber-atribut `IRAM_ATTR` mencatat timestamp tepi naik (*rising*) dan tepi turun (*falling*) via `timerRead(echoTimer)`.
- `timerStop()` dan `timerEnd()` dipanggil sebelum `esp_light_sleep_start()` agar peripheral `GPTimer` tidak menahan *power management lock* saat masuk mode tidur.

Konversi jarak dan tinggi air:

```math
d_{\text{cm}} = \frac{t_{\text{ECHO}}\ (\mu\text{s}) \times 0.0343}{2}, \qquad h_{\text{air}} = \text{clamp}\!\left(H_{\text{tandon}} - d_{\text{median}},\ 0,\ H_{\text{tandon}} - H_{\text{offset}}\right)
```

### B. Alasan Pemakaian Deep-Sleep dan Light-Sleep

1. **Light-Sleep (`esp_light_sleep_start`) — Jeda wajib `±60 ms` antar-ping (`4 × 60 ms = ~240,65 ms`):**
   - Datasheet HC-SR04 mensyaratkan jeda minimal **60 ms** antar-trigger agar gelombang gema ultrasonik `40 kHz` dari ping sebelumnya meredam sepenuhnya dan tidak menimbulkan *crosstalk* (*phantom echo*).
   - Pengambilan **5 sampel + filter median** diperlukan untuk meredam *glitch* maupun riak permukaan air.
   - Menggunakan `delay(60)` membuat CPU tetap aktif pada **`34,30 mA`**, sedangkan **Deep-Sleep** tidak cocok untuk jeda `60 ms` karena waktu *cold boot* (`~170–300 ms`) lebih lama daripada jeda tidurnya dan menghapus array sampel di RAM.
   - Dengan **Light-Sleep**, RAM dan konteks eksekusi tetap terjaga, waktu bangun `< 3 ms`, dan konsumsi arus pada jeda antar-ping turun **85,3%** (`34,30 mA → 5,05 mA`).

2. **Deep-Sleep (`esp_deep_sleep_start`) — Jeda `2 menit` (`120 s`) antar-siklus:**
   - Level air tandon berubah secara lambat (skala menit hingga jam), sehingga pemantauan setiap `120 detik` sudah memadai.
   - Karena durasi tidur (`120 s`) jauh melampaui *overhead* boot (`~0,17 s`), mematikan CPU, RAM utama, dan periferal digital lewat **Deep-Sleep** menekan arus hingga **`3,10 mA`** (**-91,0%** dari fase aktif).
   - Informasi ringkas antar-siklus (`bootCount`, `hasLastReading`, `lastWaterHeightCm`) dipertahankan di RTC slow memory menggunakan `RTC_DATA_ATTR`.

3. **Optimasi Daya Tambahan:**
   - Frekuensi CPU diturunkan dari `240 MHz` ke **`80 MHz`** (`setCpuFrequencyMhz(80)`), sementara modul **Wi-Fi** dan **Bluetooth** tidak pernah diinisialisasi.
   - Tersedia dukungan opsional *power-gating* (`USE_POWER_GATING`) untuk memutus `VCC` HC-SR04 saat Deep-Sleep jika ditambahkan saklar MOSFET/transistor eksternal.

---

## 4. Hasil Pengujian Sensor (Serial Monitor Aktual — Siklus #5)

Cuplikan hasil eksekusi aktual mode produksi (`src/level_air_tandon/level_air_tandon.ino`) yang tersimpan di [`logs/serial_monitor_siklus5.txt`](logs/serial_monitor_siklus5.txt):

```text
==================================================
  NODE LEVEL AIR TANDON (Alt. C) | Siklus #5
  CPU: 80 MHz | Sumber Bangun: TIMER (Bangun dari Deep-Sleep)
==================================================
  Ping 1/5 : ECHO =     0 us | [INVALID / TIMEOUT]
  Ping 2/5 : ECHO = 11266 us | Jarak = 193.21 cm [OK]
  Ping 3/5 : ECHO = 11271 us | Jarak = 193.30 cm [OK]
  Ping 4/5 : ECHO =   650 us | Jarak =  11.15 cm [OK]
  Ping 5/5 : ECHO = 11272 us | Jarak = 193.31 cm [OK]
--------------------------------------------------
  Sampel Valid   : 4 / 5
  Jarak Median   : 193.25 cm (dari sensor ke permukaan air)
  Tinggi Air     : 0.00 cm / 90.0 cm
  Persentase Isi : 0.0 %
  Status Tandon  : KRITIS / HAMPIR KOSONG
  Perubahan      : +0.00 cm sejak siklus lalu
--------------------------------------------------
  Durasi Aktif (di setup)      : 156.35 ms
  Total Aktif (termasuk boot)  : 170.38 ms
  Durasi Fase Light-Sleep      : 240.65 ms (4 x 60 ms)
  Durasi Fase Deep-Sleep       : 120 s (2 menit)
  >> Masuk Deep-Sleep 2 menit sekarang...
==================================================
```

> [!TIP]
> **Bukti Efektivitas Filter Median & Timeout Timer pada Data Nyata:**
> - **Ping 1 (`0 µs`):** Tidak menerima pantulan dan ditangani aman oleh *one-shot timeout* `30 ms` Hardware Timer tanpa menggantung program.
> - **Ping 4 (`11,15 cm`):** Terjadi *glitch/outlier* pantulan singkat. Jika memakai **rata-rata biasa**, hasil 4 sampel valid akan meleset jauh menjadi **`147,74 cm`** (galat **`45,51 cm`**). Dengan **filter median**, nilai *outlier* tereliminasi sehingga jarak tetap akurat di **`193,25 cm`** (selisih `< 0,1 cm` terhadap 3 sampel konsisten `193,21–193,31 cm`).
> - Pada pengujian bangku ini sensor diarahkan ke bidang berjarak `~193 cm` (`> TANK_HEIGHT_CM = 100 cm`), sehingga fungsi `constrain()` menjaga keluaran tetap aman di `0,00 cm / 90,0 cm` (`KRITIS / HAMPIR KOSONG`).

---

## 5. Pengukuran Arus Tiap Fase & Perhitungan Umur Baterai 2000 mAh

### A. Hasil Pengukuran Arus & Durasi Aktual

Arus tiap fase diukur dengan **multimeter digital `DT-830B`** secara seri menggunakan sketch [`src/demo_ukur_arus/demo_ukur_arus.ino`](src/demo_ukur_arus/demo_ukur_arus.ino) (masing-masing fase ditahan `5 detik` dengan penanda kedipan LED sebelum pengukuran dan LED padam selama pengukuran), sedangkan durasi aktual diambil dari log Serial Monitor Siklus #5 ([`data/power_measurements.csv`](data/power_measurements.csv)):

| Fase Operasi | Skala Multimeter | Arus Terukur ($I$) | Penghematan vs Aktif | Durasi Aktual ($t$) | Muatan per Siklus ($Q = I \cdot t$) | Porsi Energi |
|---|---:|---:|---:|---:|---:|---:|
| **1. Aktif** (Boot + 80 MHz + 5× ping + Serial) | `DCA 200m` | **`34,30 mA`** | — | **`170,38 ms`** (`0,17038 s`) | `5,8440 mA·s` | `1,54%` |
| **2. Light-Sleep** (4× jeda `±60 ms` antar-ping) | `DCA 20m` | **`5,05 mA`** | **-85,3%** | **`240,65 ms`** (`0,24065 s`) | `1,2153 mA·s` | `0,32%` |
| **3. Deep-Sleep** (Jeda `2 menit` antar-siklus) | `DCA 20m` | **`3,10 mA`** | **-91,0%** | **`120.000,00 ms`** (`120,0 s`) | `372,0000 mA·s` | `98,14%` |
| **Total 1 Siklus** | — | — | — | **`120.411,03 ms`** (`120,411 s`) | **`379,0593 mA·s`** | **`100,00%`** |

### B. Perhitungan Arus Rata-rata & Umur Baterai `2000 mAh`

Total periode 1 siklus:

```math
T_{\text{siklus}} = t_{\text{aktif}} + t_{\text{light}} + t_{\text{deep}} = 0.17038 + 0.24065 + 120.00000 = 120.41103\text{ s}
```

Arus rata-rata ($I_{\text{avg}}$):

```math
\begin{aligned}
I_{\text{avg}} &= \frac{(I_{\text{aktif}} \cdot t_{\text{aktif}}) + (I_{\text{light}} \cdot t_{\text{light}}) + (I_{\text{deep}} \cdot t_{\text{deep}})}{T_{\text{siklus}}} \\[6pt]
&= \frac{(34.30 \times 0.17038) + (5.05 \times 0.24065) + (3.10 \times 120.00000)}{120.41103} \\[6pt]
&= \frac{5.8440 + 1.2153 + 372.0000}{120.41103} = \frac{379.0593}{120.41103} \approx 3.1480\text{ mA}
\end{aligned}
```

Estimasi umur baterai **`2000 mAh`**:

```math
\begin{aligned}
\text{Umur Ideal (100\%)} &= \frac{2000\text{ mAh}}{3.1480\text{ mA}} \approx 635.3\text{ jam} \approx 26.5\text{ hari} \\[6pt]
\text{Umur Efektif (80\%)} &= \frac{2000 \times 0.8\text{ mAh}}{3.1480\text{ mA}} = \frac{1600\text{ mAh}}{3.1480\text{ mA}} \approx 508.3\text{ jam} \approx 21.2\text{ hari}
\end{aligned}
```

### C. Perbandingan Skenario & Analisis Sensitivitas

Seluruh angka di bawah diverifikasi menggunakan [`scripts/hitung_baterai.py`](scripts/hitung_baterai.py):

| Skenario (Baterai `2000 mAh`) | $I_{\text{avg}}$ | Umur Ideal (`100%`) | Umur Efektif (`80%`) | Catatan |
|---|---:|---:|---:|---|
| **1. Tanpa Sleep (Always Active)** | `34,3000 mA` | `58,3 jam` (`2,4 hari`) | `46,6 jam` (`1,9 hari`) | Baseline aktif terus-menerus |
| **2. Deep-Sleep Saja (`delay(60)` antar-ping)** | `3,2065 mA` | `623,7 jam` (`26,0 hari`) | `499,0 jam` (`20,8 hari`) | Jeda `4 × 60 ms` boros `8,25 mA·s` |
| **3. Deep-Sleep + Light-Sleep (Implementasi Aktual)** | **`3,1480 mA`** | **`635,3 jam` (`26,5 hari`)** | **`508,3 jam` (`21,2 hari`)** | **Hemat `90,82%` (`10,9×` lebih awet)** |
| *4. Sensitivitas (+150 ms estimasi ROM bootloader)* | `3,1868 mA` | `627,6 jam` (`26,1 hari`) | `502,1 jam` (`20,9 hari`) | Selisih `< 1,3%`, sangat stabil |
| *5. Proyeksi Optimasi HW (Bare ESP32 + Power-Gating)* | `0,1044 mA` | `19.164,6 jam` (`~798,5 hari`) | `15.331,7 jam` (`~638,8 hari`) | $I_{\text{deep}} = 0{,}05\text{ mA}$, $I_{\text{light}} = 3{,}0\text{ mA}$ |

> [!NOTE]
> **Analisis Konsumsi Baseline (`3,10 mA` pada Deep-Sleep):**
> Sebesar **`98,14%`** energi total per siklus (`372,0 mA·s`) digunakan selama `120 detik` fase Deep-Sleep. Nilai `3,10 mA` lebih tinggi dibanding spesifikasi chip ESP32 murni (`~10 µA`) karena beban *quiescent* komponen board DevKit (LED indikator daya, regulator LDO AMS1117, chip USB-UART) serta arus *standby* HC-SR04 (`~2 mA`) yang terhubung langsung ke rel `5 V`.  
> Pada proyeksi perangkat keras teroptimasi (bare ESP32 + LDO *low-quiescent* + *power-gating* HC-SR04 saat Deep-Sleep), dampak **Light-Sleep** menjadi jauh lebih dominan—memangkas arus rata-rata total sebesar **`37,5%`** (`0,1669 mA → 0,1044 mA`) dan memperpanjang umur baterai hingga **> 1,7 tahun**.

---

## 6. Cara Menjalankan & Verifikasi

### 1. Upload Sketch Utama (Produksi — Alternatif C)
1. Buka **Arduino IDE** dengan board package **esp32 by Espressif Systems versi `3.x`** (misal `3.0.x` / `3.1.x` / `3.2.x`).
2. Buka [`src/level_air_tandon/level_air_tandon.ino`](src/level_air_tandon/level_air_tandon.ino).
3. Sesuaikan `TANK_HEIGHT_CM` dan `SENSOR_OFFSET_CM` dengan dimensi tandon/wadah uji bila diperlukan.
4. Pilih board **ESP32 Dev Module**, lakukan **Upload**, lalu buka **Serial Monitor** pada baudrate **`115200`**.

### 2. Upload Sketch Demo Pengukuran Arus (3 Fase × 5 Detik)
1. Buka [`src/demo_ukur_arus/demo_ukur_arus.ino`](src/demo_ukur_arus/demo_ukur_arus.ino) di Arduino IDE lalu **Upload**.
2. Lepas kabel USB, hubungkan sumber `5 V` melalui multimeter secara seri, dan amati penanda kedipan LED onboard (`GPIO 2`):
   - **1 kedipan** → diam `5 detik` → baca arus **Aktif** (`DCA 200m`)
   - **2 kedipan** → diam `5 detik` → baca arus **Light-Sleep** (`DCA 20m`)
   - **3 kedipan** → diam `5 detik` → baca arus **Deep-Sleep** (`DCA 20m`)

### 3. Jalankan Skrip Verifikasi Data & Umur Baterai
```bash
python scripts/hitung_baterai.py
```
Skrip akan membaca [`data/power_measurements.csv`](data/power_measurements.csv), memverifikasi pengolahan median pada 5 ping Siklus #5, dan menghitung ulang seluruh tabel perbandingan umur baterai `2000 mAh`.
