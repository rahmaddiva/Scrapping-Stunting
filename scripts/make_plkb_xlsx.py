"""
Generate an Excel (.xlsx) report for PLKB/operator Bina Bangda focusing on
Indikator 05, 25, 29.

Sumber data:
  - SNAPSHOT Excel : 'Data Capaian Layanan - Bina Bangda(1).xlsx' (file yang dipegang)
  - LIVE (otoritatif): situs Bina Bangda menu Capaian Layanan (/master1),
                       ditarik oleh scripts/fetch_web_capaian.py -> data/verifikasi/web_capaian_<yr>.json
                       untuk periode 2025 & 2026.

Prinsip: tidak menimpa laporan lama; workbook ini menyajikan KEDUA sumber
(snapshot Excel vs live) berdampingan agar user bisa memilih sumber otoritatif.

Output: reports/CAPAIAN_PLKB_5_25_29.xlsx

Run:  python scripts/make_plkb_xlsx.py
"""
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
import xlsxwriter

ROOT = Path(__file__).resolve().parent.parent
XLSX_SRC = ROOT / "Data Capaian Layanan - Bina Bangda(1).xlsx"
VDIR = ROOT / "data" / "verifikasi"
OUT = ROOT / "reports" / "CAPAIAN_PLKB_5_25_29.xlsx"

TARGET = [5, 25, 29]
NAMES = {
    5: "Pelayanan KB pascapersalinan (42 hari)",
    25: "Bimbingan perkawinan calon pengantin (materi stunting)",
    29: "Pendampingan kelompok sasaran oleh TPK",
}
KEC_ORDER = ["Panyipatan", "Takisung", "Kurau", "Bumi Makmur", "Bati Bati",
             "Tambang Ulang", "Pelaihari", "Batu Ampar", "Jorong", "Bajuin", "Kintap"]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def load_excel():
    df = pd.read_excel(XLSX_SRC, header=1)
    df.columns = [str(c).strip() for c in df.columns]
    ind = {int(re.match(r"^(\d{2})", c).group(1)): c
           for c in df.columns if re.match(r"^(\d{2})", c)}
    df["kec"] = df["Nama Kecamatan"].astype(str).str.strip()
    df["desa"] = df["Nama Desa"].astype(str).str.strip()
    for k in range(1, 32):
        df[f"V{k}"] = pd.to_numeric(df[ind[k]], errors="coerce")
    df["key"] = df["kec"].map(norm) + "|" + df["desa"].map(norm)
    return df


def load_live(yr):
    rows = pd.read_json(VDIR / f"web_capaian_{yr}.json", encoding="utf-8")
    for k in range(1, 32):
        rows[f"V{k}"] = pd.to_numeric(rows[f"V{k}"], errors="coerce")
    rows["key"] = rows["kec"].map(norm) + "|" + rows["desa"].map(norm)
    return rows


