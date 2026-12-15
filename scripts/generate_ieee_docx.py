#!/usr/bin/env python3
"""
Generate an editable Microsoft Word (.docx) document formatted to IEEE
two-column conference paper standards, matching paper/makalah_ieee.tex.
Output: paper/makalah_ieee.docx
"""

from pathlib import Path
from docx import Document
from docx.shared import Inches, Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

ROOT = Path(__file__).resolve().parent.parent
PAPER_DIR = ROOT / "paper"
OUT_DOCX = PAPER_DIR / "makalah_ieee.docx"


def set_section_columns(section, num_cols: int, space_twips: int = 360):
    sectPr = section._sectPr
    cols = sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sectPr.append(cols)
    cols.set(qn("w:num"), str(num_cols))
    cols.set(qn("w:space"), str(space_twips))
    cols.set(qn("w:equalWidth"), "1")


def configure_page(section):
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(19)
    section.bottom_margin = Mm(25.4)
    section.left_margin = Mm(14.3)
    section.right_margin = Mm(14.3)


def set_table_ieee_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '  <w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '  <w:left w:val="none"/>'
        '  <w:right w:val="none"/>'
        '  <w:insideH w:val="none"/>'
        '  <w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)


def set_row_bottom_border(row, sz="6"):
    for cell in row.cells:
        tcPr = cell._tc.get_or_add_tcPr()
        tcBorders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/>'
            '</w:tcBorders>'
        )
        tcPr.append(tcBorders)


def set_cell_margins(cell, top=40, bottom=40, left=60, right=60):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'  <w:top w:w="{top}" w:type="dxa"/>'
        f'  <w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'  <w:left w:w="{left}" w:type="dxa"/>'
        f'  <w:right w:w="{right}" w:type="dxa"/>'
        '</w:tcMar>'
    )
    tcPr.append(tcMar)


def add_run(p, text, size=10, bold=False, italic=False, font_name="Times New Roman"):
    r = p.add_run(text)
    r.font.name = font_name
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    r.font.color.rgb = RGBColor(0, 0, 0)
    return r


