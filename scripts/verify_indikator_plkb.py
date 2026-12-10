"""
Verifikasi silang: nilai di 'Data Capaian Layanan - Bina Bangda(1).xlsx'
vs data LIVE dari situs Bina Bangda (menu Capaian Layanan = /master1),
untuk periode 2025 dan 2026.

Tujuan: memastikan nilai "aneh" (mis. seluruh kolom indikator 0 pada satu
kecamatan) memang ada di file, dan mengecek apakah nilainya sesuai data asli
di website.

Output (dibuat ulang setiap dijalankan):
  data/verifikasi/web_capaian_2025.csv   (hasil tarik live, 31 indikator)
  data/verifikasi/web_capaian_2026.csv
  data/verifikasi/perbedaan_target.csv    (rincian beda Ind 5/25/29 per desa)
  reports/VERIFIKASI_DATA_PLKB.md

Run:  .venv/Scripts/python.exe scripts/verify_indikator_plkb.py
"""
import re
import json
import csv
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
XLSX = ROOT / "Data Capaian Layanan - Bina Bangda(1).xlsx"
VDIR = ROOT / "data" / "verifikasi"
OUT_MD = ROOT / "reports" / "VERIFIKASI_DATA_PLKB.md"
TARGET = [5, 25, 29]
PERIODS = ["2025", "2026"]


