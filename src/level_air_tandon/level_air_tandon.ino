/*
 * ============================================================================
 * TUGAS FINAL SISTEM TERTANAM - NODE SENSOR HEMAT ENERGI
 * Alternatif C : Pemantau Level Air Tandon
 * Platform     : ESP32 (Arduino-ESP32 Core 3.x)
 * Sensor       : Ultrasonik HC-SR04 (Pulsa ECHO dengan Hardware Timer 1 MHz)
 *
 * Strategi Hemat Energi:
 *   1. Light-Sleep (±60 ms) : Dipakai untuk jeda wajib antar-ping HC-SR04
 *                             agar gema ultrasonik 40 kHz meredam tanpa
 *                             memboroskan arus CPU, sambil mempertahankan RAM
 *                             dan array sampel (5 ping + filter median).
 *   2. Deep-Sleep (2 menit) : Dipakai untuk jeda antar-siklus pengukuran
 *                             karena level air tandon berubah lambat. Data
 *                             ringkas (bootCount, lastWaterHeightCm) disimpan
 *                             di RTC slow memory (RTC_DATA_ATTR).
 *   3. Optimasi Tambahan    : CPU 80 MHz, Wi-Fi & Bluetooth tidak diaktifkan,
 *                             dan opsi power-gating untuk memutus VCC HC-SR04.
 *
 * Catatan:
 *   Untuk pengukuran arus tiap fase menggunakan multimeter (masing-masing 5 s),
 *   gunakan sketch terpisah di: src/demo_ukur_arus/demo_ukur_arus.ino
 * ============================================================================
 */

#include <Arduino.h>
#include <esp_sleep.h>
#include <esp_timer.h>
#include <driver/gpio.h>

// ============================================================================
// 1. KONFIGURASI PIN ESP32 (Aman untuk DevKit 30-pin maupun 38-pin)
// ============================================================================
#define PIN_TRIG              26   // Ke pin TRIG HC-SR04 (langsung)
#define PIN_ECHO              27   // Ke pin ECHO HC-SR04 (WAJIB via voltage divider 5V -> 3.3V!)

// Opsional Power-Gating:
// Ubah ke 1 HANYA jika memakai saklar daya eksternal (MOSFET/relay) untuk memutus VCC HC-SR04
#define USE_POWER_GATING      0
#define PIN_SENSOR_PWR        25

// ============================================================================
// 2. KONFIGURASI TANDON AIR (Sesuaikan dengan tinggi tandon / wadah uji)
// ============================================================================
constexpr float TANK_HEIGHT_CM    = 100.0f; // Jarak dari sensor HC-SR04 ke dasar tandon (cm)
constexpr float SENSOR_OFFSET_CM  = 10.0f;  // Jarak aman/dead-zone di atas air penuh (min. 3 cm)
constexpr float SOUND_SPEED_CM_US = 0.0343f;// Kecepatan suara di udara (~343 m/s = 0.0343 cm/us)

// ============================================================================
// 3. KONFIGURASI TIMING & SLEEP (SESUAI KETENTUAN ALTERNATIF C)
// ============================================================================
constexpr uint8_t  NUM_PINGS                = 5;        // Jumlah ping per siklus (filter median)
constexpr uint32_t INTER_PING_LIGHTSLEEP_MS = 60;       // Jeda wajib ±60 ms antar-ping (Light-Sleep)
constexpr uint64_t DEEP_SLEEP_SECONDS       = 120ULL;   // Jeda 2 menit = 120 detik (Deep-Sleep)
constexpr uint64_t ECHO_TIMEOUT_US          = 30000ULL; // Timeout ECHO 30 ms (~514 cm > maks 400 cm)
constexpr float    MIN_VALID_DIST_CM        = 2.0f;     // Batas bawah HC-SR04
constexpr float    MAX_VALID_DIST_CM        = 400.0f;   // Batas atas HC-SR04

// ============================================================================
// 4. DATA HASIL PENGUKURAN ARUS (MULTIMETER DT-830B) UNTUK KALKULASI OTOMATIS
// ============================================================================
constexpr float BATTERY_CAPACITY_MAH = 2000.0f;
constexpr float MEASURED_I_ACTIVE_MA = 34.30f; // Fase Aktif @ 80 MHz + HC-SR04 (DCA 200m)
constexpr float MEASURED_I_LIGHT_MA  = 5.05f;  // Fase Light-Sleep (DCA 20m)
constexpr float MEASURED_I_DEEP_MA   = 3.10f;  // Fase Deep-Sleep (DCA 20m)

// ============================================================================
// 5. MEMORI RTC (DATA TETAP TERSIMPAN SELAMA DEEP-SLEEP)
// ============================================================================
RTC_DATA_ATTR uint32_t bootCount         = 0;
RTC_DATA_ATTR bool     hasLastReading    = false;
RTC_DATA_ATTR float    lastWaterHeightCm = 0.0f;