def main():
    ex = load_excel()
    l25 = load_live("2025")
    l26 = load_live("2026")
    stamp = datetime.now().strftime("%d %b %Y %H:%M")

    wb = xlsxwriter.Workbook(OUT, {"nan_inf_to_errors": True})

    # ---------------- formats ----------------
    F = {}
    F["title"] = wb.add_format({"bold": True, "font_size": 16, "font_color": "#123a63"})
    F["sub"] = wb.add_format({"italic": True, "font_size": 9, "font_color": "#6b7785"})
    F["h2"] = wb.add_format({"bold": True, "font_size": 12, "font_color": "#ffffff",
                             "bg_color": "#2a6bb3", "border": 1, "border_color": "#21568f"})
    F["hdr"] = wb.add_format({"bold": True, "font_size": 10, "font_color": "#ffffff",
                              "bg_color": "#2a6bb3", "border": 1, "border_color": "#21568f",
                              "align": "center", "valign": "vcenter", "text_wrap": True})
    F["hdr2"] = wb.add_format({"bold": True, "font_size": 9, "font_color": "#ffffff",
                               "bg_color": "#1b4f86", "border": 1, "border_color": "#153f6b",
                               "align": "center", "valign": "vcenter", "text_wrap": True})
    F["cell"] = wb.add_format({"font_size": 9, "border": 1, "border_color": "#cfdae6"})
    F["cellc"] = wb.add_format({"font_size": 9, "border": 1, "border_color": "#cfdae6", "align": "center"})
    F["num"] = wb.add_format({"font_size": 9, "border": 1, "border_color": "#cfdae6", "num_format": "0.00", "align": "center"})
    F["int"] = wb.add_format({"font_size": 9, "border": 1, "border_color": "#cfdae6", "num_format": "0", "align": "center"})
    F["bold"] = wb.add_format({"font_size": 9, "bold": True, "border": 1, "border_color": "#cfdae6"})
    F["label"] = wb.add_format({"font_size": 10, "bold": True, "font_color": "#123a63"})
    F["text"] = wb.add_format({"font_size": 10, "text_wrap": True, "valign": "top"})
    F["note"] = wb.add_format({"font_size": 9, "italic": True, "font_color": "#8a5a00",
                               "bg_color": "#fff7e6", "border": 1, "border_color": "#f0b429", "text_wrap": True, "valign": "top"})
    F["ok"] = wb.add_format({"font_size": 9, "font_color": "#1e7d32", "bold": True})

    # ---------------- helpers ----------------
    def sanitize(df):
        return df.replace([float("inf"), float("-inf")], pd.NA)

    # per-kecamatan (live 2026) — exclude no rows
    def per_kec(live):
        g = live.groupby("kec").agg(
            jml=("desa", "size"),
            **{f"V{k}": (f"V{k}", "mean") for k in TARGET},
            **{f"z{k}": (f"V{k}", lambda s: int((s == 0).sum())) for k in TARGET},
        )
        g["rata2"] = g[[f"V{k}" for k in TARGET]].mean(axis=1)
        return g

    g26 = per_kec(l26)

    # =========================================================== README
    ws = wb.add_worksheet("README")
    ws.set_column("A:A", 3)
    ws.set_column("B:B", 30)
    ws.set_column("C:H", 16)
    ws.write("B2", "Laporan Capaian Indikator PLKB — Bina Bangda", F["title"])
    ws.write("B3", "Fokus: Indikator 05, 25 & 29 · Kabupaten Tanah Laut · Data Capaian Layanan", F["sub"])
    rows = [
        ("Sumber data", ""),
        ("• LIVE (otoritatif)", "Situs Bina Bangda / eMonev — menu Capaian Layanan (/master1)"),
        ("• Periode live", "2026 (utama) & 2025 (banding)",),
        ("• Snapshot Excel", "'Data Capaian Layanan - Bina Bangda(1).xlsx' (file yang dipegang)"),
        ("Diambil / dibuat", stamp),
        ("Cakupan", f"{len(l26)} desa pada {l26.kec.nunique()} kecamatan"),
    ]
    r = 5
    for a, b in rows:
        ws.write(r, 1, a, F["label"] if b == "" else F["cell"])
        if b:
            ws.write(r, 2, b, F["text"])
        r += 1

    r += 1
    ws.merge_range(r, 1, r, 7,
        "PENTING — Snapshot Excel vs Live: Nilai di file Excel TIDAK sama dengan yang tampil di situs saat ini. "
        "Sebagian kolom di Excel masih 0 / belum terisi (bahkan seluruh kecamatan Takisung & beberapa kolom "
        "indikator untuk Jorong/Bajuin), padahal di situs sudah terisi. Karena itu laporan ini menyajikan "
        "KEDUA sumber berdampingan (sheet 'Live 2026', 'Live 2025', dan 'Excel vs Live') agar Anda bisa "
        "memilih sumber otoritatif. Rekomendasi: gunakan data LIVE sebagai acuan.", F["note"])
    ws.set_row(r, 64)
    r += 2

    ws.write(r, 1, "Struktur workbook", F["h2"]); ws.merge_range(r,1,r,7,"", F["h2"]); r += 1
    sheets = [
        ("Ringkasan", "Ringkasan 3 indikator: rata-rata live 2026/2025 & snapshot Excel + jumlah desa bernilai 0."),
        ("Live 2026 per Kecamatan", "Rata-rata Ind 05/25/29 per kecamatan (data live 2026) + peringkat + grafik."),
        ("Live 2026 per Desa", "Capaian Ind 05/25/29 tiap desa (data live 2026), berwarna otomatis."),
        ("Tertinggi Terendah", "5 desa tertinggi & 5 desa terendah tiap indikator (live 2026)."),
        ("Distribusi", "Sebaran jumlah desa per kategori capaian (live 2026) + grafik."),
        ("Live 2025 per Desa", "Capaian Ind 05/25/29 tiap desa untuk periode 2025 (pembanding)."),
        ("Excel vs Live", "Perbandingan nilai Excel vs live 2026 vs live 2025 per desa (transparansi)."),
        ("Anomali Excel", "Daftar kolom indikator yang seluruhnya 0 di snapshot Excel per kecamatan."),
    ]
    for name, desc in sheets:
        ws.write(r, 1, name, F["bold"])
        ws.merge_range(r, 2, r, 7, desc, F["text"])
        r += 1

    # =========================================================== Ringkasan
    ws = wb.add_worksheet("Ringkasan")
    ws.set_column("A:A", 6); ws.set_column("B:B", 46)
    for c in "CDEFGH": ws.set_column(f"{c}:{c}", 15)
    ws.write("A1", "Ringkasan — Indikator 05, 25, 29", F["title"])
    ws.write("A2", f"Periode live 2026 (utama); snapshot Excel = file yang dipegang. Dibuat {stamp}.", F["sub"])
    hdr = ["No", "Indikator", "Rata-rata LIVE 2026", "Rata-rata LIVE 2025",
           "Rata-rata Snapshot Excel", "Desa = 0 (Live 2026)", "Desa = 0 (Excel)"]
    ws.write_row(3, 0, hdr, F["hdr"])
    for i, k in enumerate(TARGET, 1):
        rr = 3 + i
        ws.write(rr, 0, i, F["cellc"])
        ws.write(rr, 1, f"{k:02d} — {NAMES[k]}", F["cell"])
        ws.write_number(rr, 2, round(l26[f'V{k}'].mean(), 2), F["num"])
        ws.write_number(rr, 3, round(l25[f'V{k}'].mean(), 2), F["num"])
        ws.write_number(rr, 4, round(ex[f'V{k}'].mean(), 2), F["num"])
        ws.write_number(rr, 5, int((l26[f'V{k}'] == 0).sum()), F["int"])
        ws.write_number(rr, 6, int((ex[f'V{k}'] == 0).sum()), F["int"])

    # temuan utama
    ws.write("A8", "Temuan utama", F["h2"]); ws.merge_range(8, 0, 8, 6, "Temuan utama", F["h2"])
    findings = [
        f"Indikator 29 (pendampingan TPK) tetap yang TERENDAH. Rata-rata live 2026 = "
        f"{l26['V29'].mean():.2f}% (Excel {ex['V29'].mean():.2f}%). Tidak ada desa mencapai 100%.",
        f"Indikator 25 tertinggi: rata-rata live 2026 = {l26['V25'].mean():.2f}%; "
        f"{int((l26['V25']>=99.995).sum())} desa sudah 100% (live).",
        f"Indikator 05: rata-rata live 2026 = {l26['V5'].mean():.2f}%; "
        f"paling beragam antar desa.",
        "Snapshot Excel banyak bernilai 0 yang ternyata SUDAH terisi di situs (mis. Takisung, dan kolom "
        "22/23/26/27/28/30/31 Jorong & Bajuin). Lihat sheet 'Excel vs Live' & 'Anomali Excel'.",
    ]
    rr = 9
    for f in findings:
        ws.merge_range(rr, 0, rr, 6, "• " + f, F["text"]); ws.set_row(rr, 30); rr += 1

    # =========================================================== Live 2026 per Kecamatan
    ws = wb.add_worksheet("Live 2026 per Kecamatan")
    ws.set_column("A:A", 4); ws.set_column("B:B", 18)
    for c in "CDEFGH": ws.set_column(f"{c}:{c}", 13)
    ws.write("A1", "Capaian Rata-rata per Kecamatan — LIVE 2026", F["title"])
    ws.write("A2", "Diurutkan dari rata-rata 3 indikator terendah. Sumber: situs Bina Bangda /master1, periode 2026.", F["sub"])
    hdr = ["Peringkat", "Kecamatan", "Jml Desa", "Ind 05 (%)", "Ind 25 (%)", "Ind 29 (%)", "Rata-rata 3 Ind (%)"]
    ws.write_row(3, 0, hdr, F["hdr"])
    gk = g26.sort_values("rata2").reset_index()
    first_data = 4
    for i, r_ in enumerate(gk.itertuples(), 1):
        rr = 3 + i
        ws.write_number(rr, 0, i, F["int"])
        ws.write(rr, 1, r_.kec, F["cell"])
        ws.write_number(rr, 2, int(r_.jml), F["int"])
        ws.write_number(rr, 3, round(r_.V5, 2), F["num"])
        ws.write_number(rr, 4, round(r_.V25, 2), F["num"])
        ws.write_number(rr, 5, round(r_.V29, 2), F["num"])
        ws.write_number(rr, 6, round(r_.rata2, 2), F["num"])
    last = 3 + len(gk)
    # color scale on value columns
    for col in ["D", "E", "F", "G"]:
        ws.conditional_format(f"{col}{first_data+1}:{col}{last+1}",
            {"type": "3_color_scale", "min_type": "num", "min_value": 0, "mid_type": "num", "mid_value": 50,
             "max_type": "num", "max_value": 100, "min_color": "#f8696b", "mid_color": "#ffeb84", "max_color": "#63be7b"})
    # chart
    chart = wb.add_chart({"type": "column"})
    cats = f"='Live 2026 per Kecamatan'!$B${first_data+1}:$B${last+1}"
    for i, k in enumerate(TARGET):
        col = ["D", "E", "F"][i]
        chart.add_series({"name": f"Ind {k:02d}",
                          "categories": cats,
                          "values": f"='Live 2026 per Kecamatan'!${col}${first_data+1}:${col}${last+1}"})
    chart.set_title({"name": "Rata-rata Capaian per Kecamatan (LIVE 2026)"})
    chart.set_y_axis({"name": "Persen (%)", "min": 0, "max": 100})
    chart.set_x_axis({"name": "Kecamatan"})
    chart.set_legend({"position": "bottom"})
    chart.set_size({"width": 760, "height": 380})
    ws.insert_chart(f"A{last+3}", chart)

    # =========================================================== Live 2026 per Desa
    def write_desa_sheet(name, live, title, note):
        ws = wb.add_worksheet(name)
        ws.set_column("A:A", 4); ws.set_column("B:B", 16); ws.set_column("C:C", 24)
        for c in "DEFG": ws.set_column(f"{c}:{c}", 13)
        ws.write("A1", title, F["title"])
        ws.write("A2", note, F["sub"])
        hdr = ["No", "Kecamatan", "Desa", "Ind 05 (%)", "Ind 25 (%)", "Ind 29 (%)", "Rata-rata 3 Ind (%)"]
        ws.write_row(3, 0, hdr, F["hdr"])
        d = live.copy()
        d["rata2"] = d[[f"V{k}" for k in TARGET]].mean(axis=1)
        d["kecord"] = d["kec"].apply(lambda x: KEC_ORDER.index(x) if x in KEC_ORDER else 99)
        d = d.sort_values(["kecord", "rata2", "desa"])
        fd = 4
        for i, r_ in enumerate(d.itertuples(), 1):
            rr = 3 + i
            ws.write_number(rr, 0, i, F["int"])
            ws.write(rr, 1, r_.kec, F["cell"])
            ws.write(rr, 2, r_.desa, F["cell"])
            ws.write_number(rr, 3, round(r_.V5, 2) if pd.notna(r_.V5) else None, F["num"])
            ws.write_number(rr, 4, round(r_.V25, 2) if pd.notna(r_.V25) else None, F["num"])
            ws.write_number(rr, 5, round(r_.V29, 2) if pd.notna(r_.V29) else None, F["num"])
            ws.write_number(rr, 6, round(r_.rata2, 2) if pd.notna(r_.rata2) else None, F["num"])
        last = 3 + len(d)
        for col in ["D", "E", "F", "G"]:
            ws.conditional_format(f"{col}{fd+1}:{col}{last+1}",
                {"type": "3_color_scale", "min_type": "num", "min_value": 0, "mid_type": "num", "mid_value": 50,
                 "max_type": "num", "max_value": 100, "min_color": "#f8696b", "mid_color": "#ffeb84", "max_color": "#63be7b"})
        ws.freeze_panes(4, 3)
        ws.autofilter(3, 0, last, 6)
        return ws

    write_desa_sheet("Live 2026 per Desa", l26,
                     "Capaian per Desa — LIVE 2026",
                     "Sumber: situs Bina Bangda /master1, periode 2026. Diurutkan per kecamatan lalu rata-rata terendah.")
    write_desa_sheet("Live 2025 per Desa", l25,
                     "Capaian per Desa — LIVE 2025",
                     "Sumber: situs Bina Bangda /master1, periode 2025 (pembanding).")

    # =========================================================== Tertinggi Terendah
    ws = wb.add_worksheet("Tertinggi Terendah")
    ws.set_column("A:A", 4); ws.set_column("B:B", 10); ws.set_column("C:C", 18)
    ws.set_column("D:D", 26); ws.set_column("E:E", 12)
    ws.write("A1", "5 Desa Tertinggi & 5 Desa Terendah per Indikator — LIVE 2026", F["title"])
    ws.write("A2", "Berdasarkan data live periode 2026.", F["sub"])
    row = 3
    for k in TARGET:
        ws.merge_range(row, 0, row, 4, f"Indikator {k:02d} — {NAMES[k]}", F["h2"]); row += 1
        ws.write_row(row, 0, ["Peringkat", "Jenis", "Kecamatan", "Desa", "Capaian (%)"], F["hdr"]); row += 1
        dd = l26[["kec", "desa", f"V{k}"]].dropna().sort_values(f"V{k}", ascending=False)
        top = dd.head(5).reset_index(drop=True)
        bot = dd.tail(5).sort_values(f"V{k}", ascending=True).reset_index(drop=True)
        for i in range(5):
            ws.write_number(row, 0, i + 1, F["int"])
            ws.write(row, 1, "TERTINGGI", F["ok"])
            ws.write(row, 2, top.loc[i, "kec"], F["cell"])
            ws.write(row, 3, top.loc[i, "desa"], F["cell"])
            ws.write_number(row, 4, round(top.loc[i, f"V{k}"], 2), F["num"])
            row += 1
        for i in range(5):
            ws.write_number(row, 0, i + 1, F["int"])
            ws.write(row, 1, "TERENDAH", F["cell"])
            ws.write(row, 2, bot.loc[i, "kec"], F["cell"])
            ws.write(row, 3, bot.loc[i, "desa"], F["cell"])
            ws.write_number(row, 4, round(bot.loc[i, f"V{k}"], 2), F["num"])
            row += 1
        row += 1

    # =========================================================== Distribusi
    ws = wb.add_worksheet("Distribusi")
    ws.set_column("A:A", 32)
    for c in "BCDEF": ws.set_column(f"{c}:{c}", 12)
    ws.write("A1", "Distribusi Jumlah Desa per Kategori Capaian — LIVE 2026", F["title"])
    cats = ["0 (belum terisi)", "0-25%", "25-50%", "50-80%", "80-100%", ">100%"]
    def bucket_counts(s):
        return [int((s == 0).sum()), int(((s > 0) & (s <= 25)).sum()), int(((s > 25) & (s <= 50)).sum()),
                int(((s > 50) & (s <= 80)).sum()), int(((s > 80) & (s <= 100)).sum()), int((s > 100).sum())]
    ws.write_row(2, 0, ["Kategori"] + [f"Ind {k:02d}" for k in TARGET], F["hdr"])
    counts = {k: bucket_counts(l26[f"V{k}"]) for k in TARGET}
    for i, cat in enumerate(cats):
        ws.write(3 + i, 0, cat, F["cell"])
        for j, k in enumerate(TARGET):
            ws.write_number(3 + i, 1 + j, counts[k][i], F["int"])
    chart = wb.add_chart({"type": "column"})
    chart.add_series({"name": "Ind 05", "categories": "='Distribusi'!$A$4:$A$9", "values": "='Distribusi'!$B$4:$B$9"})
    chart.add_series({"name": "Ind 25", "categories": "='Distribusi'!$A$4:$A$9", "values": "='Distribusi'!$C$4:$C$9"})
    chart.add_series({"name": "Ind 29", "categories": "='Distribusi'!$A$4:$A$9", "values": "='Distribusi'!$D$4:$D$9"})
    chart.set_title({"name": "Sebaran Desa per Kategori (LIVE 2026)"})
    chart.set_y_axis({"name": "Jumlah desa"})
    chart.set_legend({"position": "bottom"})
    chart.set_size({"width": 720, "height": 340})
    ws.insert_chart("A11", chart)

    # =========================================================== Excel vs Live
    ws = wb.add_worksheet("Excel vs Live")
    ws.set_column("A:A", 16); ws.set_column("B:B", 24)
    for c in "CDEFGHIJ": ws.set_column(f"{c}:{c}", 11)
    ws.write("A1", "Perbandingan Snapshot Excel vs Live (Ind 05/25/29)", F["title"])
    ws.write("A2", "Sel kosong (0) di Excel sering sudah terisi di situs. Live 2026 = acuan otoritatif.", F["sub"])
    # two-row header
    ws.merge_range(3, 0, 4, 0, "Kecamatan", F["hdr"])
    ws.merge_range(3, 1, 4, 1, "Desa", F["hdr"])
    for gi, k in enumerate(TARGET):
        c0 = 2 + gi * 3
        ws.merge_range(3, c0, 3, c0 + 2, f"Ind {k:02d}", F["hdr"])
        ws.write(4, c0, "Excel", F["hdr2"])
        ws.write(4, c0 + 1, "Live 2026", F["hdr2"])
        ws.write(4, c0 + 2, "Live 2025", F["hdr2"])
    # merge live maps
    m25 = l25.set_index("key"); m26 = l26.set_index("key")
    d = ex.copy()
    d["kecord"] = d["kec"].apply(lambda x: KEC_ORDER.index(x) if x in KEC_ORDER else 99)
    d = d.sort_values(["kecord", "desa"])
    rr = 5
    for r_ in d.itertuples():
        ws.write(rr, 0, r_.kec, F["cell"])
        ws.write(rr, 1, r_.desa, F["cell"])
        for gi, k in enumerate(TARGET):
            c0 = 2 + gi * 3
            ev = getattr(r_, f"V{k}")
            v26 = m26.loc[r_.key, f"V{k}"] if r_.key in m26.index else None
            v25 = m25.loc[r_.key, f"V{k}"] if r_.key in m25.index else None
            ws.write_number(rr, c0, round(ev, 2) if pd.notna(ev) else None, F["num"])
            ws.write_number(rr, c0 + 1, round(v26, 2) if pd.notna(v26) else None, F["num"])
            ws.write_number(rr, c0 + 2, round(v25, 2) if pd.notna(v25) else None, F["num"])
        rr += 1
    last = rr - 1
    ws.freeze_panes(5, 2)
    ws.autofilter(4, 0, last, 10)

    # =========================================================== Anomali Excel
    ws = wb.add_worksheet("Anomali Excel")
    ws.set_column("A:A", 4); ws.set_column("B:B", 16); ws.set_column("C:C", 60); ws.set_column("D:D", 12)
    ws.write("A1", "Anomali Snapshot Excel — Kolom Indikator yang Seluruhnya 0 per Kecamatan", F["title"])
    ws.write("A2", "Menandai indikator yang SEMUA desanya bernilai 0 di file Excel (indikasi belum terisi).", F["sub"])
    ws.write_row(3, 0, ["No", "Kecamatan", "Indikator yang seluruhnya 0", "Jml kolom kosong"], F["hdr"])
    rr = 4; no = 1
    for kec in KEC_ORDER:
        sub = ex[ex.kec == kec]
        zero_cols = [k for k in range(1, 32) if (sub[f"V{k}"] == 0).all()]
        # group into readable ranges/numbers
        txt = ", ".join(f"{k:02d}" for k in zero_cols) if zero_cols else "— (tidak ada)"
        ws.write_number(rr, 0, no, F["int"])
        ws.write(rr, 1, kec, F["cell"])
        ws.write(rr, 2, txt, F["cell"])
        ws.write_number(rr, 3, len(zero_cols), F["int"])
        rr += 1; no += 1

    wb.close()
    print("Wrote", OUT)
    print("Live 2026 means:", {k: round(l26[f'V{k}'].mean(),2) for k in TARGET})
    print("Excel  means:", {k: round(ex[f'V{k}'].mean(),2) for k in TARGET})


if __name__ == "__main__":
    main()
