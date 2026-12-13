#!/usr/bin/env python3
"""
Verifikasi & Simulasi Perhitungan Node Sensor Level Air Tandon (Alternatif C)
Membaca data pengukuran aktual dari data/power_measurements.csv serta
memverifikasi pengolahan 5 ping Serial Monitor (Siklus #5) dan umur baterai 2000 mAh.
"""

import csv
from pathlib import Path
from statistics import mean, median

ROOT_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT_DIR / "data" / "power_measurements.csv"

# Data Pengujian Sensor Aktual (Serial Monitor - Siklus #5)
SOUND_SPEED_CM_US = 0.0343
ECHO_PULSES_US = [0, 11266, 11271, 650, 11272]  # Ping 1 timeout, Ping 4 outlier

BATTERY_MAH = 2000.0
EFFICIENCY = 0.80  # Faktor derating realistis baterai Li-Ion (80%)


def load_measurements(csv_path: Path) -> dict:
    phases = {}
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            phases[row["phase"]] = {
                "current_ma": float(row["current_ma"]),
                "duration_s": float(row["duration_ms"]) / 1000.0,
                "range": row["multimeter_range"],
            }
    return phases


def calc_power_budget(t_active_s: float, t_light_s: float, t_deep_s: float,
                      i_active: float, i_light: float, i_deep: float) -> dict:
    t_total = t_active_s + t_light_s + t_deep_s
    q_active = i_active * t_active_s
    q_light = i_light * t_light_s
    q_deep = i_deep * t_deep_s
    q_total = q_active + q_light + q_deep
    i_avg = q_total / t_total

    life_ideal_h = BATTERY_MAH / i_avg
    life_eff_h = (BATTERY_MAH * EFFICIENCY) / i_avg
    no_sleep_h = BATTERY_MAH / i_active
    no_sleep_eff_h = (BATTERY_MAH * EFFICIENCY) / i_active

    return {
        "t_total_s": t_total,
        "q_active_mas": q_active,
        "q_light_mas": q_light,
        "q_deep_mas": q_deep,
        "q_total_mas": q_total,
        "pct_active": (q_active / q_total) * 100.0,
        "pct_light": (q_light / q_total) * 100.0,
        "pct_deep": (q_deep / q_total) * 100.0,
        "i_avg_ma": i_avg,
        "reduction_pct": ((i_active - i_avg) / i_active) * 100.0,
        "gain_factor": i_active / i_avg,
        "life_ideal_h": life_ideal_h,
        "life_ideal_d": life_ideal_h / 24.0,
        "life_eff_h": life_eff_h,
        "life_eff_d": life_eff_h / 24.0,
        "no_sleep_h": no_sleep_h,
        "no_sleep_d": no_sleep_h / 24.0,
        "no_sleep_eff_h": no_sleep_eff_h,
        "no_sleep_eff_d": no_sleep_eff_h / 24.0,
    }