// ============================================================================
// 6. VARIABEL HARDWARE TIMER & INTERRUPT ECHO (Arduino-ESP32 Core 3.x)
// ============================================================================
hw_timer_t *echoTimer = nullptr;

volatile uint64_t echoStartUs    = 0;
volatile uint64_t echoDurationUs = 0;
volatile bool     echoStarted    = false;
volatile bool     echoDone       = false;
volatile bool     echoTimedOut   = false;

// ISR 1: Menangkap tepi naik (RISING) dan tepi turun (FALLING) pulsa ECHO
void IRAM_ATTR onEchoChange() {
  if (echoTimer == nullptr) {
    return;
  }
  uint64_t nowUs = timerRead(echoTimer); // 1 tick = 1 us (timer 1 MHz)

  if (digitalRead(PIN_ECHO) == HIGH) {
    if (!echoStarted) {
      echoStartUs = nowUs;
      echoStarted = true;
    }
  } else {
    if (echoStarted && !echoDone) {
      echoDurationUs = nowUs - echoStartUs;
      echoDone = true;
    }
  }
}

// ISR 2: Timeout one-shot Hardware Timer jika pantulan ECHO tidak diterima dalam 30 ms
void IRAM_ATTR onEchoTimeout() {
  echoTimedOut = true;
}

// ============================================================================
// 7. KONTROL DAYA SENSOR (OPSIONAL POWER-GATING)
// ============================================================================
void enableSensorPower() {
#if USE_POWER_GATING
  gpio_hold_dis((gpio_num_t)PIN_SENSOR_PWR);
#if CONFIG_IDF_TARGET_ESP32
  gpio_deep_sleep_hold_dis();
#endif
  pinMode(PIN_SENSOR_PWR, OUTPUT);
  digitalWrite(PIN_SENSOR_PWR, HIGH);
  delay(60); // Waktu stabilisasi HC-SR04 saat power-on
#endif
}

void disableSensorPowerForDeepSleep() {
  digitalWrite(PIN_TRIG, LOW);

#if USE_POWER_GATING
  digitalWrite(PIN_SENSOR_PWR, LOW);
  gpio_hold_en((gpio_num_t)PIN_SENSOR_PWR);
#if CONFIG_IDF_TARGET_ESP32
  gpio_deep_sleep_hold_en();
#endif
#endif
}

// ============================================================================
// 8. PENGUKURAN PULSA ECHO DENGAN HARDWARE TIMER 1 MHz (CORE 3.x)
//    Mengembalikan durasi pulsa ECHO dalam mikrodetik (0 jika timeout/gagal)
// ============================================================================
uint32_t measureEchoPulseUs() {
  // Pastikan pin ECHO dalam kondisi LOW sebelum mengirim pulsa TRIG baru
  int64_t waitStart = esp_timer_get_time();
  while (digitalRead(PIN_ECHO) == HIGH) {
    if ((esp_timer_get_time() - waitStart) > 5000) {
      return 0; // Pin ECHO macet HIGH
    }
  }

  // Inisialisasi Hardware Timer 1 MHz (1 tick = 1 us) - API Arduino-ESP32 Core 3.x
  // Catatan: timerBegin() di Core 3.x otomatis menyalakan counter, sehingga perlu
  // timerStop() terlebih dahulu sebelum memasang ISR & konfigurasi alarm.
  echoTimer = timerBegin(1000000);
  if (echoTimer == nullptr) {
    return 0;
  }
  timerStop(echoTimer);
  timerAttachInterrupt(echoTimer, &onEchoTimeout);
  timerWrite(echoTimer, 0);
  timerAlarm(echoTimer, ECHO_TIMEOUT_US, false, 0); // One-shot alarm 30.000 us

  echoStarted    = false;
  echoDone       = false;
  echoTimedOut   = false;
  echoStartUs    = 0;
  echoDurationUs = 0;

  attachInterrupt(digitalPinToInterrupt(PIN_ECHO), onEchoChange, CHANGE);
  timerStart(echoTimer);

  // Kirim pulsa trigger 10 us ke HC-SR04
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);

  // Tunggu hingga tepi turun ECHO terdeteksi atau timeout 30 ms tercapai
  while (!echoDone && !echoTimedOut) {
    // Menunggu ISR
  }

  // Lepas interrupt & tutup GPTimer sebelum Light-Sleep agar tidak menahan power lock
  detachInterrupt(digitalPinToInterrupt(PIN_ECHO));
  timerStop(echoTimer);
  timerEnd(echoTimer);
  echoTimer = nullptr;

  if (!echoDone || echoTimedOut) {
    return 0;
  }
  return (uint32_t)echoDurationUs;
}

