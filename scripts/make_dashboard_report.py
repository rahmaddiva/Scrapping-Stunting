"""
Generate reports/INDIKATOR_KECAMATAN.md from data/dashboard/dashboard_kecamatan.json
- Prevalensi stunting per kecamatan (map chart)
- Capaian indikator per kecamatan untuk tiap kelompok sasaran (bar chart)

Run:  .venv/Scripts/python.exe scripts/make_dashboard_report.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "dashboard" / "dashboard_kecamatan.json"
OUT = ROOT / "reports" / "INDIKATOR_KECAMATAN.md"

SRC_LABEL = ("Sumber: Dashboard eMonev — konvergensi.bangda.kemendagri.go.id/emonev/dashboardkabupaten "
             "(Kab. Tanah Laut), grafik \"Sebaran Prevalensi Stunting\" & \"Cakupan Indikator\". "
             "Periode 2026 · diambil 8 Desember 2026.")


def main():
    d = json.load(open(SRC, encoding="utf-8"))
    prev = d["prevalence_map"]
    groups = d["groups"]

    L = []
    A = L.append
    A("# Capaian Indikator & Prevalensi — per Kecamatan & Desa")
    A("")
    A("**eMonev Konvergensi Stunting · Kabupaten Tanah Laut · Periode 2026**")
    A("")
    A("Data diambil langsung dari grafik dashboard: **sebaran prevalensi stunting per kecamatan** dan "
      "**capaian indikator per kecamatan** untuk 6 kelompok sasaran, ditambah **prevalensi per desa** "
      "dari menu Demografi Balita.")
    A("")
    A(f'<p class="sumber">{SRC_LABEL}</p>')
    A("")

    # 1. Prevalensi
    A("## 1. Prevalensi Stunting per Kecamatan")
    A("")
    A("Diurutkan dari tertinggi (dari grafik peta):")
    A("")
    A("| Kecamatan | Kode | Prevalensi Stunting |")
    A("|---|---:|---:|")
    for p in sorted(prev, key=lambda x: -(x.get("value") or 0)):
        A(f"| {p.get('name')} | {p.get('key')} | {p.get('value'):.2f}% |")
    A("")

    # 2. Indicators per group
    A("## 2. Capaian Indikator per Kecamatan (per Kelompok Sasaran)")
    A("")
    A("Nilai dalam **persen** (%). Kolom `I1..In` = Indikator 1..n pada kelompok tersebut; "
      "nama lengkap indikator ada di bawah tiap tabel. Baris **KABUPATEN** = capaian agregat kabupaten.")
    A("")
    A("![Grafik Cakupan Indikator per Kecamatan (radar)](kec_radar.png)")
    A("")
    A("> Data **gabungan** per kecamatan (prevalensi dari peta + seluruh 31 indikator) tersedia dalam "
      "berkas `data/dashboard/kecamatan_gabungan.csv`.")
    A("")
    sec = 2
    for gid in sorted(groups, key=lambda x: int(x)):
        g = groups[gid]
        inds = g["indicators"]
        n = len(inds)
        data = g["data"]
        # ordered kecamatan: use prevalence order then KABUPATEN last
        keca = [p["name"] for p in sorted(prev, key=lambda x: -(x.get("value") or 0))]
        if "KABUPATEN" in data and "KABUPATEN" not in keca:
            keca.append("KABUPATEN")
        sec += 1
        A(f"### 2.{sec-2} {g['label']} ({n} indikator)")
        A("")
        header = "| Kecamatan | " + " | ".join(f"I{k}" for k in range(1, n + 1)) + " |"
        sep = "|---|" + "---:|" * n
        A(header)
        A(sep)
        for kec in keca:
            row = data.get(kec, {})
            cells = " | ".join(str(row.get(f"Ind{k}", "")) for k in range(1, n + 1))
            bold = "**" if kec == "KABUPATEN" else ""
            A(f"| {bold}{kec}{bold} | {cells} |")
        A("")
        # indicator name legend
        for it in inds:
            A(f"- **I{it['no']}** — {it['nama']}")
        A("")

    # 3. Prevalensi per desa (Demografi Balita)
    A("## 3. Prevalensi Stunting per Desa")
    A("")
    A("Data tingkat desa dari menu **Demografi Balita** (periode 2026), dikelompokkan per kecamatan "
      "dan diurutkan dari prevalensi tertinggi.")
    A("")
    A('<p class="sumber">Sumber: eMonev — Demografi Balita (konvergensi.bangda.kemendagri.go.id/emonev/demografi), periode 2026.</p>')
    A("")
    dem = json.load(open(ROOT / "data" / "2026" / "demografi_balita.json", encoding="utf-8"))
    bykec = {}
    for r in dem:
        bykec.setdefault(r["kecamatan"], []).append(r)
    kec_order = [p["name"] for p in sorted(prev, key=lambda x: -(x.get("value") or 0))]
    for kec in kec_order:
        rows = sorted(bykec.get(kec, []), key=lambda x: -(x.get("presentase") or 0))
        if not rows:
            continue
        A(f"**{kec}**")
        A("")
        A("| Desa/Kelurahan | Balita | Stunting | Prevalensi |")
        A("|---|---:|---:|---:|")
        for r in rows:
            A(f"| {r['desa_kelurahan']} | {r['jumlah_balita']} | {r['balita_stunting']} | {(r.get('presentase') or 0):.2f}% |")
        A("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L), encoding="utf-8")
    print(f"Wrote {OUT} ({len(L)} lines)")
    total_ind = sum(len(g["indicators"]) for g in groups.values())
    print(f"Groups: {len(groups)} | total indikator: {total_ind} | desa: {len(dem)}")


if __name__ == "__main__":
    main()
