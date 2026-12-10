"""
Generate reports/LAPORAN.md — a concise, NON-technical summary of the data that
was obtained from eMonev (Kab. Tanah Laut) for periods 2025 & 2026.

Focus: "data apa saja yang diperoleh" + one small source label. No methodology,
no code, no schemas, no folder paths.

Also writes reports/ringkasan_per_kecamatan.csv (data recap).

Run:  .venv/Scripts/python.exe scripts/make_report.py
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "reports" / "LAPORAN.md"

SRC = ("Sumber: eMonev Konvergensi Stunting — konvergensi.bangda.kemendagri.go.id/emonev "
       "(Kab. Tanah Laut), diambil 8 Desember 2026 · periode 2025 & 2026.")


def load(year, name):
    return json.load(open(DATA / year / name, encoding="utf-8"))


def fmt(n):
    return f"{n:,}".replace(",", ".")


def demografi_stats(year):
    d = load(year, "demografi_balita.json")
    tb = sum(r["jumlah_balita"] or 0 for r in d)
    ts = sum(r["balita_stunting"] or 0 for r in d)
    return {"rows": len(d), "balita": tb, "stunting": ts, "pct": ts / tb * 100 if tb else 0}


def demografi_per_kec(year):
    agg = {}
    for r in load(year, "demografi_balita.json"):
        a = agg.setdefault(r["kecamatan"], {"desa": 0, "balita": 0, "stunting": 0})
        a["desa"] += 1
        a["balita"] += r["jumlah_balita"] or 0
        a["stunting"] += r["balita_stunting"] or 0
    return agg


def sasaran_stats(year):
    d = load(year, "data_sasaran.json")
    return {
        "rows": len(d),
        "penduduk": sum(r["jumlah_penduduk"] or 0 for r in d),
        "keluarga": sum(r["jumlah_keluarga_rt"] or 0 for r in d),
        "hamil": sum(r["jumlah_ibu_hamil"] or 0 for r in d),
    }


def skor_val(year, needle):
    for r in load(year, "skor_konvergensi.json")["komponen_aksi"]:
        if needle in (r.get("komponen_penilaian_aksi") or ""):
            return r.get("nilai")
    return None


def skor_counts(year):
    sk = load(year, "skor_konvergensi.json")
    return len(sk["parameter_penilaian"]), len(sk["pembinaan_pengawasan"]), len(sk["komponen_aksi"])


def write_summary_csv():
    k25, k26 = demografi_per_kec("2025"), demografi_per_kec("2026")
    cols = ["kecamatan", "jumlah_desa", "balita_2025", "stunting_2025", "persen_2025",
            "balita_2026", "stunting_2026", "persen_2026", "selisih_persen_2026_2025"]
    rows = []
    for k in sorted(k26):
        a, b = k25[k], k26[k]
        p5, p6 = a["stunting"] / a["balita"] * 100, b["stunting"] / b["balita"] * 100
        rows.append({"kecamatan": k, "jumlah_desa": b["desa"],
                     "balita_2025": a["balita"], "stunting_2025": a["stunting"], "persen_2025": round(p5, 2),
                     "balita_2026": b["balita"], "stunting_2026": b["stunting"], "persen_2026": round(p6, 2),
                     "selisih_persen_2026_2025": round(p6 - p5, 2)})
    d = demografi_stats("2025"); e = demografi_stats("2026")
    rows.append({"kecamatan": "TOTAL", "jumlah_desa": e["rows"],
                 "balita_2025": d["balita"], "stunting_2025": d["stunting"], "persen_2025": round(d["pct"], 2),
                 "balita_2026": e["balita"], "stunting_2026": e["stunting"], "persen_2026": round(e["pct"], 2),
                 "selisih_persen_2026_2025": round(e["pct"] - d["pct"], 2)})
    out = ROOT / "reports" / "ringkasan_per_kecamatan.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {out}")


def main():
    L = []
    A = L.append
    d25, d26 = demografi_stats("2025"), demografi_stats("2026")
    s25, s26 = sasaran_stats("2025"), sasaran_stats("2026")

    A("# Data yang Diperoleh — eMonev Konvergensi Stunting")
    A("")
    A("**Kabupaten Tanah Laut · Periode 2025 & 2026**")
    A("")
    A("Dokumen ini merangkum **data apa saja yang berhasil diperoleh** dari sistem eMonev "
      "Konvergensi Stunting Kabupaten Tanah Laut untuk dua periode (Tahun 2025 dan Tahun 2026).")
    A("")
    A(f'<p class="sumber">{SRC}</p>')
    A("")

    # 1. Data yang diperoleh (tabel)
    A("## 1. Data yang Diperoleh")
    A("")
    A("| No | Kelompok Data | Cakupan / Isi |")
    A("|---:|---|---|")
    A(f"| 1 | **Demografi Balita** | {d26['rows']} desa/kelurahan: jumlah balita, balita stunting, dan persentase prevalensi stunting per desa (dirangkum per kecamatan). |")
    A(f"| 2 | **Data Sasaran** | {s26['rows']} desa/kelurahan: jumlah penduduk, keluarga/RT, remaja putri, ibu hamil, ibu nifas, calon pengantin, ibu hamil KEK, anak per kelompok usia (0–5, 6–23, 24–59 bln), gizi buruk/kurang, kasus diare, anak usia 0–17 thn. |")
    A("| 3 | **Target RPJMD** | 32 target pembangunan 2024–2029: nilai target prevalensi stunting & indikator lain per tahun, beserta dasar regulasi/dokumennya. |")
    A("| 4 | **Target RKPD** | 32 target tahunan (Tahun 2026): nilai target beserta dasar regulasinya. |")
    A("| 5 | **Skor Konvergensi** | Nilai capaian kinerja: skor per parameter penilaian, pembinaan & pengawasan, serta komponen aksi konvergensi. |")
    A("")

    # 2. Angka kunci
    A("## 2. Angka Kunci")
    A("")
    A("| Indikator | 2025 | 2026 |")
    A("|---|---:|---:|")
    A(f"| Jumlah desa/kelurahan | {s25['rows']} | {s26['rows']} |")
    A(f"| Total penduduk | {fmt(s25['penduduk'])} | {fmt(s26['penduduk'])} |")
    A(f"| Total keluarga/RT | {fmt(s25['keluarga'])} | {fmt(s26['keluarga'])} |")
    A(f"| Total ibu hamil | {fmt(s25['hamil'])} | {fmt(s26['hamil'])} |")
    A(f"| Jumlah balita | {fmt(d25['balita'])} | {fmt(d26['balita'])} |")
    A(f"| Balita stunting | {fmt(d25['stunting'])} | {fmt(d26['stunting'])} |")
    A(f"| **Prevalensi stunting** | **{d25['pct']:.2f}%** | **{d26['pct']:.2f}%** |")
    A("")

    # 3. Per kecamatan
    A("## 3. Prevalensi Stunting per Kecamatan")
    A("")
    k25, k26 = demografi_per_kec("2025"), demografi_per_kec("2026")
    A("| Kecamatan | Desa | Prevalensi 2025 | Prevalensi 2026 | Perubahan |")
    A("|---|---:|---:|---:|---:|")
    for k in sorted(k26):
        a, b = k25[k], k26[k]
        p5, p6 = a["stunting"] / a["balita"] * 100, b["stunting"] / b["balita"] * 100
        A(f"| {k} | {b['desa']} | {p5:.2f}% | {p6:.2f}% | {p6-p5:+.2f} poin |")
    A(f"| **Tanah Laut** | **{s26['rows']}** | **{d25['pct']:.2f}%** | **{d26['pct']:.2f}%** | "
      f"**{d26['pct']-d25['pct']:+.2f} poin** |")
    A("")

    # 4. Skor konvergensi
    A("## 4. Skor Konvergensi")
    A("")
    A("| Uraian | 2025 | 2026 |")
    A("|---|---:|---:|")
    A(f"| Skor Pelaksanaan Aksi Konvergensi | {skor_val('2025','Skor Pelaksanaan Aksi')} | {skor_val('2026','Skor Pelaksanaan Aksi')} |")
    A(f"| Nilai Pelaksanaan Aksi (Skor × bobot 70%) | {skor_val('2025','Nilai Pelaksanaan Aksi')} | {skor_val('2026','Nilai Pelaksanaan Aksi')} |")
    p25, b25_, a25 = skor_counts("2025")
    p26, b26_, a26 = skor_counts("2026")
    A(f"| Jumlah baris Parameter Penilaian | {'tidak tersedia' if p25==0 else p25} | {p26} |")
    A(f"| Jumlah baris Pembinaan & Pengawasan | {b25_} | {b26_} |")
    A(f"| Jumlah baris Komponen Aksi | {a25} | {a26} |")
    A("")

    # 5. Catatan
    A("## 5. Catatan Data")
    A("")
    A("1. **Target RPJMD** sama di kedua periode karena merupakan dokumen perencanaan 2025–2029, "
      "bukan angka capaian tahunan.")
    A("2. Pada **Data Sasaran**, terdapat beberapa desa dengan jumlah penduduk lebih kecil dari jumlah "
      "keluarga/RT — ini sesuai apa adanya yang tercatat di sistem.")
    A("3. **Skor Konvergensi** periode 2025 tidak memiliki tabel *Parameter Penilaian* (hanya ada di 2026).")
    A("4. Data merupakan salinan (snapshot) saat pengambilan; angka dapat berubah bila ada pembaruan di sistem.")
    A("")
    A(f'<p class="sumber">{SRC}</p>')
    A("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L), encoding="utf-8")
    print(f"Wrote {OUT}  ({len(L)} lines)")
    write_summary_csv()


if __name__ == "__main__":
    main()