// ============================================================================
// 9. LIGHT-SLEEP (JEDA WAJIB ±60 ms ANTAR-PING) & DEEP-SLEEP (JEDA 2 MENIT)
// ============================================================================
int64_t enterLightSleepMs(uint32_t durationMs) {
  Serial.flush();

  int64_t tBefore = esp_timer_get_time();
  esp_sleep_enable_timer_wakeup((uint64_t)durationMs * 1000ULL);
  esp_light_sleep_start();
  int64_t tAfter = esp_timer_get_time();

  return (tAfter - tBefore);
}

void enterDeepSleepSeconds(uint64_t seconds) {
  disableSensorPowerForDeepSleep();
  Serial.flush();

  esp_sleep_enable_timer_wakeup(seconds * 1000000ULL);
  esp_deep_sleep_start();
}

// ============================================================================
// 10. FILTER MEDIAN & KLASIFIKASI STATUS LEVEL AIR
// ============================================================================
float computeMedian(float arr[], uint8_t count) {
  for (uint8_t i = 1; i < count; i++) {
    float key = arr[i];
    int8_t j = (int8_t)i - 1;
    while (j >= 0 && arr[j] > key) {
      arr[j + 1] = arr[j];
      j--;
    }
    arr[j + 1] = key;
  }

  if (count % 2 == 1) {
    return arr[count / 2];
  }
  return (arr[(count / 2) - 1] + arr[count / 2]) * 0.5f;
}

const char *getWaterStatus(float percent) {
  if (percent >= 80.0f) return "PENUH";
  if (percent >= 30.0f) return "NORMAL";
  if (percent >= 10.0f) return "RENDAH";
  return "KRITIS / HAMPIR KOSONG";
}

const char *getWakeupCauseStr(esp_sleep_wakeup_cause_t cause) {
  switch (cause) {
    case ESP_SLEEP_WAKEUP_TIMER:     return "TIMER (Bangun dari Deep-Sleep)";
    case ESP_SLEEP_WAKEUP_UNDEFINED: return "POWER-ON / RESET";
    default:                         return "LAINNYA";
  }
}

