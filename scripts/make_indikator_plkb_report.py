"""
Generate a shareable report for PLKB / operator Bina Bangda focusing on
3 indicators that operators fill on the Bina Bangda (eMonev) website:

    Indikator 05 - Pelayanan KB pascapersalinan (42 hari)
    Indikator 25 - Bimbingan perkawinan calon pengantin (materi stunting)
    Indikator 29 - Pendampingan kelompok sasaran oleh TPK

Source : "Data Capaian Layanan - Bina Bangda(1).xlsx" (Sheet1, header di baris 2)
Output :
    reports/CAPAIAN_PLKB_5_25_29.md      (laporan naratif + tabel)
    reports/plkb_distribusi.png          (histogram distribusi 3 indikator)
    reports/plkb_per_kecamatan.png       (rata-rata per kecamatan, grouped bar)
    data/indikator_plkb/per_desa.csv     (data bersih per desa, 3 indikator)
    data/indikator_plkb/per_kecamatan.csv(rata-rata & hitungan per kecamatan)

Run:  python scripts/make_indikator_plkb_report.py
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
SRC_XLSX = ROOT / "Data Capaian Layanan - Bina Bangda(1).xlsx"
OUT_MD = ROOT / "reports" / "CAPAIAN_PLKB_5_25_29.md"
OUT_DIST = ROOT / "reports" / "plkb_distribusi.png"
OUT_KEC = ROOT / "reports" / "plkb_per_kecamatan.png"
DATA_DIR = ROOT / "data" / "indikator_plkb"

TARGET = [5, 25, 29]
KEC_ORDER_PREV = [  # urutan kecamatan (baku, sesuai kode wilayah)
    "Panyipatan", "Takisung", "Kurau", "Bumi Makmur", "Bati Bati",
    "Tambang Ulang", "Pelaihari", "Batu Ampar", "Jorong", "Bajuin", "Kintap",
]

# ----------------------------------------------------------------------------- load
def load():
    df = pd.read_excel(SRC_XLSX, header=1)
    df.columns = [str(c).strip() for c in df.columns]
    ind_cols = {}
    for c in df.columns:
        m = re.match(r"^(\d{2})(.+)", c)
        if m:
            ind_cols[int(m.group(1))] = c
    df["kec"] = df["Nama Kecamatan"].astype(str).str.strip()
    df["desa"] = df["Nama Desa"].astype(str).str.strip()
    df["puskesmas"] = df["Nama Puskesmas"].astype(str).str.strip()
    for k in TARGET:
        df[f"V{k}"] = pd.to_numeric(df[ind_cols[k]], errors="coerce")
    names = {k: ind_cols[k][2:].strip() for k in TARGET}
    return df, ind_cols, names


def buckets(s):
    """Return ordered category labels -> count for an indicator series."""
    cats = [
        ("0 (belum terisi)", (s == 0).sum()),
        ("0-25%", ((s > 0) & (s <= 25)).sum()),
        ("25-50%", ((s > 25) & (s <= 50)).sum()),
        ("50-80%", ((s > 50) & (s <= 80)).sum()),
        ("80-100%", ((s > 80) & (s <= 100)).sum()),
        (">100% (anomali)", (s > 100).sum()),
    ]
    return cats


def fmt(v):
    return f"{v:.2f}"


# ----------------------------------------------------------------------------- main
def main():
    df, ind_cols, names = load()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    reports = ROOT / "reports"

    # treat kecamatan that only filled <=1 of 31 indicators as "blank / gagal input"
    all_ind_numeric = df[[ind_cols[k] for k in sorted(ind_cols)]].apply(pd.to_numeric, errors="coerce")
    df["n_filled"] = (all_ind_numeric > 0).sum(axis=1)
    blank_kec = sorted(df.groupby("kec")["n_filled"].mean().loc[lambda s: s < 2].index.tolist())

    # ---------- per-desa CSV ----------
    per_desa = df[["kec", "puskesmas", "desa"] + [f"V{k}" for k in TARGET]].copy()
    per_desa.columns = ["kecamatan", "puskesmas", "desa"] + [f"ind_{k}" for k in TARGET]
    per_desa[[f"ind_{k}" for k in TARGET]] = per_desa[[f"ind_{k}" for k in TARGET]].round(2)
    per_desa = per_desa.sort_values(["kecamatan", "desa"]).reset_index(drop=True)
    per_desa.to_csv(DATA_DIR / "per_desa.csv", index=False, encoding="utf-8-sig")

    # ---------- per-kecamatan table ----------
    rows = []
    for kec in KEC_ORDER_PREV:
        sub = df[df.kec == kec]
        r = {"kecamatan": kec, "jml_desa": len(sub)}
        for k in TARGET:
            r[f"mean_{k}"] = sub[f"V{k}"].mean()
            r[f"n0_{k}"] = int((sub[f"V{k}"] == 0).sum())
        rows.append(r)
    kec_tab = pd.DataFrame(rows)
    kec_tab["rata2_3ind"] = kec_tab[[f"mean_{k}" for k in TARGET]].mean(axis=1)
    kec_tab = kec_tab.sort_values("rata2_3ind").reset_index(drop=True)
    numcols = [c for c in kec_tab.columns if c not in ("kecamatan", "jml_desa")]
    kec_tab[numcols] = kec_tab[numcols].round(2)
    kec_tab.to_csv(DATA_DIR / "per_kecamatan.csv", index=False, encoding="utf-8-sig")

    # kabupaten aggregate (exclude blank kecamatan note kept as raw)
    agg = {k: df[f"V{k}"].mean() for k in TARGET}
    agg_ex = {k: df[~df.kec.isin(blank_kec)][f"V{k}"].mean() for k in TARGET}

    # ============================================================== CHARTS
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#9aa7b4"})
    BLUE = "#2a6bb3"
    colors = ["#c0392b", "#e67e22", "#f1c40f", "#3498db", "#27ae60", "#8e44ad"]
    cat_labels = ["0\n(belum)", "0-25%", "25-50%", "50-80%", "80-100%", ">100%"]
    short = {
        5: "KB Pascapersalinan (42 hari)",
        25: "Bimbingan Calon Pengantin",
        29: "Pendampingan oleh TPK",
    }

    # Fig 1: distribution (3 panels)
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.2))
    for ax, k in zip(axes, TARGET):
        cats = buckets(df[f"V{k}"])
        vals = [c[1] for c in cats]
        bars = ax.bar(cat_labels, vals, color=colors, edgecolor="#ffffff", linewidth=0.6)
        ax.set_title(f"Indikator {k:02d}\n{short[k]}", fontsize=10, fontweight="bold")
        ax.set_ylabel("Jumlah desa" if k == 5 else "")
        ax.set_ylim(0, max(vals) * 1.18 + 2)
        for b, v in zip(bars, vals):
            if v:
                ax.text(b.get_x() + b.get_width() / 2, v + 0.6, str(v),
                        ha="center", va="bottom", fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Distribusi Capaian 135 Desa — Indikator 5, 25, 29 (Bina Bangda, Tanah Laut)",
                 fontsize=11, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(OUT_DIST, dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Fig 2: grouped bar per kecamatan
    order = kec_tab["kecamatan"].tolist()
    fig, ax = plt.subplots(figsize=(12.5, 4.8))
    x = np.arange(len(order))
    w = 0.26
    for i, k in enumerate(TARGET):
        vals = [kec_tab.loc[kec_tab.kecamatan == c, f"mean_{k}"].values[0] for c in order]
        ax.bar(x + (i - 1) * w, vals, w, label=f"Indikator {k:02d}", color=colors[[0, 3, 5][i]],
               edgecolor="white", linewidth=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(order, rotation=25, ha="right")
    ax.set_ylabel("Rata-rata capaian (%)")
    ax.set_title("Rata-rata Capaian per Kecamatan — Indikator 5, 25, 29\n(diurutkan dari terendah)",
                 fontsize=11, fontweight="bold")
    ax.legend(frameon=False, ncol=3, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_ylim(0, 112)
    fig.tight_layout()
    fig.savefig(OUT_KEC, dpi=150, bbox_inches="tight")
    plt.close(fig)

    # ============================================================== MARKDOWN
    L = []
    A = L.append
    A("# Laporan Capaian Indikator PLKB — Bina Bangda")
    A("")
    A("**Fokus: Indikator 05, 25 & 29 · Kabupaten Tanah Laut · Data Capaian Layanan 2026**")
    A("")
    A('<p class="sumber">Sumber: sistem Bina Bangda / eMonev Konvergensi Stunting '
      '(konvergensi.bangda.kemendagri.go.id) — berkas "Data Capaian Layanan - Bina Bangda", '
      f"Sheet1. Cakupan: {len(df)} desa pada {df.kec.nunique()} kecamatan. "
      "Analisis dihitung langsung dari nilai yang diisi operator.</p>")
    A("")
    A("Laporan ini merangkum **3 indikator yang menjadi fokus pengisian operator PLKB** di "
      "website Bina Bangda. Untuk tiap indikator disajikan capaian rata-rata, sebaran, "
      "serta **desa dengan capaian tertinggi dan terendah**, ditambah catatan kualitas data "
      "yang perlu ditindaklanjuti (terutama desa/kecamatan yang **belum mengisi**).")
    A("")

    # ----- Ringkasan eksekutif -----
    A("## 1. Ringkasan Eksekutif")
    A("")
    A("| Indikator | Nama | Rata-rata Kab. | Desa = 0 (belum terisi) | Desa = 100% |")
    A("|---|---|---:|---:|---:|")
    for k in TARGET:
        s = df[f"V{k}"]
        A(f"| **{k:02d}** | {names[k]} | {fmt(s.mean())}% | "
          f"{int((s == 0).sum())} desa | {int((s == 100).sum())} desa |")
    A("")
    A("**Temuan utama:**")
    A("")
    A(f"1. **Indikator 29 (pendampingan TPK) paling rendah** di seluruh kabupaten — rata-rata "
      f"hanya **{fmt(agg[29])}%**, tidak ada desa yang mencapai 100%, dan sebagian besar desa "
      f"berada di bawah 25%. Ini prioritas utama perbaikan.")
    A(f"2. **Indikator 25 (bimbingan calon pengantin)** tergolong **tinggi** — rata-rata "
      f"**{fmt(agg[25])}%**, dengan **{int((df.V25==100).sum())} desa** sudah 100%. Namun masih ada "
      f"**{int((df.V25==0).sum())} desa bernilai 0** yang perlu dicek apakah benar-benar 0 atau belum diisi.")
    A(f"3. **Indikator 05 (KB pascapersalinan)** rata-rata **{fmt(agg[5])}%** dan paling beragam "
      f"(0% s.d. {fmt(df.V5.max())}%). Ada **{int((df.V5==0).sum())} desa bernilai 0** dan "
      f"**{int((df.V5>100).sum())} desa di atas 100%** (perlu koreksi).")
    A(f"4. **Gap pengisian data:** kecamatan **{', '.join(blank_kec)}** sebagian besar belum "
      f"mengisi (nilai 0 massal) — kemungkinan data belum diinput, bukan capaian riil 0%. "
      f"Perlu verifikasi/distribusi ulang pengisian.")
    A("")

    # ----- Daftar prioritas tindak lanjut -----
    A("## 2. Prioritas Tindak Lanjut")
    A("")
    A("Urutan penanganan yang disarankan:")
    A("")
    A("| Prioritas | Fokus | Alasan |")
    A("|---|---|---|")
    A("| 🔴 Tinggi | **Isi/benahi Indikator 29 (TPK)** pada semua desa | Rata-rata kabupaten hanya "
      f"{fmt(agg[29])}%; tidak ada desa 100% |")
    A(f"| 🔴 Tinggi | **Lengkapi data Indikator 05 & 25** di desa bernilai 0 | "
      f"{int((df.V5==0).sum())} desa (Ind 05) & {int((df.V25==0).sum())} desa (Ind 25) bernilai 0 |")
    A(f"| 🟠 Sedang | **Verifikasi kecamatan {', '.join(blank_kec)}** | Pengisian hampir kosong menyeluruh, "
      "kemungkinan data belum masuk |")
    A(f"| 🟠 Sedang | **Koreksi nilai > 100%** pada Indikator 05 | "
      f"{int((df.V5>100).sum())} desa: "
      + ", ".join(f"{r.desa} ({fmt(r.V5)}%)" for r in df[df.V5 > 100].itertuples())
      + " |")
    A("")

    # ----- Per indikator -----
    A("## 3. Analisis per Indikator")
    A("")
    for idx, k in enumerate(TARGET, start=1):
        s = df[f"V{k}"]
        A(f"### 3.{idx} Indikator {k:02d} — {names[k]}")
        A("")
        # stat line
        A(f"**Statistik:** rata-rata **{fmt(s.mean())}%** · median **{fmt(s.median())}%** · "
          f"terendah **{fmt(s.min())}%** · tertinggi **{fmt(s.max())}%** · "
          f"standar deviasi {fmt(s.std())}.")
        A("")
        # distribution table
        A("**Sebaran capaian (135 desa):**")
        A("")
        A("| Kategori | Jumlah desa | Proporsi |")
        A("|---|---:|---:|")
        for lab, cnt in buckets(s):
            A(f"| {lab} | {cnt} | {cnt/len(df)*100:.1f}% |")
        A("")

        # tertinggi / terendah
        A("**5 desa dengan capaian TERTINGGI:**")
        A("")
        A("| Kecamatan | Desa | Capaian |")
        A("|---|---|---:|")
        for r in df.sort_values(f"V{k}", ascending=False).head(5).itertuples():
            A(f"| {r.kec} | {r.desa} | {fmt(getattr(r, f'V{k}'))}% |")
        A("")
        A("**5 desa dengan capaian TERENDAH** (di luar desa yang datanya kosong menyeluruh):")
        A("")
        A("| Kecamatan | Desa | Capaian |")
        A("|---|---|---:|")
        cand = df[~df.kec.isin(blank_kec)]
        for r in cand.sort_values(f"V{k}", ascending=True).head(5).itertuples():
            A(f"| {r.kec} | {r.desa} | {fmt(getattr(r, f'V{k}'))}% |")
        A("")
        nblank = int(df[df.kec.isin(blank_kec)].shape[0])
        if nblank:
            A(f"> Catatan: {nblank} desa di kecamatan {', '.join(blank_kec)} juga bernilai 0% "
              "namun tidak ditampilkan karena datanya kosong menyeluruh (belum diinput), "
              "bukan capaian riil.")
            A("")
        # per-kec
        A(f"**Rata-rata per kecamatan (diurutkan dari terendah):**")
        A("")
        A("| Kecamatan | Jml Desa | Rata-rata | Desa = 0 |")
        A("|---|---:|---:|---:|")
        for r in kec_tab.sort_values(f"mean_{k}").itertuples():
            A(f"| {r.kecamatan} | {r.jml_desa} | {fmt(getattr(r, f'mean_{k}'))}% | "
              f"{getattr(r, f'n0_{k}')} |")
        A("")

    # ----- Kecamatan overview -----
    A("## 4. Rekapitulasi per Kecamatan (3 indikator)")
    A("")
    A("Rata-rata tiap indikator + rata-rata gabungan 3 indikator, diurutkan dari terendah:")
    A("")
    A("| Kecamatan | Jml Desa | Ind 05 | Ind 25 | Ind 29 | Rata-rata 3 Ind |")
    A("|---|---:|---:|---:|---:|---:|")
    for r in kec_tab.itertuples():
        A(f"| {r.kecamatan} | {r.jml_desa} | {fmt(r.mean_5)}% | {fmt(r.mean_25)}% | "
          f"{fmt(r.mean_29)}% | **{fmt(r.rata2_3ind)}%** |")
    A(f"| **KABUPATEN** | **{len(df)}** | **{fmt(agg[5])}%** | **{fmt(agg[25])}%** | "
      f"**{fmt(agg[29])}%** | **{fmt(np.mean(list(agg.values())))}%** |")
    A("")
    A("![Distribusi capaian 3 indikator](plkb_distribusi.png)")
    A("")
    A("![Rata-rata capaian per kecamatan](plkb_per_kecamatan.png)")
    A("")

    # ----- Data quality -----
    A("## 5. Catatan Kualitas Data (wajib dicek operator)")
    A("")
    # blank kec
    A(f"- **Kecamatan {', '.join(blank_kec)}**: hampir seluruh indikator bernilai 0 "
      f"(rata-rata hanya {df[df.kec.isin(blank_kec)].n_filled.mean():.1f} dari 31 indikator terisi). "
      "Nilai 0 pada ketiga indikator fokus kemungkinan besar **data belum diinput**, bukan capaian sebenarnya.")
    # all-three-zero desa
    allz = df[(df.V5 == 0) & (df.V25 == 0) & (df.V29 == 0)]
    A(f"- **{len(allz)} desa** bernilai 0 pada **ketiga** indikator sekaligus "
      f"(tersebar: " + ", ".join(f"{k} {v}" for k, v in allz.groupby('kec').size().items()) + "). "
      "Perlu dipastikan apakah memang 0 atau belum diisi.")
    # >100
    A(f"- **Nilai di atas 100%** (kemungkinan salah input): "
      + ", ".join(f"{r.desa} — Ind 05 = {fmt(r.V5)}%" for r in df[df.V5 > 100].itertuples()) + ".")
    # desa with 0 ind5/25 but positive 29 or vice versa
    A("- Banyak desa bernilai **100% sempurna** pada Indikator 25 namun **0%** pada Indikator 29 "
      "pada desa yang sama — menunjukkan cakupan program dan pendampingan belum sinkron.")
    A("")

    A("## 6. Rekomendasi")
    A("")
    A("1. **Kumpulkan & input data Indikator 29 (pendampingan TPK)** dari seluruh desa — indikator "
      "ini paling tertinggal dan menjadi penentu skor konvergensi.")
    A("2. **Verifikasi desa bernilai 0** pada Indikator 05 & 25; bedakan antara capaian nol dan data belum masuk.")
    A("3. **Sinkronkan** desa yang tinggi di Indikator 25 tetapi nol di Indikator 29.")
    A("4. **Koreksi nilai > 100%** pada Indikator 05 dan gunakan satuan persen yang konsisten.")
    A("5. **Aktifkan kembali pengisian** di kecamatan yang datanya kosong menyeluruh.")
    A("")
    A("---")
    A("")
    A("*Laporan dibuat otomatis dari berkas Excel Data Capaian Layanan — Bina Bangda. "
      "Angka dapat berubah bila data diperbarui.*")

    OUT_MD.write_text("\n".join(L), encoding="utf-8")
    print("Wrote", OUT_MD)
    print("Wrote", OUT_DIST)
    print("Wrote", OUT_KEC)
    print("Wrote", DATA_DIR / "per_desa.csv")
    print("Wrote", DATA_DIR / "per_kecamatan.csv")
    print("\nBlank kecamatan:", blank_kec)
    print("Aggregate means:", {k: round(v, 2) for k, v in agg.items()})
    print("All-three-zero desa:", len(allz))


if __name__ == "__main__":
    main()
