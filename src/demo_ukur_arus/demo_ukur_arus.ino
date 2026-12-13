/*
 * ============================================================================
 * DEMO & KALIBRASI PENGUKURAN ARUS TIAP FASE (ALTERNATIF C)
 * Platform : ESP32 (Arduino-ESP32 Core 3.x) + HC-SR04
 * Tujuan   : Menahan masing-masing fase selama 5 detik secara berurutan agar
 *            pembacaan arus pada multimeter digital seri (DT-830B) sempat stabil.
 *
 * Urutan Siklus Otomatis (Mode Default = DEMO_AUTO_SEQUENCE):
 *   1. 1 kedipan LED (GPIO 2) -> LED padam -> FASE AKTIF 5 detik
 *      (Ukur pada skala DCA 200m -> hasil terukur: 34,30 mA)
 *   2. 2 kedipan LED (GPIO 2) -> LED padam -> FASE LIGHT-SLEEP 5 detik
 *      (Ukur pada skala DCA 20m  -> hasil terukur: 5,05 mA)
 *   3. 3 kedipan LED (GPIO 2) -> LED padam -> FASE DEEP-SLEEP 5 detik
 *      (Ukur pada skala DCA 20m  -> hasil terukur: 3,10 mA)
 *   4. Bangun otomatis dari Deep-Sleep dan mengulang dari Fase 1.
 *
 * Catatan: LED indikator selalu dimatikan selama 5 detik pengukuran agar
 * tidak menambah arus parasit yang mengganggu pembacaan multimeter.
 * ============================================================================
 */

#include <Arduino.h>
#include <esp_sleep.h>
#include <esp_timer.h>

// Pilihan mode uji (default: DEMO_AUTO_SEQUENCE = 3 fase berurutan masing-masing 5 detik)
#define DEMO_AUTO_SEQUENCE  0
#define DEMO_ONLY_ACTIVE    1
#define DEMO_ONLY_LIGHT     2
#define DEMO_ONLY_DEEP      3

#define DEMO_MODE           DEMO_AUTO_SEQUENCE

// Durasi tahan tiap fase (detik) agar multimeter sempat stabil
constexpr uint32_t PHASE_ACTIVE_SEC     = 5;
constexpr uint32_t PHASE_LIGHTSLEEP_SEC = 5;
constexpr uint32_t PHASE_DEEPSLEEP_SEC  = 5;

// Konfigurasi pin (identik dengan sketch utama level_air_tandon.ino)
#define PIN_TRIG 26
#define PIN_ECHO 27

#ifndef LED_BUILTIN
#define LED_BUILTIN 2
#endif

constexpr uint64_t ECHO_TIMEOUT_US   = 30000ULL;
constexpr float    SOUND_SPEED_CM_US = 0.0343f;

// Hardware Timer & ISR ECHO (Arduino-ESP32 Core 3.x)
hw_timer_t *echoTimer = nullptr;
volatile uint64_t echoStartUs    = 0;
volatile uint64_t echoDurationUs = 0;
volatile bool     echoStarted    = false;
volatile bool     echoDone       = false;
volatile bool     echoTimedOut   = false;

void IRAM_ATTR onEchoChange() {
  if (echoTimer == nullptr) return;
  uint64_t nowUs = timerRead(echoTimer);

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

void IRAM_ATTR onEchoTimeout() {
  echoTimedOut = true;
}

uint32_t measureEchoPulseUs() {
  int64_t waitStart = esp_timer_get_time();
  while (digitalRead(PIN_ECHO) == HIGH) {
    if ((esp_timer_get_time() - waitStart) > 5000) return 0;
  }

  echoTimer = timerBegin(1000000);
  if (echoTimer == nullptr) return 0;
  timerStop(echoTimer);
  timerAttachInterrupt(echoTimer, &onEchoTimeout);
  timerWrite(echoTimer, 0);
  timerAlarm(echoTimer, ECHO_TIMEOUT_US, false, 0);

  echoStarted = false;
  echoDone = false;
  echoTimedOut = false;
  echoStartUs = 0;
  echoDurationUs = 0;

  attachInterrupt(digitalPinToInterrupt(PIN_ECHO), onEchoChange, CHANGE);
  timerStart(echoTimer);

  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);

  while (!echoDone && !echoTimedOut) {}

  detachInterrupt(digitalPinToInterrupt(PIN_ECHO));
  timerStop(echoTimer);
  timerEnd(echoTimer);
  echoTimer = nullptr;

  return (echoDone && !echoTimedOut) ? (uint32_t)echoDurationUs : 0;
}

