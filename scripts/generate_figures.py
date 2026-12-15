#!/usr/bin/env python3
"""
Generate high-resolution (300 DPI, 2x supersampled) IEEE-style figures
for the paper using Pillow (PIL) with clean academic typography.
Outputs:
  - paper/fig_arsitektur_siklus.png
  - paper/fig_analisis_daya.png
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "paper"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_font(size: int, bold: bool = False, italic: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
    if bold and italic:
        candidates = ["timesbi.ttf", "arialbi.ttf"]
    elif bold:
        candidates = ["timesbd.ttf", "arialbd.ttf", "calibrib.ttf"]
    elif italic:
        candidates = ["timesi.ttf", "ariali.ttf", "calibrii.ttf"]
    else:
        candidates = ["times.ttf", "arial.ttf", "calibri.ttf"]

    for name in candidates:
        for base in [Path("C:/Windows/Fonts"), Path("/usr/share/fonts")]:
            p = base / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def draw_centered_text(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str,
                       font: ImageFont.FreeTypeFont, fill=(20, 20, 20), line_spacing=6):
    lines = text.split("\n")
    heights = []
    widths = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    total_h = sum(heights) + line_spacing * (len(lines) - 1)
    y = cy - total_h / 2
    for line, w, h in zip(lines, widths, heights):
        draw.text((cx - w / 2, y), line, font=font, fill=fill)
        y += h + line_spacing


def draw_arrow(draw: ImageDraw.ImageDraw, x1, y1, x2, y2, fill=(35, 45, 65), width=4, head=14):
    draw.line([(x1, y1), (x2, y2)], fill=fill, width=width)
    dx, dy = x2 - x1, y2 - y1
    length = (dx ** 2 + dy ** 2) ** 0.5
    if length == 0:
        return
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    p1 = (x2, y2)
    p2 = (x2 - ux * head + px * (head * 0.55), y2 - uy * head + py * (head * 0.55))
    p3 = (x2 - ux * head - px * (head * 0.55), y2 - uy * head - py * (head * 0.55))
    draw.polygon([p1, p2, p3], fill=fill)


def draw_box(draw: ImageDraw.ImageDraw, x1, y1, x2, y2, text, font,
             fill=(248, 250, 253), outline=(30, 58, 95), text_fill=(15, 25, 40),
             width=4, radius=14):
    draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill, outline=outline, width=width)
    draw_centered_text(draw, (x1 + x2) / 2, (y1 + y2) / 2, text, font, fill=text_fill, line_spacing=8)


def make_architecture_and_cycle_figure():
    # Render at 2x resolution for ultra-crisp edges, then downsample to 1600x920
    W, H = 3200, 1840
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)

    f_title = load_font(44, bold=True)
    f_sub = load_font(34, bold=True)
    f_box = load_font(30, bold=True)
    f_small = load_font(26, bold=False)
    f_small_b = load_font(26, bold=True)

    navy = (24, 54, 96)
    slate = (60, 75, 95)
    teal = (22, 108, 118)
    amber = (176, 105, 18)
    light_blue = (237, 244, 252)
    light_teal = (234, 248, 249)
    light_amber = (254, 247, 234)
    light_gray = (245, 247, 250)

    # Panel A border & header: Arsitektur Perangkat Keras
    draw.rounded_rectangle([50, 40, W - 50, 860], radius=22, fill=(252, 253, 255), outline=(190, 200, 215), width=4)
    draw.text((90, 68), "(a) Arsitektur Perangkat Keras dan Jalur Pengukuran Arus Seri", font=f_title, fill=navy)

    # Boxes row 1 (Power path -> ESP32 -> HC-SR04)
    draw_box(draw, 100, 190, 560, 430,
             "Baterai Li-Ion\n18650 2S\n(7,4 - 8,4 V)", f_box,
             fill=light_gray, outline=slate)
    draw_box(draw, 690, 190, 1150, 430,
             "Step-Down\nLM2596\n(Output 5,0 V)", f_box,
             fill=light_gray, outline=slate)
    draw_box(draw, 1280, 190, 1790, 430,
             "Multimeter Seri\nDT-830B\n(DCA 200m / 20m)", f_box,
             fill=light_amber, outline=amber, text_fill=(110, 60, 5))
    draw_box(draw, 1940, 160, 2530, 510,
             "ESP32 DevKit\nCPU 80 MHz\nGPTimer 1 MHz\nWi-Fi / BT OFF\nRTC_DATA_ATTR", f_box,
             fill=light_blue, outline=navy)
    draw_box(draw, 2700, 190, 3100, 470,
             "Sensor\nUltrasonik\nHC-SR04\n(40 kHz, 5 V)", f_box,
             fill=light_teal, outline=teal, text_fill=(15, 70, 78))

    # Power arrows
    draw_arrow(draw, 560, 310, 690, 310, fill=slate, width=6, head=20)
    draw_arrow(draw, 1150, 310, 1280, 310, fill=slate, width=6, head=20)
    draw_arrow(draw, 1790, 310, 1940, 310, fill=amber, width=6, head=20)
    draw.text((1805, 255), "+5V", font=f_small_b, fill=amber)

    # Branch +5V from multimeter output to HC-SR04 VCC (routed cleanly above ESP32)
    draw.line([(1865, 310), (1865, 115), (2900, 115), (2900, 190)], fill=amber, width=5)
    draw_arrow(draw, 2900, 145, 2900, 190, fill=amber, width=5, head=18)
    draw.text((2290, 74), "Rel +5V Bersama ke VCC HC-SR04", font=f_small_b, fill=amber)

    # TRIG signal: ESP32 GPIO 26 -> HC-SR04 TRIG
    draw_arrow(draw, 2530, 260, 2700, 260, fill=navy, width=5, head=18)
    draw.text((2548, 212), "GPIO 26", font=f_small_b, fill=navy)
    draw.text((2558, 272), "TRIG", font=f_small, fill=navy)

    # ECHO signal via voltage divider (below)
    draw_box(draw, 2180, 610, 2820, 790,
             "Pembagi Tegangan ECHO\nR1 = 1 kΩ, R2 = 2 kΩ\n(5,0 V → 3,33 V ke GND)", f_small_b,
             fill=(255, 252, 240), outline=(140, 110, 35), text_fill=(80, 60, 10))

    # HC-SR04 ECHO -> Divider
    draw.line([(2900, 470), (2900, 700), (2820, 700)], fill=teal, width=5)
    draw_arrow(draw, 2860, 700, 2820, 700, fill=teal, width=5, head=18)
    draw.text((2918, 560), "ECHO\n(5 V)", font=f_small_b, fill=teal)

    # Divider -> ESP32 GPIO 27
    draw.line([(2180, 700), (2080, 700), (2080, 510)], fill=navy, width=5)
    draw_arrow(draw, 2080, 550, 2080, 510, fill=navy, width=5, head=18)
    draw.text((1900, 580), "GPIO 27\n(3,33 V)", font=f_small_b, fill=navy)

    # Common GND note
    draw.rounded_rectangle([100, 620, 1790, 790], radius=14, fill=(246, 248, 251), outline=(180, 190, 205), width=3)
    draw_centered_text(
        draw, 945, 705,
        "Catatan Pengukuran: Kabel USB dilepas saat pengukuran arus seri agar seluruh arus\n"
        "node (ESP32 DevKit + HC-SR04) melewati DT-830B. Common GND menghubungkan seluruh blok.",
        f_small, fill=(50, 60, 75), line_spacing=10
    )

    # Panel B border & header: Alur Siklus Kerja & Manajemen Daya
    draw.rounded_rectangle([50, 910, W - 50, H - 50], radius=22, fill=(252, 253, 255), outline=(190, 200, 215), width=4)
    draw.text((90, 940), "(b) Alur Siklus Kerja Node (Periode 120,41 s) dan Transisi Mode Tidur", font=f_title, fill=navy)

    # Flow boxes in Panel B
    y_top, y_bot = 1070, 1380
    boxes_b = [
        (100, 570, "1. Bangun Timer\n& Inisialisasi\nCPU 80 MHz\n(RTC Counter++)", light_blue, navy),
        (670, 1240, "2. Pengukuran Ping\nGPTimer 1 MHz\n+ ISR ECHO\n(Timeout 30 ms)", light_blue, navy),
        (1340, 1910, "3. Light-Sleep\nJeda Wajib 60 ms\n4x (240,65 ms)\nArus: 5,05 mA", light_teal, teal),
        (2010, 2530, "4. Filter Median\n5 Sampel → Tinggi\n& Status Tandon\n(Simpan RTC)", light_blue, navy),
        (2630, 3100, "5. Deep-Sleep\nJeda 2 Menit\n(120,00 s)\nArus: 3,10 mA", light_amber, amber),
    ]
    for x1, x2, txt, fl, ol in boxes_b:
        draw_box(draw, x1, y_top, x2, y_bot, txt, f_box, fill=fl, outline=ol)

    # Arrows between boxes
    draw_arrow(draw, 570, 1225, 670, 1225, fill=navy, width=6, head=18)
    draw_arrow(draw, 1240, 1225, 1340, 1225, fill=teal, width=6, head=18)
    draw_arrow(draw, 1910, 1225, 2010, 1225, fill=navy, width=6, head=18)
    draw_arrow(draw, 2530, 1225, 2630, 1225, fill=amber, width=6, head=18)

    # Loop arrow from Light-Sleep back to Ping (ping 1..4)
    draw.line([(1625, 1380), (1625, 1485), (955, 1485), (955, 1380)], fill=teal, width=5)
    draw_arrow(draw, 955, 1420, 955, 1380, fill=teal, width=5, head=18)
    draw.text((1045, 1498), "Ulangi hingga 5 ping (RAM tetap terjaga)", font=f_small_b, fill=teal)

    # Deep-sleep reboot cycle loop back to step 1
    draw.line([(2865, 1380), (2865, 1625), (335, 1625), (335, 1380)], fill=amber, width=5)
    draw_arrow(draw, 335, 1420, 335, 1380, fill=amber, width=5, head=18)
    draw.text((1150, 1640), "Bangun otomatis setelah 120 detik (RTC Timer Wakeup → Siklus Berikutnya)", font=f_small_b, fill=amber)

    # Active phase bracket label
    draw.text((90, 1705), "Ringkasan Siklus #5: Total Aktif = 170,38 ms (34,30 mA) | Light-Sleep = 240,65 ms (5,05 mA) | Deep-Sleep = 120 s (3,10 mA) → I_avg = 3,148 mA",
              font=f_small_b, fill=slate)

    img_final = img.resize((1600, 920), Image.Resampling.LANCZOS)
    out_path = OUT_DIR / "fig_arsitektur_siklus.png"
    img_final.save(out_path, dpi=(300, 300))
    print(f"Saved {out_path}")


def make_power_analysis_figure():
    W, H = 3200, 1320
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)

    f_title = load_font(42, bold=True)
    f_axis = load_font(30, bold=True)
    f_tick = load_font(28, bold=False)
    f_val = load_font(30, bold=True)
    f_leg = load_font(28, bold=False)

    navy = (28, 63, 110)
    teal = (31, 126, 135)
    slate = (90, 108, 130)
    amber = (196, 122, 24)
    light_navy = (122, 158, 204)
    grid_c = (224, 229, 236)
    axis_c = (50, 58, 70)

    # ---------- PANEL (a): Arus Tiap Fase (mA) ----------
    draw.text((130, 45), "(a) Perbandingan Arus Konsumsi Tiap Fase (mA)", font=f_title, fill=(20, 30, 45))

    ax1_l, ax1_r = 210, 1520
    ax1_t, ax1_b = 150, 1050
    max_ma = 40.0

    # Grid lines & Y ticks
    for v in range(0, 45, 5):
        y = ax1_b - (v / max_ma) * (ax1_b - ax1_t)
        draw.line([(ax1_l, y), (ax1_r, y)], fill=grid_c, width=3)
        tb = draw.textbbox((0, 0), f"{v}", font=f_tick)
        draw.text((ax1_l - 25 - (tb[2] - tb[0]), y - (tb[3] - tb[1]) / 2), f"{v}", font=f_tick, fill=axis_c)

    draw.line([(ax1_l, ax1_t), (ax1_l, ax1_b)], fill=axis_c, width=4)
    draw.line([(ax1_l, ax1_b), (ax1_r, ax1_b)], fill=axis_c, width=4)
    draw.text((65, 540), "Arus\n(mA)", font=f_axis, fill=axis_c)

    bars_a = [
        ("Aktif\n(80 MHz)", 34.30, navy, "34,30 mA"),
        ("Light-Sleep\n(60 ms)", 5.05, teal, "5,05 mA\n(-85,3%)"),
        ("Deep-Sleep\n(120 s)", 3.10, amber, "3,10 mA\n(-91,0%)"),
        ("Rata-rata\n(I_avg)", 3.148, slate, "3,15 mA\n(-90,8%)"),
    ]
    slot_w = (ax1_r - ax1_l) / len(bars_a)
    bar_w = 185
    for idx, (label, val, col, vtxt) in enumerate(bars_a):
        cx = ax1_l + slot_w * (idx + 0.5)
        bh = (val / max_ma) * (ax1_b - ax1_t)
        y1 = ax1_b - bh
        draw.rectangle([cx - bar_w / 2, y1, cx + bar_w / 2, ax1_b], fill=col, outline=(20, 30, 40), width=3)
        draw_centered_text(draw, cx, y1 - (54 if "\n" in vtxt else 32), vtxt, f_val, fill=col, line_spacing=6)
        draw_centered_text(draw, cx, ax1_b + 65, label, f_tick, fill=(25, 30, 40), line_spacing=6)

    # ---------- PANEL (b): Estimasi Umur Baterai 2000 mAh (Hari) ----------
    draw.text((1740, 45), "(b) Estimasi Umur Baterai 2000 mAh (Hari)", font=f_title, fill=(20, 30, 45))

    ax2_l, ax2_r = 1810, 3110
    ax2_t, ax2_b = 150, 1050
    max_days = 36.0

    for v in range(0, 40, 5):
        y = ax2_b - (v / max_days) * (ax2_b - ax2_t)
        if y < ax2_t:
            continue
        draw.line([(ax2_l, y), (ax2_r, y)], fill=grid_c, width=3)
        tb = draw.textbbox((0, 0), f"{v}", font=f_tick)
        draw.text((ax2_l - 25 - (tb[2] - tb[0]), y - (tb[3] - tb[1]) / 2), f"{v}", font=f_tick, fill=axis_c)

    draw.line([(ax2_l, ax2_t), (ax2_l, ax2_b)], fill=axis_c, width=4)
    draw.line([(ax2_l, ax2_b), (ax2_r, ax2_b)], fill=axis_c, width=4)
    draw.text((1660, 540), "Umur\n(Hari)", font=f_axis, fill=axis_c)

    groups_b = [
        ("Tanpa Sleep\n(Always Active)", 2.43, 1.94),
        ("Deep-Sleep Saja\n(delay 60 ms)", 25.99, 20.79),
        ("Deep + Light-Sleep\n(Implementasi)", 26.47, 21.18),
    ]
    g_slot = (ax2_r - ax2_l) / len(groups_b)
    gb_w = 135
    gap = 20
    for idx, (label, ideal_d, eff_d) in enumerate(groups_b):
        cx = ax2_l + g_slot * (idx + 0.5)
        # Bar 1: Ideal 100%
        x1_l = cx - gap / 2 - gb_w
        y1 = ax2_b - (ideal_d / max_days) * (ax2_b - ax2_t)
        draw.rectangle([x1_l, y1, x1_l + gb_w, ax2_b], fill=navy, outline=(20, 30, 40), width=3)
        draw_centered_text(draw, x1_l + gb_w / 2, y1 - 32, f"{ideal_d:.1f}".replace(".", ","), f_val, fill=navy)

        # Bar 2: Efektif 80%
        x2_l = cx + gap / 2
        y2 = ax2_b - (eff_d / max_days) * (ax2_b - ax2_t)
        draw.rectangle([x2_l, y2, x2_l + gb_w, ax2_b], fill=light_navy, outline=(20, 30, 40), width=3)
        draw_centered_text(draw, x2_l + gb_w / 2, y2 - 32, f"{eff_d:.1f}".replace(".", ","), f_val, fill=(45, 78, 120))

        draw_centered_text(draw, cx, ax2_b + 65, label, f_tick, fill=(25, 30, 40), line_spacing=6)

    # Legend for Panel (b) - cleanly placed above the short "Tanpa Sleep" bar
    lx, ly = 1845, 170
    draw.rounded_rectangle([lx, ly, lx + 430, ly + 128], radius=12, fill=(250, 251, 253), outline=(185, 195, 210), width=3)
    draw.rectangle([lx + 22, ly + 24, lx + 58, ly + 54], fill=navy, outline=(20, 30, 40), width=2)
    draw.text((lx + 74, ly + 23), "Kapasitas Ideal (100%)", font=f_leg, fill=(20, 30, 45))
    draw.rectangle([lx + 22, ly + 74, lx + 58, ly + 104], fill=light_navy, outline=(20, 30, 40), width=2)
    draw.text((lx + 74, ly + 73), "Kapasitas Efektif (80%)", font=f_leg, fill=(20, 30, 45))

    # Footer note
    draw_centered_text(
        draw, W / 2, H - 55,
        "Data diukur dengan multimeter digital DT-830B seri pada suplai 5,0 V (Siklus #5: t_aktif = 170,38 ms, t_light = 240,65 ms, t_deep = 120 s).",
        f_leg, fill=slate
    )

    img_final = img.resize((1600, 660), Image.Resampling.LANCZOS)
    out_path = OUT_DIR / "fig_analisis_daya.png"
    img_final.save(out_path, dpi=(300, 300))
    print(f"Saved {out_path}")


if __name__ == "__main__":
    make_architecture_and_cycle_figure()
    make_power_analysis_figure()