def add_body(doc, segments, indent=True, space_after=4):
    """segments: list of tuples (text, bold, italic, mono)"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.05
    if indent:
        p.paragraph_format.first_line_indent = Inches(0.15)
    for seg in segments:
        txt = seg[0]
        b = seg[1] if len(seg) > 1 else False
        it = seg[2] if len(seg) > 2 else False
        mono = seg[3] if len(seg) > 3 else False
        fname = "Courier New" if mono else "Times New Roman"
        fsize = 8.5 if mono else 10
        add_run(p, txt, size=fsize, bold=b, italic=it, font_name=fname)
    return p


def add_sec_heading(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    add_run(p, text, size=10, bold=False)
    return p


def add_sub_heading(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    add_run(p, text, size=10, italic=True)
    return p


def add_equation(doc, eq_text, eq_num):
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    c0, c1 = tbl.rows[0].cells
    c0.width = Inches(2.85)
    c1.width = Inches(0.55)
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(3)
    p0.paragraph_format.space_after = Pt(3)
    add_run(p0, eq_text, size=9.5, italic=True)

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(3)
    p1.paragraph_format.space_after = Pt(3)
    add_run(p1, f"({eq_num})", size=9.5)


def add_table_caption(doc, label, title):
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_before = Pt(6)
    p1.paragraph_format.space_after = Pt(1)
    p1.paragraph_format.keep_with_next = True
    add_run(p1, label, size=8)

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(3)
    p2.paragraph_format.keep_with_next = True
    add_run(p2, title.upper(), size=8)


def add_ieee_table(doc, headers, rows, col_widths_in, align_cols=None, footer=None):
    tbl = doc.add_table(rows=len(rows) + 1 + (1 if footer else 0), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_ieee_borders(tbl)

    # Header
    hdr_row = tbl.rows[0]
    set_row_bottom_border(hdr_row, sz="4")
    for idx, h in enumerate(headers):
        cell = hdr_row.cells[idx]
        cell.width = Inches(col_widths_in[idx])
        set_cell_margins(cell, top=35, bottom=35, left=45, right=45)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (align_cols and align_cols[idx] == "c") else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_run(p, h, size=8, bold=True)

    # Data rows
    for r_idx, r_data in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        is_bold_row = False
        if isinstance(r_data, tuple) and r_data[0] == "__BOLD__":
            is_bold_row = True
            r_data = r_data[1]
        for c_idx, val in enumerate(r_data):
            cell = row.cells[c_idx]
            cell.width = Inches(col_widths_in[c_idx])
            set_cell_margins(cell, top=30, bottom=30, left=45, right=45)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (align_cols and align_cols[c_idx] == "c") else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_run(p, val, size=8, bold=is_bold_row)

    if footer:
        f_row = tbl.rows[-1]
        set_row_bottom_border(tbl.rows[-2], sz="4")
        merged = f_row.cells[0]
        for c in f_row.cells[1:]:
            merged = merged.merge(c)
        set_cell_margins(merged, top=35, bottom=35, left=45, right=45)
        p = merged.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_run(p, footer, size=7.5, bold=True)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_figure(doc, img_path: Path, width_in: float, caption: str):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(6)
    add_run(p_cap, caption, size=8)


def build_docx():
    doc = Document()
    sec1 = doc.sections[0]
    configure_page(sec1)
    set_section_columns(sec1, 1)

    # Normal style defaults
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10)

    # Title (IEEE 24pt centered)
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(10)
    add_run(
        p_title,
        "Perancangan Node Sensor Level Air Tandon Hemat Energi Berbasis ESP32 dan HC-SR04 dengan Kombinasi Light-Sleep dan Deep-Sleep",
        size=22,
    )

    # Author block
    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_before = Pt(0)
    p_auth.paragraph_format.space_after = Pt(2)
    add_run(p_auth, "Yoga Andreas Hutajulu", size=11)

    p_aff = doc.add_paragraph()
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.space_before = Pt(0)
    p_aff.paragraph_format.space_after = Pt(12)
    add_run(
        p_aff,
        "NRP 5024241021, Departemen Teknik Komputer\n"
        "Institut Teknologi Sepuluh Nopember\n"
        "Surabaya, Indonesia",
        size=10,
    )

    # Section 2: Two-column body (continuous)
    sec2 = doc.add_section(WD_SECTION.CONTINUOUS)
    configure_page(sec2)
    set_section_columns(sec2, 2, space_twips=360)

    # Abstrak (9pt bold, italic label)
    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.space_before = Pt(0)
    p_abs.paragraph_format.space_after = Pt(4)
    p_abs.paragraph_format.line_spacing = 1.03
    add_run(p_abs, "Abstrak—", size=9, bold=True, italic=True)
    add_run(
        p_abs,
        "Pemantauan ketinggian air tandon bertenaga baterai menuntut pengelolaan daya yang ketat karena perubahan permukaan air berlangsung lambat dalam skala menit hingga jam. Makalah ini memaparkan perancangan dan pengujian node sensor level air tandon berbasis ESP32 DevKit (Arduino-ESP32 Core 3.x) serta sensor ultrasonik HC-SR04. Pengukuran lebar pulsa ECHO memanfaatkan hardware timer 1 MHz (gptimer) bersama interupsi tepi naik-turun GPIO dan batas waktu one-shot 30 ms. Dalam satu siklus, mikrokontroler mengambil lima sampel ping yang disaring menggunakan filter median, memanfaatkan mode light-sleep selama 60 ms pada jeda wajib antar-ping, lalu masuk ke mode deep-sleep selama 120 detik dengan penyimpanan status siklus pada memori RTC. Frekuensi CPU diturunkan menjadi 80 MHz dengan modul Wi-Fi dan Bluetooth nonaktif. Pada pengujian Siklus #5, filter median mempertahankan pembacaan jarak di 193,25 cm meskipun ping pertama mengalami timeout dan ping keempat memunculkan anomali 11,15 cm. Pengukuran arus seri menggunakan multimeter digital DT-830B pada suplai 5,0 V mencatat 34,30 mA pada fase aktif (170,38 ms), 5,05 mA pada light-sleep (240,65 ms), dan 3,10 mA pada deep-sleep (120 s). Arus rata-rata siklus turun menjadi 3,148 mA atau hemat 90,82% dibanding operasi aktif terus-menerus, sehingga estimasi umur baterai 2000 mAh meningkat dari 58,3 jam (2,4 hari) menjadi 635,3 jam (26,5 hari) ideal dan 508,3 jam (21,2 hari) pada kapasitas efektif 80%.",
        size=9,
        bold=True,
    )

    p_kw = doc.add_paragraph()
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.space_before = Pt(0)
    p_kw.paragraph_format.space_after = Pt(8)
    add_run(p_kw, "Kata Kunci—", size=9, bold=True, italic=True)
    add_run(
        p_kw,
        "ESP32, HC-SR04, light-sleep, deep-sleep, hardware timer, hemat energi, level air tandon.",
        size=9,
        bold=True,
    )

    # I. PENDAHULUAN
    add_sec_heading(doc, "I. PENDAHULUAN")
    add_body(doc, [
        ("Tandon air rumah tangga dan gedung umumnya terpasang di atap atau menara yang jauh dari stopkontak listrik. Pengoperasian node pemantau ketinggian air dengan baterai membuat konsumsi arus menjadi batasan utama perancangan. Mikrokontroler ESP32 yang dibiarkan aktif terus-menerus menarik arus puluhan miliampere, sehingga baterai berkapasitas 2000 mAh habis dalam waktu dua hingga tiga hari.",),
    ])
    add_body(doc, [
        ("Karakteristik ketinggian air di dalam tandon berubah lambat. Pengambilan data setiap dua menit sudah mencukupi untuk memantau pengisian maupun pemakaian air. Kondisi ini memberi ruang bagi mikrokontroler untuk mematikan sebagian besar rangkaian internal selama jeda antar-pengukuran melalui mode ",),
        ("deep-sleep", False, True),
        (" [2].",),
    ])
    add_body(doc, [
        ("Sensor ultrasonik HC-SR04 bekerja dengan memancarkan gelombang 40 kHz dan menghasilkan pulsa ",),
        ("ECHO", False, True),
        (" yang lebarnya sebanding dengan waktu tempuh pantulan [1]. Di lapangan, permukaan air dapat beriak dan memicu pantulan palsu sesaat. Pengambilan beberapa ping berturut-turut yang diolah dengan filter median mampu menolak pencilan tersebut. Namun, lembar data HC-SR04 mewajibkan jeda minimal 60 ms antar-trigger agar sisa gema dari ping sebelumnya meredam dan tidak mengganggu pengukuran berikutnya [1].",),
    ])
    add_body(doc, [
        ("Menunggu jeda 60 ms dengan fungsi ",),
        ("delay()", False, False, True),
        (" membuat CPU tetap aktif dengan arus penuh. Sebaliknya, penggunaan ",),
        ("deep-sleep", False, True),
        (" pada jeda 60 ms tidak tepat karena proses ",),
        ("cold boot", False, True),
        (" ESP32 memakan waktu ratusan milidetik dan menghapus isi RAM utama, termasuk larik sampel ping yang sedang dikumpulkan. Mode ",),
        ("light-sleep", False, True),
        (" menjawab kendala ini karena menghentikan clock CPU dengan waktu bangun di bawah 3 ms sambil mempertahankan seluruh variabel di RAM [2].",),
    ])
    add_body(doc, [
        ("Makalah ini menguraikan perancangan perangkat keras, implementasi perangkat lunak pada ",),
        ("Arduino-ESP32 Core 3.x", False, True),
        (", pengukuran arus aktual pada setiap fase kerja, serta analisis umur baterai 2000 mAh untuk node pemantau level air tandon.",),
    ])

    # II. PERANCANGAN SISTEM
    add_sec_heading(doc, "II. PERANCANGAN SISTEM")
    add_sub_heading(doc, "A. Arsitektur Perangkat Keras")
    add_body(doc, [
        ("Node sensor tersusun atas ESP32 DevKit, sensor ultrasonik HC-SR04, dan rangkaian pembagi tegangan pada jalur ",),
        ("ECHO", False, True),
        (". HC-SR04 beroperasi pada tegangan 5,0 V dan menghasilkan logika ",),
        ("HIGH", False, True),
        (" 5 V pada pin ",),
        ("ECHO", False, True),
        (", sedangkan batas tegangan pin GPIO ESP32 adalah 3,6 V [2]. Resistor metal film R1 = 1 kΩ dan R2 = 2 kΩ dipasang seri dari pin ",),
        ("ECHO", False, True),
        (" ke ",),
        ("ground", False, True),
        (" dengan titik tengah dihubungkan ke ",),
        ("GPIO 27", False, False, True),
        (", sehingga tegangan masukan turun menjadi:",),
    ])
    add_equation(doc, "V_GPIO = 5,0 × R2 / (R1 + R2) = 5,0 × 2 / (1 + 2) = 3,33 V", 1)
    add_body(doc, [
        ("Pin ",),
        ("TRIG", False, True),
        (" dihubungkan langsung ke ",),
        ("GPIO 26", False, False, True),
        (" karena ambang logika ",),
        ("HIGH", False, True),
        (" masukan TTL HC-SR04 masih menerima sinyal 3,3 V. Pemetaan lengkap koneksi pin dicantumkan pada Tabel I.",),
    ], indent=False)

    add_table_caption(doc, "TABEL I", "Pemetaan Koneksi Pin Perangkat Keras")
    add_ieee_table(
        doc,
        ["Pin / Modul", "Koneksi ESP32", "Keterangan"],
        [
            ["Step-Down OUT+ (5,0 V)", "VIN (5V) & VCC HC-SR04", "Multimeter seri sebelum cabang VIN + VCC"],
            ["Step-Down OUT-", "GND & GND HC-SR04", "Common ground seluruh rangkaian"],
            ["TRIG HC-SR04", "GPIO 26", "Langsung (pulsa pemicu 10 µs)"],
            ["ECHO HC-SR04", "GPIO 27", "Pembagi tegangan 1 kΩ dan 2 kΩ (5 V → 3,33 V)"],
        ],
        [1.0, 0.95, 1.45],
    )

    add_body(doc, [
        ("Catu daya pengujian menggunakan dua sel baterai Li-Ion 18650 tersusun seri (7,4–8,4 V) yang diturunkan ke 5,0 V memakai modul ",),
        ("step-down", False, True),
        (" LM2596. Pada saat pengukuran arus, kabel USB ke komputer dilepas agar tidak ada arus yang mengalir melalui jalur USB. Multimeter digital DT-830B dihubungkan seri antara keluaran positif LM2596 dan cabang ",),
        ("VIN", False, False, True),
        (" ESP32 bersama ",),
        ("VCC", False, False, True),
        (" HC-SR04. Dokumentasi perakitan di breadboard tampak pada Gambar 1, sedangkan diagram blok perangkat keras dan alur siklus kerja diperlihatkan pada Gambar 2.",),
    ])

    add_figure(
        doc,
        ROOT / "assets" / "rangkaian_level_air.jpeg",
        3.35,
        "Gambar 1. Dokumentasi perakitan node ESP32 DevKit, HC-SR04, pembagi tegangan 1 kΩ/2 kΩ, baterai Li-Ion 18650 2S dengan step-down LM2596, dan pengukuran arus seri pada multimeter digital DT-830B.",
    )

    add_sub_heading(doc, "B. Strategi Manajemen Daya")
    add_body(doc, [
        ("Penghematan daya dirancang berlapis sesuai kebutuhan waktu tiap operasi:",),
    ], space_after=2)
    add_body(doc, [
        ("1) Penurunan clock dan penonaktifan radio: ", True),
        ("Frekuensi CPU diatur ke 80 MHz melalui ",),
        ("setCpuFrequencyMhz(80)", False, False, True),
        (" sebelum inisialisasi UART dan timer. Pustaka Wi-Fi dan Bluetooth tidak dipanggil sama sekali sehingga subsistem RF tetap padam sejak awal boot.",),
    ], indent=False, space_after=3)
    add_body(doc, [
        ("2) Mode light-sleep (60 ms antar-ping): ", True),
        ("Dalam satu siklus diambil lima ping, sehingga terdapat empat jeda wajib 60 ms (total sekitar 240 ms). Memasuki ",),
        ("esp_light_sleep_start()", False, False, True),
        (" pada empat jeda ini memutus clock CPU sambil menjaga array sampel di RAM tetap utuh. Jeda 60 ms tidak ditambahkan setelah ping kelima karena sistem langsung beralih ke ",),
        ("deep-sleep", False, True),
        (".",),
    ], indent=False, space_after=3)
    add_body(doc, [
        ("3) Mode deep-sleep (120 detik antar-siklus): ", True),
        ("Setelah perhitungan level air selesai, ESP32 memanggil ",),
        ("esp_deep_sleep_start()", False, False, True),
        (" dengan sumber bangun ",),
        ("RTC timer", False, True),
        (". Tiga variabel ringkas (",),
        ("bootCount", False, False, True),
        (", ",),
        ("hasLastReading", False, False, True),
        (", dan ",),
        ("lastWaterHeightCm", False, False, True),
        (") disimpan menggunakan atribut ",),
        ("RTC_DATA_ATTR", False, False, True),
        (" agar nilai siklus sebelumnya tetap terbaca saat bangun kembali.",),
    ], indent=False, space_after=3)
    add_body(doc, [
        ("4) Opsi power-gating sensor: ", True),
        ("Perangkat lunak turut menyediakan makro kompilasi ",),
        ("USE_POWER_GATING", False, False, True),
        (" pada ",),
        ("GPIO 25", False, False, True),
        (" dengan penguncian status pin (",),
        ("gpio_hold_en", False, False, True),
        (") bagi pengembangan lanjutan yang menambahkan saklar MOSFET eksternal untuk memutus suplai 5 V HC-SR04 selama ",),
        ("deep-sleep", False, True),
        (".",),
    ], indent=False, space_after=4)

    # Full-width section for Gambar 2
    sec_fig2 = doc.add_section(WD_SECTION.CONTINUOUS)
    configure_page(sec_fig2)
    set_section_columns(sec_fig2, 1)
    add_figure(
        doc,
        PAPER_DIR / "fig_arsitektur_siklus.png",
        6.9,
        "Gambar 2. Rancangan sistem node sensor level air tandon: (a) arsitektur perangkat keras beserta titik pemasangan multimeter seri pada rel 5,0 V, dan (b) alur transisi mode aktif, light-sleep 60 ms antar-ping, serta deep-sleep 120 detik antar-siklus.",
    )

    # Back to 2 columns
    sec3 = doc.add_section(WD_SECTION.CONTINUOUS)
    configure_page(sec3)
    set_section_columns(sec3, 2, space_twips=360)

    # III. IMPLEMENTASI PERANGKAT LUNAK
    add_sec_heading(doc, "III. IMPLEMENTASI PERANGKAT LUNAK")
    add_sub_heading(doc, "A. Pengukuran Pulsa ECHO dengan Hardware Timer Core 3.x")
    add_body(doc, [
        ("Versi ",),
        ("Arduino-ESP32 Core 3.x", False, True),
        (" memindahkan implementasi ",),
        ("hardware timer", False, True),
        (" ke driver ",),
        ("gptimer", False, False, True),
        (" ESP-IDF 5.x dengan antarmuka fungsi baru [3]. Pemanggilan ",),
        ("timerBegin(1000000)", False, False, True),
        (" mengalokasikan timer beresolusi 1 µs per ",),
        ("tick", False, True),
        (" dan langsung mengaktifkan penghitung. Fungsi ",),
        ("measureEchoPulseUs()", False, False, True),
        (" segera memanggil ",),
        ("timerStop()", False, False, True),
        (" sebelum memasang ISR batas waktu (",),
        ("timerAttachInterrupt", False, False, True),
        ("), mengatur ulang nilai penghitung ke nol (",),
        ("timerWrite", False, False, True),
        ("), dan mengaktifkan alarm ",),
        ("one-shot", False, True),
        (" 30.000 µs melalui ",),
        ("timerAlarm(echoTimer, 30000, false, 0)", False, False, True),
        (".",),
    ])
    add_body(doc, [
        ("Batas waktu 30 ms setara jarak sekitar 514 cm, melampaui jangkauan maksimum HC-SR04 sebesar 400 cm. Tepi naik dan tepi turun sinyal pada ",),
        ("GPIO 27", False, False, True),
        (" ditangani ISR ",),
        ("onEchoChange()", False, False, True),
        (" ber-atribut ",),
        ("IRAM_ATTR", False, False, True),
        (" yang membaca langsung ",),
        ("timerRead(echoTimer)", False, False, True),
        (". Setelah satu ping selesai atau mencapai ",),
        ("timeout", False, True),
        (", interupsi GPIO dilepas dan ",),
        ("timerEnd()", False, False, True),
        (" dipanggil. Penutupan ",),
        ("gptimer", False, False, True),
        (" sebelum masuk ",),
        ("light-sleep", False, True),
        (" mencegah terkuncinya manajemen daya APB maupun kerusakan register timer saat bangun [3].",),
    ])
    add_body(doc, [
        ("Durasi pulsa t_ECHO (µs) dikonversi menjadi jarak d (cm) memakai kecepatan rambat bunyi di udara 0,0343 cm/µs:",),
    ])
    add_equation(doc, "d = (t_ECHO × 0,0343) / 2", 2)
    add_body(doc, [
        ("Sampel yang berada di rentang sah HC-SR04 (2–400 cm) diurutkan dengan ",),
        ("insertion sort", False, True),
        (" lalu diambil nilai tengahnya (d_median). Tinggi air h_air dan persentase isi P dihitung terhadap tinggi tandon H_tandon = 100 cm dan zona mati sensor H_offset = 10 cm (H_maks = 90 cm):",),
    ], indent=False)
    add_equation(doc, "h_air = min(max(H_tandon − d_median, 0), H_maks);   P = (h_air / H_maks) × 100%", 3)
    add_body(doc, [
        ("Status tandon dikelompokkan menjadi ",),
        ("PENUH", False, True),
        (" (P ≥ 80%), ",),
        ("NORMAL", False, True),
        (" (30% ≤ P < 80%), ",),
        ("RENDAH", False, True),
        (" (10% ≤ P < 30%), dan ",),
        ("KRITIS / HAMPIR KOSONG", False, True),
        (" (P < 10%).",),
    ], indent=False)

    add_sub_heading(doc, "B. Pemisahan Kode Produksi dan Prosedur Pengukuran Arus")
    add_body(doc, [
        ("Kode sumber pada repositori proyek [4] dipisahkan menjadi dua berkas sketch agar kode utama tetap ringkas:",),
    ], space_after=2)
    add_body(doc, [
        ("• ", True),
        ("src/level_air_tandon/level_air_tandon.ino", False, False, True),
        (": kode produksi sesuai spesifikasi tugas (",),
        ("light-sleep", False, True),
        (" 60 ms, ",),
        ("deep-sleep", False, True),
        (" 120 detik), dilengkapi pencatatan durasi aktual setiap fase menggunakan ",),
        ("esp_timer_get_time()", False, False, True),
        (".",),
    ], indent=False, space_after=2)
    add_body(doc, [
        ("• ", True),
        ("src/demo_ukur_arus/demo_ukur_arus.ino", False, False, True),
        (": kode pengujian arus yang menahan fase aktif, ",),
        ("light-sleep", False, True),
        (", dan ",),
        ("deep-sleep", False, True),
        (" masing-masing selama 5 detik secara berurutan.",),
    ], indent=False, space_after=4)
    add_body(doc, [
        ("Pemisahan ini diperlukan karena fase aktif (170,38 ms) dan jeda ",),
        ("light-sleep", False, True),
        (" (60 ms) jauh lebih cepat daripada waktu stabilisasi pembacaan multimeter digital (1–2 detik). Pada sketch pengujian, LED bawaan papan (",),
        ("GPIO 2", False, False, True),
        (") berkedip 1 kali sebelum fase aktif, 2 kali sebelum ",),
        ("light-sleep", False, True),
        (", dan 3 kali sebelum ",),
        ("deep-sleep", False, True),
        (". Selama jendela 5 detik tiap fase berlangsung, LED selalu dipadamkan agar arus LED tidak ikut terbaca multimeter. Skala ",),
        ("DCA 200m", False, False, True),
        (" dipakai untuk mengukur fase aktif karena arus melebihi 20 mA (skala ",),
        ("DCA 20m", False, False, True),
        (" menampilkan indikator ",),
        ("over-range", False, True),
        (" \"1\"), sedangkan skala ",),
        ("DCA 20m", False, False, True),
        (" digunakan pada fase ",),
        ("light-sleep", False, True),
        (" dan ",),
        ("deep-sleep", False, True),
        (" untuk memperoleh resolusi dua angka desimal.",),
    ])

    # IV. HASIL PENGUJIAN DAN ANALISIS
    add_sec_heading(doc, "IV. HASIL PENGUJIAN DAN ANALISIS")
    add_sub_heading(doc, "A. Pengujian Pembacaan Sensor dan Evaluasi Filter Median")
    add_body(doc, [
        ("Pengujian fungsi dilakukan pada mode produksi hingga mencapai beberapa siklus bangun otomatis dari ",),
        ("deep-sleep", False, True),
        (". Tabel II menyajikan rekaman lengkap lima ping dari Serial Monitor pada Siklus #5 (sumber bangun ",),
        ("ESP_SLEEP_WAKEUP_TIMER", False, False, True),
        (", CPU 80 MHz).",),
    ])

    add_table_caption(doc, "TABEL II", "Rekaman Hasil Lima Ping Sensor pada Siklus #5")
    add_ieee_table(
        doc,
        ["Ping", "Pulsa ECHO (µs)", "Jarak (cm)", "Status"],
        [
            ["1/5", "0", "0,00", "Invalid / Timeout"],
            ["2/5", "11.266", "193,21", "Valid"],
            ["3/5", "11.271", "193,30", "Valid"],
            ["4/5", "650", "11,15", "Valid (Anomali)"],
            ["5/5", "11.272", "193,31", "Valid"],
        ],
        [0.5, 0.95, 0.75, 1.2],
        align_cols=["c", "c", "c", "c"],
        footer="Median (4 valid): 193,25 cm  |  Rata-rata Biasa: 147,74 cm",
    )

    add_body(doc, [
        ("Data pada Tabel II memperlihatkan dua kejadian nyata yang lazim ditemui pada sensor ultrasonik. Pertama, ping ke-1 tidak menerima pantulan balik (",),
        ("ECHO = 0 µs", False, False, True),
        (") dan segera dihentikan oleh alarm ",),
        ("one-shot", False, True),
        (" 30 ms tanpa memblokir program. Kedua, ping ke-4 menghasilkan pembacaan anomali 11,15 cm di tengah tiga pembacaan konsisten (193,21 cm, 193,30 cm, dan 193,31 cm). Jika sistem memakai rata-rata aritmetika atas keempat sampel valid, jarak keluaran meleset ke 147,74 cm dengan galat sebesar 45,51 cm. Penggunaan filter median menolak anomali ping ke-4 dan menjaga hasil di 193,25 cm, berselisih di bawah 0,1 cm dari nilai sebenarnya. Pada pengujian bangku tersebut, sensor diarahkan ke bidang berjarak sekitar 193 cm yang melampaui H_tandon = 100 cm, sehingga pembatas ",),
        ("constrain()", False, False, True),
        (" mengunci tinggi air pada 0,00 cm dari 90,0 cm (status ",),
        ("KRITIS / HAMPIR KOSONG", False, True),
        (").",),
    ])
    add_body(doc, [
        ("Dari pencatatan ",),
        ("esp_timer_get_time()", False, False, True),
        (" pada Siklus #5, diperoleh durasi aktual fase aktif di dalam ",),
        ("setup()", False, False, True),
        (" sebesar 156,35 ms, total durasi aktif sejak inisialisasi boot ESP-IDF sebesar 170,38 ms, total empat jeda ",),
        ("light-sleep", False, True),
        (" sebesar 240,65 ms, dan durasi ",),
        ("deep-sleep", False, True),
        (" tepat 120 detik.",),
    ])

    # Full-width section for Tabel III & Gambar 3
    sec_t3 = doc.add_section(WD_SECTION.CONTINUOUS)
    configure_page(sec_t3)
    set_section_columns(sec_t3, 1)

    add_table_caption(doc, "TABEL III", "Hasil Pengukuran Arus Tiap Fase, Durasi Aktual Siklus #5, dan Distribusi Muatan Listrik")
    add_ieee_table(
        doc,
        ["Fase Operasi", "Skala Meter", "Arus I (mA)", "Selisih vs Aktif", "Durasi t (ms)", "Muatan Q (mA·s)", "Porsi Energi"],
        [
            ["1. Aktif (Boot + 80 MHz + 5× ping + Serial)", "DCA 200m", "34,30", "–", "170,38", "5,8440", "1,54%"],
            ["2. Light-Sleep (4× jeda 60 ms antar-ping)", "DCA 20m", "5,05", "−85,3%", "240,65", "1,2153", "0,32%"],
            ["3. Deep-Sleep (Jeda 2 menit antar-siklus)", "DCA 20m", "3,10", "−91,0%", "120.000,00", "372,0000", "98,14%"],
            ("__BOLD__", ["Total 1 Siklus", "–", "–", "–", "120.411,03", "379,0593", "100,00%"]),
        ],
        [2.3, 0.75, 0.72, 0.85, 0.88, 0.90, 0.72],
        align_cols=["l", "c", "c", "c", "c", "c", "c"],
    )

    add_figure(
        doc,
        PAPER_DIR / "fig_analisis_daya.png",
        6.9,
        "Gambar 3. Evaluasi daya node sensor: (a) arus konsumsi terukur pada tiap fase kerja beserta arus rata-rata siklus, dan (b) perbandingan estimasi umur baterai 2000 mAh (kapasitas ideal 100% dan efektif 80%) antar-skenario manajemen daya.",
    )

    # Back to 2 columns for IV.B
    sec4 = doc.add_section(WD_SECTION.CONTINUOUS)
    configure_page(sec4)
    set_section_columns(sec4, 2, space_twips=360)

    add_sub_heading(doc, "B. Hasil Pengukuran Arus dan Perhitungan Umur Baterai 2000 mAh")
    add_body(doc, [
        ("Hasil pengukuran arus seri dengan DT-830B dan durasi aktual Siklus #5 dirangkum pada Tabel III. Transisi dari fase aktif (34,30 mA) ke ",),
        ("light-sleep", False, True),
        (" (5,05 mA) menurunkan konsumsi arus sebesar 85,3%, sedangkan transisi ke ",),
        ("deep-sleep", False, True),
        (" (3,10 mA) menurunkannya sebesar 91,0%.",),
    ])
    add_body(doc, [
        ("Periode satu siklus penuh adalah penjumlahan durasi ketiga fase:",),
    ])
    add_equation(doc, "T_siklus = 0,17038 + 0,24065 + 120 = 120,41103 s", 4)
    add_body(doc, [
        ("Arus rata-rata siklus (I_avg) dihitung sebagai total muatan dibagi periode siklus:",),
    ], indent=False)
    add_equation(doc, "I_avg = (5,8440 + 1,2153 + 372,0000) / 120,41103 = 3,1480 mA", 5)
    add_body(doc, [
        ("Untuk baterai berkapasitas C = 2000 mAh, estimasi umur pakai ideal (100%) dan umur pakai efektif (faktor 80% atau 1600 mAh untuk memperhitungkan batas tegangan ",),
        ("cut-off", False, True),
        (" dan ",),
        ("self-discharge", False, True),
        (" baterai Li-Ion) adalah:",),
    ], indent=False)
    add_equation(doc, "L_ideal = 2000 / 3,1480 = 635,3 jam ≈ 26,5 hari", 6)
    add_equation(doc, "L_efektif = (2000 × 0,8) / 3,1480 = 508,3 jam ≈ 21,2 hari", 7)
    add_body(doc, [
        ("Perbandingan arus tiap fase dan estimasi umur baterai terhadap skenario pembanding ditampilkan pada Gambar 3 serta dirinci pada Tabel IV. Seluruh perhitungan telah diverifikasi melalui skrip otomatis ",),
        ("scripts/hitung_baterai.py", False, False, True),
        (" pada repositori proyek [4].",),
    ])

    # Full-width section for Tabel IV
    sec_t4 = doc.add_section(WD_SECTION.CONTINUOUS)
    configure_page(sec_t4)
    set_section_columns(sec_t4, 1)

    add_table_caption(doc, "TABEL IV", "Perbandingan Skenario Konsumsi Daya dan Estimasi Umur Baterai 2000 mAh")
    add_ieee_table(
        doc,
        ["Skenario Operasi (Baterai 2000 mAh)", "I_avg (mA)", "Ideal (100%)", "Efektif (80%)", "Keterangan"],
        [
            ["1. Tanpa Sleep (Always Active)", "34,3000", "58,3 jam (2,4 hari)", "46,6 jam (1,9 hari)", "Aktif terus-menerus pada 80 MHz"],
            ["2. Deep-Sleep Saja (delay 60 ms)", "3,2065", "623,7 jam (26,0 hari)", "499,0 jam (20,8 hari)", "Jeda 4 × 60 ms tetap di 34,30 mA"],
            ("__BOLD__", ["3. Deep-Sleep + Light-Sleep (Aktual)", "3,1480", "635,3 jam (26,5 hari)", "508,3 jam (21,2 hari)", "Hemat 90,82% (10,9× lebih awet)"]),
            ["4. Sensitivitas (+150 ms ROM boot)", "3,1868", "627,6 jam (26,1 hari)", "502,1 jam (20,9 hari)", "Pergeseran < 1,3% dari hasil aktual"],
            ["5. Proyeksi Bare ESP32 + Power-Gating", "0,1044", "19.164,6 jam (798,5 hari)", "15.331,7 jam (638,8 hari)", "I_deep = 0,05 mA, I_light = 3,00 mA"],
        ],
        [2.05, 0.72, 1.35, 1.35, 1.65],
        align_cols=["l", "c", "c", "c", "l"],
    )

    # Back to 2 columns for IV.C, V, Referensi
    sec5 = doc.add_section(WD_SECTION.CONTINUOUS)
    configure_page(sec5)
    set_section_columns(sec5, 2, space_twips=360)

    add_sub_heading(doc, "C. Analisis Arus Baseline dan Potensi Optimasi Perangkat Keras")
    add_body(doc, [
        ("Penerapan kombinasi ",),
        ("light-sleep", False, True),
        (" dan ",),
        ("deep-sleep", False, True),
        (" menurunkan arus rata-rata sebesar 90,82% serta memperpanjang umur baterai hingga 10,9 kali lipat dibanding operasi aktif penuh. Apabila tambahan waktu ",),
        ("ROM bootloader", False, True),
        (" sebelum ",),
        ("esp_timer", False, False, True),
        (" berjalan diperhitungkan (+150 ms pada Skenario 4), I_avg hanya bergeser 1,23% menjadi 3,1868 mA (26,1 hari ideal), menandakan hasil perhitungan tidak sensitif terhadap variasi singkat waktu boot.",),
    ])
    add_body(doc, [
        ("Dari Tabel III, porsi energi fase ",),
        ("deep-sleep", False, True),
        (" mencapai 98,14% (372,0 mA·s) dari total muatan siklus. Nilai arus tidur 3,10 mA masih berada di atas spesifikasi inti chip ESP32 (≈ 10 µA [2]) karena papan DevKit memiliki beban diam dari LED indikator daya, regulator linear AMS1117, dan chip jembatan USB-UART, ditambah arus siaga HC-SR04 sekitar 2 mA yang tersambung langsung ke rel 5,0 V.",),
    ])
    add_body(doc, [
        ("Kondisi arus dasar 3,10 mA tersebut membuat kontribusi penghematan ",),
        ("light-sleep", False, True),
        (" terhadap Skenario 2 (hanya ",),
        ("deep-sleep", False, True),
        (" dengan ",),
        ("delay(60)", False, False, True),
        (") tampak kecil pada tingkat sistem DevKit (3,2065 mA menjadi 3,1480 mA). Namun pada jendela jeda 240,65 ms sendiri, ",),
        ("light-sleep", False, True),
        (" memangkas muatan sebesar 7,039 mA·s per siklus (turun 85,3%). Begitu beban diam papan dihilangkan melalui modul ESP32 polos, regulator LDO berarus diam rendah, serta pemutusan daya HC-SR04 via saklar MOSFET pada ",),
        ("GPIO 25", False, False, True),
        (" (Skenario 5 dengan I_deep = 0,05 mA dan I_light = 3,00 mA), peran ",),
        ("light-sleep", False, True),
        (" menjadi dominan: arus rata-rata total turun 37,5% dari 0,1669 mA (tanpa ",),
        ("light-sleep", False, True),
        (") menjadi 0,1044 mA, memperpanjang umur baterai 2000 mAh hingga 798,5 hari ideal atau 638,8 hari efektif.",),
    ])

    # V. KESIMPULAN
    add_sec_heading(doc, "V. KESIMPULAN")
    add_body(doc, [
        ("Node sensor level air tandon berbasis ESP32 DevKit (",),
        ("Arduino-ESP32 Core 3.x", False, True),
        (") dan HC-SR04 telah dirancang, diimplementasikan, serta diuji pada perangkat keras nyata. Pengukuran pulsa ",),
        ("ECHO", False, True),
        (" berbasis ",),
        ("hardware timer", False, True),
        (" 1 MHz dengan alarm ",),
        ("one-shot", False, True),
        (" 30 ms dan filter median lima sampel menangani kegagalan ",),
        ("timeout", False, True),
        (" maupun anomali pantulan 11,15 cm pada Siklus #5 dengan mempertahankan pembacaan di 193,25 cm.",),
    ])
    add_body(doc, [
        ("Pengukuran arus seri menggunakan multimeter DT-830B mencatat 34,30 mA pada fase aktif (170,38 ms), 5,05 mA pada ",),
        ("light-sleep", False, True),
        (" antar-ping (240,65 ms), dan 3,10 mA pada ",),
        ("deep-sleep", False, True),
        (" dua menit (120 s). Kombinasi kedua mode tidur tersebut menurunkan arus rata-rata menjadi 3,148 mA (penghematan 90,82%) sehingga umur baterai 2000 mAh meningkat dari 2,4 hari menjadi 26,5 hari ideal atau 21,2 hari efektif. Untuk menembus ketahanan di atas satu tahun pada implementasi lapangan, pengembangan berikutnya diarahkan pada penggunaan modul ESP32 tanpa rangkaian DevKit, regulator LDO berarus diam mikroampere, serta pengaktifan fitur ",),
        ("power-gating", False, True),
        (" HC-SR04 melalui saklar MOSFET pada ",),
        ("GPIO 25", False, False, True),
        (".",),
    ])

    # REFERENSI
    add_sec_heading(doc, "REFERENSI")
    refs = [
        ("[1] ElecFreaks, ", "Ultrasonic Ranging Module HC-SR04 Datasheet", ", 2013."),
        ("[2] Espressif Systems, ", "ESP32 Series Datasheet", ", Versi 4.7, Shanghai, Tiongkok, 2024."),
        ("[3] Espressif Systems, ", "Arduino-ESP32 Documentation (Core 3.x): General Purpose Timer and Sleep Modes", ", 2024. [Daring]. Tersedia: https://docs.espressif.com/projects/arduino-esp32/"),
        ("[4] Y. A. Hutajulu, ", "FP-Embedded-Systems: Node Sensor Level Air Tandon Hemat Energi (ESP32 + HC-SR04)", ", Repositori GitHub, 2026. [Daring]. Tersedia: https://github.com/MoriMoriMor/FP-Embedded-Systems"),
    ]
    for pre, title, post in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.22)
        p.paragraph_format.first_line_indent = Inches(-0.22)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2.5)
        add_run(p, pre, size=8)
        add_run(p, title, size=8, italic=True)
        add_run(p, post, size=8)

    doc.save(OUT_DOCX)
    print(f"Saved {OUT_DOCX}")


if __name__ == "__main__":
    build_docx()