void blinkPhaseMarker(uint8_t blinks) {
  pinMode(LED_BUILTIN, OUTPUT);
  for (uint8_t i = 0; i < blinks; i++) {
    digitalWrite(LED_BUILTIN, HIGH);
    delay(150);
    digitalWrite(LED_BUILTIN, LOW);
    delay(150);
  }
  digitalWrite(LED_BUILTIN, LOW); // Pastikan LED mati selama pengukuran arus
  delay(200);
}

void runLightSleepSec(uint32_t seconds) {
  Serial.flush();
  esp_sleep_enable_timer_wakeup((uint64_t)seconds * 1000000ULL);
  esp_light_sleep_start();
}

void runDeepSleepSec(uint32_t seconds) {
  digitalWrite(PIN_TRIG, LOW);
  Serial.flush();
  esp_sleep_enable_timer_wakeup((uint64_t)seconds * 1000000ULL);
  esp_deep_sleep_start();
}

void setup() {
  setCpuFrequencyMhz(80); // Samakan frekuensi CPU dengan sketch utama
  Serial.begin(115200);
  delay(20);

  pinMode(PIN_TRIG, OUTPUT);
  digitalWrite(PIN_TRIG, LOW);
  pinMode(PIN_ECHO, INPUT);

#if DEMO_MODE == DEMO_ONLY_ACTIVE
  Serial.println(F("[DEMO] Mode Kunci: FASE AKTIF (80 MHz + ping HC-SR04)"));
  while (true) {
    uint32_t us = measureEchoPulseUs();
    float cm = (us * SOUND_SPEED_CM_US) * 0.5f;
    Serial.printf("Ping -> ECHO: %lu us | Jarak: %.2f cm\n", (unsigned long)us, cm);
    delay(60);
  }

#elif DEMO_MODE == DEMO_ONLY_LIGHT
  Serial.printf("[DEMO] Mode Kunci: FASE LIGHT-SLEEP (%lu detik berulang)\n",
                (unsigned long)PHASE_LIGHTSLEEP_SEC);
  while (true) {
    runLightSleepSec(PHASE_LIGHTSLEEP_SEC);
    delay(500);
  }

#elif DEMO_MODE == DEMO_ONLY_DEEP
  Serial.printf("[DEMO] Mode Kunci: FASE DEEP-SLEEP (%lu detik)\n",
                (unsigned long)PHASE_DEEPSLEEP_SEC);
  runDeepSleepSec(PHASE_DEEPSLEEP_SEC);

#else
  Serial.println();
  Serial.println(F("=================================================="));
  Serial.printf("  DEMO UKUR ARUS (%lus Aktif -> %lus Light -> %lus Deep)\n",
                (unsigned long)PHASE_ACTIVE_SEC,
                (unsigned long)PHASE_LIGHTSLEEP_SEC,
                (unsigned long)PHASE_DEEPSLEEP_SEC);
  Serial.println(F("=================================================="));

  // FASE 1: AKTIF (5 detik) — 1 kedipan LED -> ukur di DCA 200m
  Serial.printf("[1/3] 1 KEDIP -> FASE AKTIF (%lu s) [Skala DCA 200m]\n",
                (unsigned long)PHASE_ACTIVE_SEC);
  Serial.flush();
  blinkPhaseMarker(1);
  int64_t tStart = esp_timer_get_time();
  int64_t activeDurUs = (int64_t)PHASE_ACTIVE_SEC * 1000000LL;
  while ((esp_timer_get_time() - tStart) < activeDurUs) {
    measureEchoPulseUs();
    delay(60); // Active idle (bukan sleep)
  }

  // FASE 2: LIGHT-SLEEP (5 detik) — 2 kedipan LED -> ukur di DCA 20m
  Serial.printf("[2/3] 2 KEDIP -> FASE LIGHT-SLEEP (%lu s) [Skala DCA 20m]\n",
                (unsigned long)PHASE_LIGHTSLEEP_SEC);
  Serial.flush();
  blinkPhaseMarker(2);
  runLightSleepSec(PHASE_LIGHTSLEEP_SEC);

  // FASE 3: DEEP-SLEEP (5 detik) — 3 kedipan LED -> ukur di DCA 20m
  Serial.printf("[3/3] 3 KEDIP -> FASE DEEP-SLEEP (%lu s) [Skala DCA 20m]\n",
                (unsigned long)PHASE_DEEPSLEEP_SEC);
  Serial.flush();
  blinkPhaseMarker(3);
  runDeepSleepSec(PHASE_DEEPSLEEP_SEC);
#endif
}

void loop() {
  // Kosong: setelah Deep-Sleep 5 detik, ESP32 bangun dan mengulang setup().
}