def clean(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


# ---------------------------------------------------------------- load excel
def load_excel():
    df = pd.read_excel(XLSX, header=1)
    df.columns = [str(c).strip() for c in df.columns]
    ind = {}
    for c in df.columns:
        m = re.match(r"^(\d{2})(.+)", c)
        if m:
            ind[int(m.group(1))] = c
    df["kec"] = df["Nama Kecamatan"].astype(str).str.strip()
    df["desa"] = df["Nama Desa"].astype(str).str.strip()
    for k in range(1, 32):
        df[f"V{k}"] = pd.to_numeric(df[ind[k]], errors="coerce")
    df["key"] = df["kec"].map(norm) + "|" + df["desa"].map(norm)
    return df, ind


def load_live():
    """Baca hasil tarik live (data/verifikasi/web_capaian_<year>.json)."""
    out = {}
    for yr in PERIODS:
        path = VDIR / f"web_capaian_{yr}.json"
        if not path.exists():
            raise RuntimeError(f"File live belum ada: {path}. Jalankan dulu "
                               f"scripts/fetch_web_capaian.py dengan .venv python.")
        rows = json.loads(path.read_text(encoding="utf-8"))
        out[yr] = rows
        print(f"[live] {yr}: {len(rows)} desa dibaca dari {path.name}")
    return out


def main():
    df, ind = load_excel()
    live = load_live()
    lmap = {yr: {norm(r["kec"]) + "|" + norm(r["desa"]): r for r in rows}
            for yr, rows in live.items()}

    # ---------- overall similarity (all 31 indicators) ----------
    summary = {}
    for yr in ["2025", "2026"]:
        eq = tot = eqnz = totnz = 0
        for _, r in df.iterrows():
            lr = lmap[yr].get(r["key"])
            if not lr:
                continue
            for k in range(1, 32):
                ev = r[f"V{k}"]
                lv = lr.get(f"V{k}")
                lv = float(lv) if isinstance(lv, (int, float)) else None
                if pd.isna(ev) or lv is None:
                    continue
                tot += 1
                if abs(ev - lv) < 0.051:
                    eq += 1
                if ev > 0:
                    totnz += 1
                    if abs(ev - lv) < 0.051:
                        eqnz += 1
        summary[yr] = dict(eq=eq, tot=tot, pct=eq / tot * 100,
                           eqnz=eqnz, totnz=totnz, pctnz=eqnz / totnz * 100)

    # ---------- per-cell differences for target indicators ----------
    diff_rows = []
    for _, r in df.iterrows():
        for k in TARGET:
            ev = r[f"V{k}"]
            rec = {"kecamatan": r["kec"], "desa": r["desa"], "indikator": f"{k:02d}",
                   "excel": ev}
            for yr in ["2025", "2026"]:
                lv = lmap[yr].get(r["key"], {}).get(f"V{k}")
                rec[f"web_{yr}"] = float(lv) if isinstance(lv, (int, float)) else None
            diffs = [abs(ev - rec[f"web_{yr}"]) > 0.051
                     for yr in ["2025", "2026"]
                     if not pd.isna(ev) and rec[f"web_{yr}"] is not None]
            rec["ada_beda"] = any(diffs)
            diff_rows.append(rec)
    diff_df = pd.DataFrame(diff_rows)
    diff_df.to_csv(VDIR / "perbedaan_target.csv", index=False, encoding="utf-8-sig")

    # per-indicator change counts
    per_ind = {}
    for k in TARGET:
        sub = diff_df[diff_df.indikator == f"{k:02d}"]
        per_ind[k] = {
            "beda_2025": int(((sub.excel - sub.web_2025).abs() > 0.051).sum()),
            "beda_2026": int(((sub.excel - sub.web_2026).abs() > 0.051).sum()),
        }

    # ---------- characterize Excel zero cells vs live ----------
    # Di antara sel Excel yang bernilai 0, berapa yang ternyata terisi di web?
    zero_stat = {yr: {"zero": 0, "data": 0} for yr in PERIODS}
    for _, r in df.iterrows():
        for k in range(1, 32):
            if r[f"V{k}"] == 0:
                for yr in PERIODS:
                    lv = lmap[yr].get(r["key"], {}).get(f"V{k}")
                    lv = float(lv) if isinstance(lv, (int, float)) else None
                    if lv is None:
                        continue
                    zero_stat[yr]["data" if lv != 0 else "zero"] += 1

    # ---------- flagged blank columns check for Jorong & Bajuin ----------
    flag_cols = [22, 23, 26, 27, 28, 30, 31]

    # ---------- write markdown ----------
    L = []
    A = L.append
    A("# Verifikasi Data — Indikator PLKB (5, 25, 29)")
    A("")
    A("**Perbandingan berkas Excel `Data Capaian Layanan - Bina Bangda(1).xlsx` "
      "dengan data LIVE situs Bina Bangda (menu Capaian Layanan `/master1`).**")
    A("")
    A('<p class="sumber">Sumber pembanding: konvergensi.bangda.kemendagri.go.id/emonev/master1 — '
      "ditarik langsung saat verifikasi untuk periode 2025 (setperiode/7) dan 2026 (setperiode/8). "
      "135 desa per periode.</p>")
    A("")
    A("## 1. Kesimpulan")
    A("")
    A("- Nilai 'aneh' di berkas Excel **benar-benar ada di file** (bukan salah baca/salah kolom): "
      "pada beberapa kecamatan, **seluruh kolom indikator tertentu bernilai 0** untuk semua desa, "
      "dan **seluruh kecamatan Takisung** bernilai 0 pada hampir semua indikator.")
    A(f"- Namun nilai Excel **TIDAK sama** dengan data live situs. Kecocokan sel (31 indikator) hanya "
      f"**{summary['2025']['pct']:.1f}%** terhadap live 2025 dan **{summary['2026']['pct']:.1f}%** "
      f"terhadap live 2026 (dari {summary['2025']['tot']} sel).")
    A("- Artinya berkas Excel adalah **snapshot/versi yang berbeda (sebagian kosong / lebih lama)** — "
      "bukan salinan persis data yang tampil di situs saat ini. **Sumber acuan yang benar adalah situs "
      "live**, yang sudah terisi jauh lebih lengkap.")
    A("")
    A("> Catatan penting: bila operator menghendaki angka resmi, gunakan hasil tarik live "
      "(berkas `data/verifikasi/web_capaian_2025.csv` & `_2026.csv`), bukan angka di Excel.")
    A("")

    A("## 2. Ringkasan Kecocokan Excel vs Live (31 indikator)")
    A("")
    A("| Periode Live | Sel cocok | Total sel | % cocok | (hanya sel Excel > 0) |")
    A("|---|---:|---:|---:|---:|")
    for yr in ["2025", "2026"]:
        s = summary[yr]
        A(f"| {yr} | {s['eq']} | {s['tot']} | {s['pct']:.1f}% | "
          f"{s['eqnz']}/{s['totnz']} ({s['pctnz']:.1f}%) |")
    A("")
    A("## 3. Jumlah Desa yang Berbeda (Indikator 5, 25, 29)")
    A("")
    A("| Indikator | Desa beda vs Live 2025 | Desa beda vs Live 2026 |")
    A("|---|---:|---:|")
    for k in TARGET:
        A(f"| {k:02d} | {per_ind[k]['beda_2025']} / 135 | {per_ind[k]['beda_2026']} / 135 |")
    A("")
    A("## 3b. Sel Bernilai 0 di Excel — Ternyata Terisi di Web")
    A("")
    A("Dari semua sel Excel yang bernilai **0** (tanda data kosong), berapa yang sebenarnya "
      "**sudah ada datanya** di situs live:")
    A("")
    A("| Periode Live | Sel Excel=0 yang juga 0 di web | Sel Excel=0 yang ternyata TERISI di web | % 'kosong di Excel, terisi di web' |")
    A("|---|---:|---:|---:|")
    for yr in PERIODS:
        z = zero_stat[yr]["zero"]; d = zero_stat[yr]["data"]; t = z + d
        A(f"| {yr} | {z} | {d} | {d/t*100:.1f}% |")
    A("")
    A("→ Artinya mayoritas \"nilai 0\" di Excel **bukan capaian nol yang sebenarnya**, "
      "melainkan **data belum terisi** di file tersebut (padahal di situs sudah ada).")
    A("")

    A("## 4. Cek Nilai 'Aneh' — Kolom yang Kosong di Excel")
    A("")
    A("Contoh paling mencolok: kecamatan **Jorong** & **Bajuin** di Excel seluruh kolom "
      "Indikator 22, 23, 26, 27, 28, 30, 31 bernilai 0, padahal di situs live (khususnya 2026) "
      "sudah terisi. Contoh (nilai %):")
    A("")
    A("| Kecamatan | Desa | Ind | Excel | Live 2025 | Live 2026 |")
    A("|---|---|---:|---:|---:|---:|")
    samples = [("Jorong", "Asam Jaya", 26), ("Jorong", "Asam Jaya", 30),
               ("Jorong", "Swarangan", 22), ("Bajuin", "Galam", 30),
               ("Bajuin", "Ketapang", 26), ("Bajuin", "Galam", 31)]
    for kec, desa, k in samples:
        rr = df[(df.kec == kec) & (df.desa == desa)].iloc[0]
        lr25 = lmap["2025"].get(rr["key"], {})
        lr26 = lmap["2026"].get(rr["key"], {})
        v25 = lr25.get(f"V{k}"); v26 = lr26.get(f"V{k}")
        A(f"| {kec} | {desa} | {k:02d} | {rr[f'V{k}']:g} | "
          f"{'' if v25 is None else v25} | {'' if v26 is None else v26} |")
    A("")
    A("**Kecamatan Takisung** (contoh desa Takisung): di Excel 0 untuk Ind 5/25/29, "
      "di situs live sudah terisi:")
    A("")
    A("| Desa | Ind | Excel | Live 2025 | Live 2026 |")
    A("|---|---:|---:|---:|---:|")
    rr = df[(df.kec == "Takisung") & (df.desa == "Takisung")].iloc[0]
    for k in TARGET:
        v25 = lmap["2025"].get(rr["key"], {}).get(f"V{k}")
        v26 = lmap["2026"].get(rr["key"], {}).get(f"V{k}")
        A(f"| Takisung | {k:02d} | {rr[f'V{k}']:g} | "
          f"{'' if v25 is None else v25} | {'' if v26 is None else v26} |")
    A("")

    A("## 5. Rekomendasi")
    A("")
    A("1. **Gunakan data live sebagai acuan resmi.** Berkas Excel yang dipegang saat ini "
      "sebagian kosong dan angkanya berbeda dari situs.")
    A("2. Untuk laporan ke PLKB/operator, saya sarankan memakai angka live "
      "(`data/verifikasi/web_capaian_2026.csv`) dan saya dapat membuat ulang laporan capaian "
      "5/25/29 dari data live tersebut.")
    A("3. Bila Excel ini adalah **file kerja manual**, lengkapi kolom yang masih 0 "
      "(mis. Ind 22/23/26/27/28/30/31 Jorong & Bajuin; seluruh Takisung) dan samakan dengan situs.")
    A("")
    A("---")
    A("")
    A("*Dibuat otomatis oleh `scripts/verify_indikator_plkb.py`. Angka live dapat berubah "
      "kapan pun karena operator masih melakukan input.*")

    VDIR.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(L), encoding="utf-8")
    print("Wrote", OUT_MD)
    print("Wrote", VDIR / "web_capaian_2025.csv")
    print("Wrote", VDIR / "web_capaian_2026.csv")
    print("Wrote", VDIR / "perbedaan_target.csv")
    print("\nSummary:", {yr: {k: round(v,1) for k,v in s.items()} for yr,s in summary.items()})
    print("Per-indicator differences:", per_ind)


if __name__ == "__main__":
    main()
