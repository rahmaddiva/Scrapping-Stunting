"""
Generate reports/SIGENTING_SUMBER.md — report of the SIGENTING 'sumber data'
dashboard for Kab. Tanah Laut (BKKBN SIGENTING UAT).

Figures were captured from the live SIGENTING admin-regency dashboard
(https://sigenting-git-fe-sigenting.apps.ocp-uat.bkkbn.go.id/admin/regency)
on 2026-12-08. Totals/percentages are COMPUTED here from the raw counters so
the tables are consistent. Personal data (NIK / nama individu) is deliberately
EXCLUDED — only aggregate counts are reported.

Run:  .venv/Scripts/python.exe scripts/make_sigenting_report.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "SIGENTING_SUMBER.md"

SOURCE_URL = "https://sigenting-git-fe-sigenting.apps.ocp-uat.bkkbn.go.id/admin/regency"
CAPTURED = "8 Desember 2026"

# ---- KPI utama (terbantu / sasaran) ----
KPI = [
    ("Total Capaian Target", 1382, 1582),
    ("Capaian Ibu Hamil", 434, 465),
    ("Capaian Ibu Menyusui", 127, 139),
    ("Capaian Anak Baduta", 821, 978),
]

# ---- Capaian per Kebutuhan Bantuan (terbantu, sasaran) ----
KEBUTUHAN = [
    ("Bantuan Nutrisi", 409, 537),
    ("Bantuan Jamban Sehat", 4, 45),
    ("Bantuan Air Bersih", 0, 10),
    ("Bantuan Rumah Layak Huni", 9, 39),
    ("Edukasi", 1205, 1244),
    ("Bantuan Pelatihan Pemberdayaan Ekonomi", 6, 11),
]

# ---- Per kecamatan: sasaran, keluarga, pekan_genting, ibu_hamil, ibu_menyusui, baduta ----
KECAMATAN = [
    ("Bajuin (63.01.10)", 126, 31, 125, 38, 23, 65),
    ("Bati Bati (63.01.05)", 202, 215, 202, 64, 31, 107),
    ("Batu Ampar (63.01.09)", 148, 30, 145, 23, 8, 117),
    ("Bumi Makmur (63.01.11)", 51, 46, 51, 50, 0, 1),
    ("Jorong (63.01.02)", 94, 53, 93, 53, 16, 25),
    ("Kintap (63.01.07)", 187, 44, 186, 51, 1, 135),
    ("Kurau (63.01.04)", 66, 60, 53, 7, 3, 56),
    ("Panyipatan (63.01.06)", 115, 59, 111, 71, 9, 35),
    ("Pelaihari (63.01.03)", 347, 63, 342, 67, 24, 256),
    ("Takisung (63.01.01)", 162, 242, 157, 18, 4, 140),
    ("Tambang Ulang (63.01.08)", 84, 58, 84, 23, 20, 41),
]

# ---- Pekan Genting Teredukasi (materi: peserta) ----
PEKAN = [
    ("Gizi Ibu Hamil", 467),
    ("ASI Eksklusif & MP ASI", 275),
    ("Gizi Balita", 954),
    ("PHBS", 459),
]

# ---- Identifikasi kebutuhan bantuan Pekan Genting ----
IDENTIFIKASI = [
    ("Bantuan Nutrisi", 435),
    ("Jamban Sehat", 6),
    ("Air Bersih", 0),
    ("Rumah Layak Huni", 11),
    ("Edukasi Lanjutan", 1205),
    ("Pelatihan Ekonomi", 2),
]


def pct(a, b):
    return f"{a / b * 100:.1f}%" if b else "0.0%"


def fmt(n):
    return f"{n:,}".replace(",", ".")


def main():
    L = []
    A = L.append
    A("# Laporan Sumber Data — SIGENTING (Kab. Tanah Laut)")
    A("")
    A("*Sub-tema: Sumber Data SIGENTING — Sistem Informasi GENTING (Gerakan Pencegahan & Penanggulangan Stunting)*")
    A("")
    A("**Wilayah: KALIMANTAN SELATAN › Tanah Laut · Peran: Admin Kabupaten · "
      "Periode: Pendataan Ulang Akhir Tahun (batas 2 Januari 2027, sisa ±24 hari).**")
    A("")
    A(f'<p class="sumber">Sumber: SIGENTING (BKKBN) — {SOURCE_URL} · diambil {CAPTURED}.</p>')
    A("> Laporan ini **hanya memuat data agregat** (jumlah/capaian). Data pribadi (NIK, nama individu) "
      "sengaja tidak ditampilkan.")
    A("")

    # 1. KPI
    A("## 1. Ringkasan Capaian Utama")
    A("")
    A("| Indikator Capaian | Terbantu | Target Sasaran | Capaian | Belum |")
    A("|---|---:|---:|---:|---:|")
    for label, a, b in KPI:
        A(f"| {label} | {fmt(a)} | {fmt(b)} | {pct(a,b)} | {fmt(b-a)} |")
    A("")

    # 2. Kebutuhan bantuan
    A("## 2. Capaian Target Berdasarkan Kebutuhan Bantuan")
    A("")
    A("> Kategori kebutuhan **tidak saling eksklusif** — satu sasaran dapat membutuhkan lebih dari "
      "satu jenis bantuan, sehingga angka per kategori **tidak dijumlahkan** menjadi total populasi.")
    A("")
    A("| Kategori Kebutuhan | Terbantu | Sasaran Membutuhkan | Capaian | Belum Dibantu |")
    A("|---|---:|---:|---:|---:|")
    for label, a, b in KEBUTUHAN:
        A(f"| {label} | {fmt(a)} | {fmt(b)} | {pct(a,b)} | {fmt(b-a)} |")
    A("")

    # 3. Ringkasan wilayah
    A("## 3. Ringkasan Wilayah")
    A("")
    A("| Jumlah Kecamatan | Desa/Kelurahan | OTA Aktif |")
    A("|---|---:|---:|")
    A("| 11 | 135 | 1 |")
    A("")
    A("**Perbandingan capaian keseluruhan:** Total target sasaran **1.582**, sudah terbantu "
      "**1.382 (87,4%)**, belum terbantu **200 (12,6%)**.")
    A("")

    # 4. Per kecamatan
    A("## 4. Sebaran Sasaran per Kecamatan")
    A("")
    A("| Kecamatan | Total Sasaran | Keluarga | Pekan Genting Teredukasi | Ibu Hamil | Ibu Menyusui | Baduta |")
    A("|---|---:|---:|---:|---:|---:|---:|")
    st = [0, 0, 0, 0, 0, 0]
    for row in KECAMATAN:
        name = row[0]
        vals = row[1:]
        for i, v in enumerate(vals):
            st[i] += v
        A(f"| {name} | {fmt(vals[0])} | {fmt(vals[1])} | {fmt(vals[2])} | {fmt(vals[3])} | {fmt(vals[4])} | {fmt(vals[5])} |")
    A(f"| **TOTAL** | **{fmt(st[0])}** | **{fmt(st[1])}** | **{fmt(st[2])}** | **{fmt(st[3])}** | **{fmt(st[4])}** | **{fmt(st[5])}** |")
    A("")

    # 5. Pekan genting
    A("## 5. Pekan GENTING Teredukasi")
    A("")
    A("**Total sasaran teredukasi: 1.549**")
    A("")
    A("| Materi Edukasi | Peserta |")
    A("|---|---:|")
    for label, n in PEKAN:
        A(f"| {label} | {fmt(n)} |")
    A("")

    # 6. Identifikasi
    A("## 6. Identifikasi Kebutuhan Bantuan Pekan GENTING")
    A("")
    A("**Total teridentifikasi: 1.377 sasaran** (angka resmi dari dashboard).")
    A("")
    A("> Rincian per kebutuhan **tidak saling eksklusif** (satu sasaran bisa memiliki beberapa kebutuhan), "
      "sehingga jumlah baris di bawah **tidak** sama dengan total 1.377.")
    A("")
    A("| Kebutuhan | Sasaran |")
    A("|---|---:|")
    for label, n in IDENTIFIKASI:
        A(f"| {label} | {fmt(n)} |")
    A("")

    # 7. Catatan
    A("## 7. Catatan")
    A("")
    A("1. Data berasal dari aplikasi **SIGENTING BKKBN** dan merupakan **sumber data** (hulu) yang "
      "melengkapi data eMonev Konvergensi (hilir).")
    A("2. Angka adalah **snapshot** kondisi saat pengambilan pada periode *Pendataan Ulang Akhir Tahun* "
      "yang masih berjalan — dapat berubah sampai batas akhir.")
    A("3. Lingkungan **UAT** (uji coba) — untuk data resmi gunakan lingkungan produksi SIGENTING.")
    A("")

    # 8. Appendix screenshot
    A("## 8. Lampiran — Tangkapan Halaman")
    A("")
    A("Tangkapan halaman dashboard SIGENTING (Admin Kabupaten Tanah Laut) saat pengambilan data:")
    A("")
    A("![Tangkapan halaman dashboard SIGENTING Tanah Laut](sigenting_dashboard.png)")
    A("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L), encoding="utf-8")
    print(f"Wrote {OUT}  ({len(L)} lines)")


if __name__ == "__main__":
    main()