// ============================================================================
// 11. SETUP — DIEKSEKUSI SATU KALI TIAP SIKLUS (BANGUN DARI DEEP-SLEEP)
// ============================================================================
void setup() {
  // Turunkan frekuensi CPU ke 80 MHz untuk efisiensi daya aktif
  // (Wi-Fi & Bluetooth sengaja tidak pernah diinisialisasi)
  setCpuFrequencyMhz(80);

  int64_t cycleStartUs = esp_timer_get_time();

  Serial.begin(115200);
  delay(20); // Stabilisasi singkat UART

  pinMode(PIN_TRIG, OUTPUT);
  digitalWrite(PIN_TRIG, LOW);
  pinMode(PIN_ECHO, INPUT);

  enableSensorPower();

  bootCount++;
  esp_sleep_wakeup_cause_t wakeupCause = esp_sleep_get_wakeup_cause();

  Serial.println();
  Serial.println(F("=================================================="));
  Serial.printf("  NODE LEVEL AIR TANDON (Alt. C) | Siklus #%lu\n", (unsigned long)bootCount);
  Serial.printf("  CPU: %lu MHz | Sumber Bangun: %s\n",
                (unsigned long)getCpuFrequencyMhz(),
                getWakeupCauseStr(wakeupCause));
  Serial.println(F("=================================================="));

  float validDistances[NUM_PINGS];
  uint8_t validCount = 0;
  int64_t totalLightSleepUs = 0;

  // Ambil 5 sampel ping dengan jeda wajib 60 ms antar-ping memakai Light-Sleep
  for (uint8_t i = 0; i < NUM_PINGS; i++) {
    uint32_t pulseUs = measureEchoPulseUs();
    float distCm = (pulseUs * SOUND_SPEED_CM_US) * 0.5f;

    if (pulseUs > 0 && distCm >= MIN_VALID_DIST_CM && distCm <= MAX_VALID_DIST_CM) {
      validDistances[validCount++] = distCm;
      Serial.printf("  Ping %u/%u : ECHO = %5lu us | Jarak = %6.2f cm [OK]\n",
                    i + 1, NUM_PINGS, (unsigned long)pulseUs, distCm);
    } else {
      Serial.printf("  Ping %u/%u : ECHO = %5lu us | [INVALID / TIMEOUT]\n",
                    i + 1, NUM_PINGS, (unsigned long)pulseUs);
    }

    // Jeda wajib 60 ms antar-ping (tidak diperlukan setelah ping terakhir karena langsung Deep-Sleep)
    if (i < NUM_PINGS - 1) {
      totalLightSleepUs += enterLightSleepMs(INTER_PING_LIGHTSLEEP_MS);
    }
  }

  Serial.println(F("--------------------------------------------------"));

  // Olah sampel dengan filter median & konversi menjadi tinggi/persentase air tandon
  if (validCount > 0) {
    float medianDistCm = computeMedian(validDistances, validCount);
    float maxWaterHeightCm = TANK_HEIGHT_CM - SENSOR_OFFSET_CM;
    if (maxWaterHeightCm <= 0.0f) {
      maxWaterHeightCm = TANK_HEIGHT_CM;
    }

    float waterHeightCm = constrain(TANK_HEIGHT_CM - medianDistCm, 0.0f, maxWaterHeightCm);
    float waterPercent  = (waterHeightCm / maxWaterHeightCm) * 100.0f;

    Serial.printf("  Sampel Valid   : %u / %u\n", validCount, NUM_PINGS);
    Serial.printf("  Jarak Median   : %.2f cm (dari sensor ke permukaan air)\n", medianDistCm);
    Serial.printf("  Tinggi Air     : %.2f cm / %.1f cm\n", waterHeightCm, maxWaterHeightCm);
    Serial.printf("  Persentase Isi : %.1f %%\n", waterPercent);
    Serial.printf("  Status Tandon  : %s\n", getWaterStatus(waterPercent));

    if (hasLastReading) {
      float deltaCm = waterHeightCm - lastWaterHeightCm;
      Serial.printf("  Perubahan      : %+.2f cm sejak siklus lalu\n", deltaCm);
    }

    lastWaterHeightCm = waterHeightCm;
    hasLastReading = true;
  } else {
    Serial.println(F("  [ERROR] Semua ping gagal / di luar jangkauan!"));
    Serial.println(F("  Cek VCC 5V, GND, TRIG (GPIO 26), dan pembagi tegangan ECHO (GPIO 27)."));
  }

  // Hitung durasi aktual tiap fase & estimasi umur baterai 2000 mAh
  int64_t nowUs             = esp_timer_get_time();
  int64_t activeSetupUs     = (nowUs - cycleStartUs) - totalLightSleepUs;
  int64_t totalActiveBootUs = nowUs - totalLightSleepUs;
  if (activeSetupUs < 0) activeSetupUs = 0;
  if (totalActiveBootUs < 0) totalActiveBootUs = 0;

  float tActiveS = totalActiveBootUs / 1000000.0f;
  float tLightS  = totalLightSleepUs / 1000000.0f;
  float tDeepS   = (float)DEEP_SLEEP_SECONDS;
  float tTotalS  = tActiveS + tLightS + tDeepS;

  float iAvgMa = ((MEASURED_I_ACTIVE_MA * tActiveS) +
                  (MEASURED_I_LIGHT_MA  * tLightS)  +
                  (MEASURED_I_DEEP_MA   * tDeepS)) / tTotalS;

  float lifeIdealHours = BATTERY_CAPACITY_MAH / iAvgMa;
  float lifeEffHours   = (BATTERY_CAPACITY_MAH * 0.8f) / iAvgMa;

  Serial.println(F("--------------------------------------------------"));
  Serial.printf("  Durasi Aktif (di setup)      : %.2f ms\n", activeSetupUs / 1000.0f);
  Serial.printf("  Total Aktif (termasuk boot)  : %.2f ms\n", totalActiveBootUs / 1000.0f);
  Serial.printf("  Durasi Fase Light-Sleep      : %.2f ms (%u x %lu ms)\n",
                totalLightSleepUs / 1000.0f, NUM_PINGS - 1, (unsigned long)INTER_PING_LIGHTSLEEP_MS);
  Serial.printf("  Durasi Fase Deep-Sleep       : %llu s (2 menit)\n",
                (unsigned long long)DEEP_SLEEP_SECONDS);
  Serial.println(F("--------------------------------------------------"));
  Serial.printf("  Arus Rata-rata (I_avg)       : %.3f mA\n", iAvgMa);
  Serial.printf("  Umur Baterai 2000 mAh (100%%) : %.1f jam (%.2f hari)\n",
                lifeIdealHours, lifeIdealHours / 24.0f);
  Serial.printf("  Umur Baterai 2000 mAh (80%%)  : %.1f jam (%.2f hari)\n",
                lifeEffHours, lifeEffHours / 24.0f);
  Serial.println(F("  >> Masuk Deep-Sleep 2 menit sekarang..."));
  Serial.println(F("=================================================="));

  enterDeepSleepSeconds(DEEP_SLEEP_SECONDS);
}

void loop() {
  // Kosong: bangun dari Deep-Sleep selalu memulai ulang dari setup().
}
