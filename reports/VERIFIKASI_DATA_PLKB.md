# Verifikasi Data — Indikator PLKB (5, 25, 29)

**Perbandingan berkas Excel `Data Capaian Layanan - Bina Bangda(1).xlsx` dengan data LIVE situs Bina Bangda (menu Capaian Layanan `/master1`).**

<p class="sumber">Sumber pembanding: konvergensi.bangda.kemendagri.go.id/emonev/master1 — ditarik langsung saat verifikasi untuk periode 2025 (setperiode/7) dan 2026 (setperiode/8). 135 desa per periode.</p>

## 1. Kesimpulan

- Nilai 'aneh' di berkas Excel **benar-benar ada di file** (bukan salah baca/salah kolom): pada beberapa kecamatan, **seluruh kolom indikator tertentu bernilai 0** untuk semua desa, dan **seluruh kecamatan Takisung** bernilai 0 pada hampir semua indikator.
- Namun nilai Excel **TIDAK sama** dengan data live situs. Kecocokan sel (31 indikator) hanya **29.7%** terhadap live 2025 dan **30.8%** terhadap live 2026 (dari 4185 sel).
- Artinya berkas Excel adalah **snapshot/versi yang berbeda (sebagian kosong / lebih lama)** — bukan salinan persis data yang tampil di situs saat ini. **Sumber acuan yang benar adalah situs live**, yang sudah terisi jauh lebih lengkap.

> Catatan penting: bila operator menghendaki angka resmi, gunakan hasil tarik live (berkas `data/verifikasi/web_capaian_2025.csv` & `_2026.csv`), bukan angka di Excel.

## 2. Ringkasan Kecocokan Excel vs Live (31 indikator)

| Periode Live | Sel cocok | Total sel | % cocok | (hanya sel Excel > 0) |
|---|---:|---:|---:|---:|
| 2025 | 1245 | 4185 | 29.7% | 671/2611 (25.7%) |
| 2026 | 1291 | 4185 | 30.8% | 713/2611 (27.3%) |

## 3. Jumlah Desa yang Berbeda (Indikator 5, 25, 29)

| Indikator | Desa beda vs Live 2025 | Desa beda vs Live 2026 |
|---|---:|---:|
| 05 | 68 / 135 | 83 / 135 |
| 25 | 60 / 135 | 85 / 135 |
| 29 | 132 / 135 | 135 / 135 |

## 3b. Sel Bernilai 0 di Excel — Ternyata Terisi di Web

Dari semua sel Excel yang bernilai **0** (tanda data kosong), berapa yang sebenarnya **sudah ada datanya** di situs live:

| Periode Live | Sel Excel=0 yang juga 0 di web | Sel Excel=0 yang ternyata TERISI di web | % 'kosong di Excel, terisi di web' |
|---|---:|---:|---:|
| 2025 | 574 | 1000 | 63.5% |
| 2026 | 578 | 996 | 63.3% |

→ Artinya mayoritas "nilai 0" di Excel **bukan capaian nol yang sebenarnya**, melainkan **data belum terisi** di file tersebut (padahal di situs sudah ada).

## 4. Cek Nilai 'Aneh' — Kolom yang Kosong di Excel

Contoh paling mencolok: kecamatan **Jorong** & **Bajuin** di Excel seluruh kolom Indikator 22, 23, 26, 27, 28, 30, 31 bernilai 0, padahal di situs live (khususnya 2026) sudah terisi. Contoh (nilai %):

| Kecamatan | Desa | Ind | Excel | Live 2025 | Live 2026 |
|---|---|---:|---:|---:|---:|
| Jorong | Asam Jaya | 26 | 0 | 0.0 | 100.0 |
| Jorong | Asam Jaya | 30 | 0 | 0.0 | 64.18 |
| Jorong | Swarangan | 22 | 0 | 108.47 | 100.0 |
| Bajuin | Galam | 30 | 0 | 97.61 | 100.0 |
| Bajuin | Ketapang | 26 | 0 | 39.05 | 39.28 |
| Bajuin | Galam | 31 | 0 | 100.0 | 100.0 |

**Kecamatan Takisung** (contoh desa Takisung): di Excel 0 untuk Ind 5/25/29, di situs live sudah terisi:

| Desa | Ind | Excel | Live 2025 | Live 2026 |
|---|---:|---:|---:|---:|
| Takisung | 05 | 0 | 100.0 | 100.0 |
| Takisung | 25 | 0 | 100.0 | 100.0 |
| Takisung | 29 | 0 | 98.43 | 5.24 |

## 5. Rekomendasi

1. **Gunakan data live sebagai acuan resmi.** Berkas Excel yang dipegang saat ini sebagian kosong dan angkanya berbeda dari situs.
2. Untuk laporan ke PLKB/operator, saya sarankan memakai angka live (`data/verifikasi/web_capaian_2026.csv`) dan saya dapat membuat ulang laporan capaian 5/25/29 dari data live tersebut.
3. Bila Excel ini adalah **file kerja manual**, lengkapi kolom yang masih 0 (mis. Ind 22/23/26/27/28/30/31 Jorong & Bajuin; seluruh Takisung) dan samakan dengan situs.

---

*Dibuat otomatis oleh `scripts/verify_indikator_plkb.py`. Angka live dapat berubah kapan pun karena operator masih melakukan input.*