def main() -> None:
    data = load_measurements(CSV_PATH)
    i_active = data["active_boot_and_ping"]["current_ma"]
    t_active = data["active_boot_and_ping"]["duration_s"]
    i_light = data["light_sleep"]["current_ma"]
    t_light = data["light_sleep"]["duration_s"]
    i_deep = data["deep_sleep"]["current_ma"]
    t_deep = data["deep_sleep"]["duration_s"]

    print(f"Sumber data: {CSV_PATH.relative_to(ROOT_DIR)}\n")

    print("=== 1. VERIFIKASI PENGOLAHAN DATA SENSOR (SIKLUS #5) ===")
    valid_distances = []
    for idx, us in enumerate(ECHO_PULSES_US, start=1):
        cm = (us * SOUND_SPEED_CM_US) / 2.0
        if us > 0 and 2.0 <= cm <= 400.0:
            valid_distances.append(cm)
            status = "OK"
        else:
            status = "INVALID / TIMEOUT"
        print(f"  Ping {idx}/5: ECHO = {us:5d} us -> Jarak = {cm:6.2f} cm [{status}]")

    med_cm = median(valid_distances)
    avg_cm = mean(valid_distances)
    print(f"  Sampel valid   : {len(valid_distances)} / {len(ECHO_PULSES_US)}")
    print(f"  Filter Median  : {med_cm:.2f} cm  (tahan terhadap outlier Ping 4 = 11.15 cm)")
    print(f"  Rata-rata Biasa: {avg_cm:.2f} cm  (meleset {abs(med_cm - avg_cm):.2f} cm akibat outlier!)")

    print("\n=== 2. VERIFIKASI DAYA & UMUR BATERAI 2000 mAh (DATA AKTUAL SIKLUS #5) ===")
    res = calc_power_budget(t_active, t_light, t_deep, i_active, i_light, i_deep)
    print(f"  Periode 1 siklus (T)     : {res['t_total_s']:.5f} s ({res['t_total_s']*1000:.2f} ms)")
    print(f"  Muatan Aktif             : {res['q_active_mas']:.4f} mA.s ({res['pct_active']:.2f}%)")
    print(f"  Muatan Light-Sleep       : {res['q_light_mas']:.4f} mA.s ({res['pct_light']:.2f}%)")
    print(f"  Muatan Deep-Sleep        : {res['q_deep_mas']:.4f} mA.s ({res['pct_deep']:.2f}%)")
    print(f"  Total Muatan / Siklus    : {res['q_total_mas']:.4f} mA.s")
    print(f"  Arus Rata-rata (I_avg)   : {res['i_avg_ma']:.4f} mA")
    print(f"  Penurunan Arus vs Aktif  : {res['reduction_pct']:.2f}% ({res['gain_factor']:.2f}x lebih awet)")
    print(f"  Umur Tanpa Sleep (100%)  : {res['no_sleep_h']:.1f} jam ({res['no_sleep_d']:.2f} hari)")
    print(f"  Umur Tanpa Sleep (80%)   : {res['no_sleep_eff_h']:.1f} jam ({res['no_sleep_eff_d']:.2f} hari)")
    print(f"  Umur Implementasi (100%) : {res['life_ideal_h']:.1f} jam ({res['life_ideal_d']:.2f} hari)")
    print(f"  Umur Implementasi (80%)  : {res['life_eff_h']:.1f} jam ({res['life_eff_d']:.2f} hari)")

    print("\n=== 3. PERBANDINGAN SKENARIO (BATERAI 2000 mAh) ===")
    res_no_light = calc_power_budget(t_active + t_light, 0.0, t_deep, i_active, i_light, i_deep)
    res_rom = calc_power_budget(t_active + 0.150, t_light, t_deep, i_active, i_light, i_deep)
    res_hw = calc_power_budget(t_active, t_light, t_deep, i_active, 3.00, 0.05)
    res_hw_nolight = calc_power_budget(t_active + t_light, 0.0, t_deep, i_active, 3.00, 0.05)

    print(f"  Tanpa Sleep (Always Active)    : I_avg = {i_active:.4f} mA | "
          f"100% = {res['no_sleep_h']:.1f} jam ({res['no_sleep_d']:.1f} hari) | "
          f"80% = {res['no_sleep_eff_h']:.1f} jam ({res['no_sleep_eff_d']:.1f} hari)")
    print(f"  Deep-Sleep Saja (delay 60 ms)  : I_avg = {res_no_light['i_avg_ma']:.4f} mA | "
          f"100% = {res_no_light['life_ideal_h']:.1f} jam ({res_no_light['life_ideal_d']:.1f} hari) | "
          f"80% = {res_no_light['life_eff_h']:.1f} jam ({res_no_light['life_eff_d']:.1f} hari)")
    print(f"  Deep-Sleep + Light-Sleep       : I_avg = {res['i_avg_ma']:.4f} mA | "
          f"100% = {res['life_ideal_h']:.1f} jam ({res['life_ideal_d']:.1f} hari) | "
          f"80% = {res['life_eff_h']:.1f} jam ({res['life_eff_d']:.1f} hari)")
    print(f"  Sensitivitas (+150 ms ROM boot): I_avg = {res_rom['i_avg_ma']:.4f} mA | "
          f"100% = {res_rom['life_ideal_h']:.1f} jam ({res_rom['life_ideal_d']:.1f} hari) | "
          f"80% = {res_rom['life_eff_h']:.1f} jam ({res_rom['life_eff_d']:.1f} hari)")
    print(f"  Proyeksi Bare ESP32+Gate+Light : I_avg = {res_hw['i_avg_ma']:.4f} mA | "
          f"100% = {res_hw['life_ideal_h']:.1f} jam ({res_hw['life_ideal_d']:.1f} hari) | "
          f"80% = {res_hw['life_eff_h']:.1f} jam ({res_hw['life_eff_d']:.1f} hari)")
    hw_light_gain = ((res_hw_nolight['i_avg_ma'] - res_hw['i_avg_ma']) / res_hw_nolight['i_avg_ma']) * 100.0
    print(f"  -> Pada proyeksi bare HW, Light-Sleep memangkas total I_avg sebesar {hw_light_gain:.1f}% "
          f"({res_hw_nolight['i_avg_ma']:.4f} mA -> {res_hw['i_avg_ma']:.4f} mA)!")


if __name__ == "__main__":
    main()
