# Scrapping-Stunting — Data eMonev Konvergensi Stunting (Kab. Tanah Laut)

Scraper, verifikasi, dan laporan dari **eMonev Bina Bangda**
(<https://konvergensi.bangda.kemendagri.go.id/emonev/>) dan **SIGENTING** (BKKBN)
untuk **Kabupaten Tanah Laut**, periode **2025** dan **2026**.

Tiga jalur kerja di repo ini:

1. **eMonev 5 menu × 2 periode** — Demografi, Target RPJMD/RKPD, Data Sasaran,
   Skor Konvergensi → `data/2025/`, `data/2026/`, `reports/LAPORAN.*`
2. **SIGENTING & Dashboard** — sumber data sasaran + capaian indikator &
   prevalensi per kecamatan → `data/sigenting/`, `data/dashboard/`,
   `reports/SIGENTING_SUMBER.*`, `reports/INDIKATOR_KECAMATAN.*`
3. **Verifikasi PLKB (Indikator 5, 25, 29)** — cocokkan Excel snapshot
   `Data Capaian Layanan - Bina Bangda(1).xlsx` (di root, **tidak di-commit**)
   melawan data LIVE menu *Capaian Layanan* (`/master1`, periode 2025 & 2026)
   → `reports/CAPAIAN_PLKB_5_25_29.*`, `reports/VERIFIKASI_DATA_PLKB.*`

Dibangun dengan [**Scrapling**](https://github.com/D4Vinci/Scrapling)
(`FetcherSession`, HTTP fetch + cookie sesi login). Semua menu menyajikan
seluruh baris pada HTML mentah server (DataTables client-side), jadi cukup
satu request ringan per halaman — tanpa browser.

## Struktur Folder

```
Scrapping-Stunting/
├─ scripts/
│  ├─ scrape_all.py                  # eMonev: 5 menu × 2 periode → data/2025 & data/2026
│  ├─ make_report.py                 # LAPORAN.md + ringkasan_per_kecamatan.csv
│  ├─ scrape_sigenting.py            # SIGENTING (API BKKBN, regency_id=343) → data/sigenting/
│  ├─ make_sigenting_report.py       # SIGENTING_SUMBER.md
│  ├─ make_dashboard_data.py         # dashboard_charts.json → data/dashboard/*.csv|json
│  ├─ make_dashboard_report.py       # INDIKATOR_KECAMATAN.md (prevalensi + indikator/kecamatan)
│  ├─ md_to_html.py                  # .md → .html (styling) untuk render PDF
│  ├─ fetch_web_capaian.py           # tarik LIVE menu Capaian Layanan 2025 & 2026 → data/verifikasi/
│  ├─ discover_halaman_capaian.py    # uji asal-usul Excel vs 10 halaman menu eMonev
│  ├─ verify_indikator_plkb.py       # verifikasi silang Excel vs LIVE (Ind 5/25/29) → VERIFIKASI_DATA_PLKB.md
│  ├─ make_indikator_plkb_report.py  # laporan PLKB naratif + chart → CAPAIAN_PLKB_5_25_29.md + PNG
│  └─ make_plkb_xlsx.py              # workbook PLKB: snapshot Excel vs LIVE berdampingan → .xlsx
├─ data/                             # HASIL SCRAPE — di-.gitignore, bisa di-regenerate
│  ├─ 2025/  2026/                   # demografi, target, sasaran, skor (csv UTF-8 BOM + json)
│  ├─ sigenting/  dashboard/  indikator_plkb/  verifikasi/
│  └─ dashboard_charts.json          # tangkapan grafik dashboard (input make_dashboard_data.py)
├─ reports/                          # laporan jadi: .md / .pdf / .xlsx / .png / .csv
│  ├─ LAPORAN.*                      # laporan utama eMonev
│  ├─ SIGENTING_SUMBER.*             # laporan sumber data SIGENTING
│  ├─ INDIKATOR_KECAMATAN.*          # prevalensi & indikator per kecamatan (2026)
│  ├─ CAPAIAN_PLKB_5_25_29.*         # laporan PLKB Ind 5/25/29 (+ KATA_PENGANTAR_WA.txt)
│  ├─ VERIFIKASI_DATA_PLKB.*         # hasil verifikasi Excel vs data LIVE
│  └─ ringkasan_per_kecamatan.csv    # rekap Demografi per kecamatan 2025 vs 2026
├─ Data Capaian Layanan - Bina Bangda(1).xlsx   # input snapshot PLKB (tidak di-commit)
├─ .session_cookie                   # cookie login eMonev (RAHASIA — tidak di-commit)
├─ .gitignore                        # ignore: .venv/, .session_cookie, data/, reports/*.html, xlsx input
└─ .venv/                            # environment Python + Scrapling
```

> **Catatan struktur Skor:** periode **2026** punya 3 tabel (Parameter Penilaian
> + Pembinaan + Aksi), sedangkan **2025** hanya 2 tabel (tanpa *Parameter
> Penilaian*) — jadi `skor_konvergensi_parameter.csv` memang **tidak ada** di
> folder 2025. `skor_konvergensi.json` menyimpan semua bagian sekaligus.

## Periode

Hasil pemeriksaan `setperiode/1..16`: sistem memakai **periode TAHUNAN**
(tidak ada semester).

| `setperiode` ID | Label        | Data               |
|-----------------|--------------|--------------------|
| 7               | Periode 2025 | 135 baris          |
| 8               | Periode 2026 | 135 baris          |
| ≥9              | Periode 2027 | kosong (tahun depan) |

## Cara Menjalankan

```bash
# 1) environment (sekali saja)
python -m venv .venv
.venv/Scripts/pip install "scrapling[fetchers]" pandas numpy matplotlib xlsxwriter

# 2) simpan cookie ci_session terbaru ke .session_cookie
#    (ambil dari browser yang sudah login ke eMonev)

# --- Jalur 1: eMonev 2025 & 2026 ---
.venv/Scripts/python.exe scripts/scrape_all.py        # 5 menu × 2 periode → data/
.venv/Scripts/python.exe scripts/make_report.py       # LAPORAN.md + ringkasan CSV

# --- Jalur 2: SIGENTING & Dashboard ---
# token: env SIGENTING_TOKEN (Bearer dari localStorage 'authToken' dashboard SIGENTING)
set SIGENTING_TOKEN=<token>
.venv/Scripts/python.exe scripts/scrape_sigenting.py
.venv/Scripts/python.exe scripts/make_sigenting_report.py
.venv/Scripts/python.exe scripts/make_dashboard_data.py
.venv/Scripts/python.exe scripts/make_dashboard_report.py

# --- Jalur 3: Verifikasi & laporan PLKB (Indikator 5, 25, 29) ---
# pastikan 'Data Capaian Layanan - Bina Bangda(1).xlsx' ada di root repo
.venv/Scripts/python.exe scripts/fetch_web_capaian.py        # LIVE 2025 & 2026
.venv/Scripts/python.exe scripts/discover_halaman_capaian.py # (opsional) uji asal-usul Excel
.venv/Scripts/python.exe scripts/verify_indikator_plkb.py    # → VERIFIKASI_DATA_PLKB.md
.venv/Scripts/python.exe scripts/make_indikator_plkb_report.py
.venv/Scripts/python.exe scripts/make_plkb_xlsx.py           # snapshot vs LIVE berdampingan

# --- Render PDF (semua laporan) ---
.venv/Scripts/python.exe scripts/md_to_html.py reports/LAPORAN.md
# … ulangi untuk SIGENTING_SUMBER / INDIKATOR_KECAMATAN / CAPAIAN_PLKB_5_25_29 / VERIFIKASI_DATA_PLKB
# lalu cetak .html ke PDF dengan browser headless
```

## Output

- **`reports/LAPORAN.md/.pdf`** — laporan lengkap eMonev (ringkasan eksekutif,
  statistik per periode, Demografi per kecamatan 2025 vs 2026, detail Skor,
  catatan kualitas data, skema kolom). **4 halaman.**
- **`reports/SIGENTING_SUMBER.md/.pdf`** — laporan **sumber data SIGENTING**
  (capaian target, kebutuhan bantuan, sebaran per kecamatan, Pekan GENTING) —
  agregat saja. **2 halaman.**
- **`reports/INDIKATOR_KECAMATAN.md/.pdf`** — prevalensi stunting & capaian
  indikator per kecamatan/desa dari dashboard eMonev (periode 2026).
- **`reports/CAPAIAN_PLKB_5_25_29.md/.pdf/.xlsx`** — capaian PLKB untuk
  Indikator **05** (KB pascapersalinan 42 hari), **25** (bimbingan perkawinan
  calon pengantin), **29** (pendampingan TPK). Workbook menyajikan snapshot
  Excel dan data LIVE berdampingan; sumber otoritatif = LIVE.
- **`reports/VERIFIKASI_DATA_PLKB.md/.pdf`** — perbedaan Excel vs LIVE per
  indikator/desa (perincian di `data/verifikasi/perbedaan_target.csv`).
- **`reports/ringkasan_per_kecamatan.csv`** — rekap Demografi per kecamatan.
- **`data/<tahun>/*.csv`** — CSV UTF-8 BOM (siap dibuka di Excel).
- **`data/<tahun>/*.json`** — data terstruktur (tipe angka asli).

## Catatan Kualitas Data (dari sumber, bukan bug scraper)

1. Skor 2026 baris "Publikasi": situs menampilkan `Nilai Parameter = 1.25`
   vs hitungan `15.57`.
2. Data Sasaran: sebagian desa tercatat penduduk < jumlah KK/RT
   (mis. Ketapang, Jorong).
3. Target RPJMD identik di kedua periode (dokumen perencanaan RPJMD/Renstra
   2025–2029).
4. Verifikasi PLKB: nilai "aneh" di Excel (mis. satu kecamatan seluruhnya 0)
   dicek terhadap data LIVE — hasilnya di `VERIFIKASI_DATA_PLKB.*`, bukan
   diasumsikan salah dari salah satu sisi.

## Keamanan

- `.session_cookie` berisi cookie login aktif — **jangan di-commit/dibagikan**.
  Sudah masuk `.gitignore`, begitu pula `data/` (besar & bisa di-regenerate),
  `reports/*.html` (perantara render PDF), dan Excel input snapshot PLKB.
- Token SIGENTING dibaca dari env `SIGENTING_TOKEN` — tidak pernah ditulis
  ke file di repo.
- Repo ini **public**; yang di-commit hanya script, README, dan laporan
  agregat — data mentah hasil scrape (`data/`) dan kredensial tidak ikut.
