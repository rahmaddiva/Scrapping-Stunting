"""
Scrape eMonev menus from https://konvergensi.bangda.kemendagri.go.id/emonev/
for BOTH available periods (Tahun 2025 & Tahun 2026).

Periods (verified by probing setperiode/1..16):
  id=7 -> Tahun 2025  (has data)
  id=8 -> Tahun 2026  (has data)
  id>=9 -> Tahun 2027 (empty / future) — not scraped
  (No semester periods exist; periods are yearly.)

The active period lives in the server-side session (cookie `ci_session`);
switching is `GET /emonev/setperiode/{id}`. We set the period, then fetch each
menu and VERIFY the "Periode YYYY" label in the returned HTML before using data.

All menus are present in the raw server HTML (client-side DataTables), so a
lightweight Scrapling HTTP fetch is enough (no browser / no `scrapling install`).

Folder layout (project root = parent of this scripts/ dir):
  data/<year>/<menu>.csv|json
  data/<year>/skor_konvergensi_<table>.csv  and skor_konvergensi.json
"""
import csv
import json
import re
import sys
from pathlib import Path

from scrapling.fetchers import FetcherSession

BASE = "https://konvergensi.bangda.kemendagri.go.id/emonev"
ROOT = Path(__file__).resolve().parent.parent          # project root
DATA_DIR = ROOT / "data"
COOKIE_FILE = ROOT / ".session_cookie"

PERIODS = [("7", "2025"), ("8", "2026")]  # setperiode id -> year


# ---------- helpers ----------
def clean(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


def cell_text(td) -> str:
    return clean(td.get_all_text())


def cell_href(td):
    a = td.css("a::attr(href)")
    return a.get() if a else None


def parse_int(s: str):
    """Counts with comma-thousands: '5,213' -> 5213."""
    t = clean(s).replace(",", "")
    if t == "":
        return None
    try:
        return int(float(t))
    except ValueError:
        return s


def num_or_raw(s: str):
    """Targets: dot=decimal ('22.50' -> 22.5); else raw string."""
    t = clean(s)
    if t == "":
        return None
    try:
        return float(t)
    except ValueError:
        return t


def write_csv(path: Path, columns, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(records)


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def period_of(page):
    m = re.search(r"Periode\s*(\d{4})", page.html_content or "")
    return m.group(1) if m else None


def set_period(session, pid, cookies):
    session.get(f"{BASE}/setperiode/{pid}", cookies=cookies, follow_redirects=True)


def fetch(session, path, cookies, expected_year):
    page = session.get(f"{BASE}/{path}", cookies=cookies, follow_redirects=True)
    if page.status != 200:
        raise RuntimeError(f"{path} -> status {page.status}")
    if not page.css("table"):
        raise RuntimeError(f"{path} -> no table (login redirect?)")
    actual = period_of(page)
    if actual and actual != expected_year:
        raise RuntimeError(f"{path}: expected periode {expected_year}, page shows {actual}")
    return page


# ---------- menu parsers ----------
def parse_demografi(page):
    cols = ["no", "kecamatan", "puskesmas", "desa_kelurahan",
            "jumlah_balita", "balita_stunting", "presentase", "status"]
    recs = []
    for tr in page.css("#table-2 tbody tr"):
        td = tr.css("td")
        if len(td) < 6:
            continue
        c = [cell_text(x) for x in td]
        recs.append({
            "no": parse_int(c[0]), "kecamatan": c[1], "puskesmas": c[2],
            "desa_kelurahan": c[3], "jumlah_balita": parse_int(c[4]),
            "balita_stunting": parse_int(c[5]),
            "presentase": num_or_raw(c[6]) if len(c) > 6 else None,
            "status": c[7] if len(c) > 7 else "",
        })
    return "demografi_balita", cols, recs


def parse_target_rpjmd(page):
    cols = ["no", "kategori", "target", "baseline_2024", "tahun_2025",
            "tahun_2026", "tahun_2027", "tahun_2028", "tahun_2029",
            "regulasi", "nomor_regulasi", "dokumen", "dokumen_url", "status"]
    recs = []
    for tr in page.css("#table-2 tbody tr"):
        td = tr.css("td")
        if len(td) < 13:
            continue
        c = [cell_text(x) for x in td]
        recs.append({
            "no": parse_int(c[1]), "kategori": c[0], "target": c[2],
            "baseline_2024": num_or_raw(c[3]), "tahun_2025": num_or_raw(c[4]),
            "tahun_2026": num_or_raw(c[5]), "tahun_2027": num_or_raw(c[6]),
            "tahun_2028": num_or_raw(c[7]), "tahun_2029": num_or_raw(c[8]),
            "regulasi": c[9], "nomor_regulasi": c[10], "dokumen": c[11],
            "dokumen_url": cell_href(td[11]), "status": c[12],
        })
    return "target_rpjmd", cols, recs


def parse_target_rkpd(page):
    cols = ["no", "target_rkpd", "baseline_2025", "tahun_2026",
            "regulasi", "nomor_regulasi", "status"]
    recs = []
    for tr in page.css("#table-2 tbody tr"):
        td = tr.css("td")
        if len(td) < 7:
            continue
        c = [cell_text(x) for x in td]
        recs.append({
            "no": parse_int(c[0]), "target_rkpd": c[1],
            "baseline_2025": num_or_raw(c[2]), "tahun_2026": num_or_raw(c[3]),
            "regulasi": c[4], "nomor_regulasi": c[5], "status": c[6],
        })
    return "target_rkpd", cols, recs


def parse_data_sasaran(page):
    cols = ["no", "id_kecamatan", "nama_kecamatan", "nama_puskesmas",
            "id_desa_bps", "id_desa_kemendagri", "nama_desa", "jumlah_penduduk",
            "jumlah_keluarga_rt", "jumlah_remaja_putri", "jumlah_ibu_hamil",
            "jumlah_ibu_nifas", "jumlah_calon_pengantin", "jumlah_ibu_hamil_kek",
            "jumlah_anak_0_5_bulan", "jumlah_anak_6_23_bulan", "jumlah_anak_24_59_bulan",
            "jumlah_kasus_diare_0_59_bulan", "jumlah_anak_0_23_gizi_buruk",
            "jumlah_anak_0_23_gizi_kurang", "jumlah_anak_24_59_gizi_buruk",
            "jumlah_anak_24_59_gizi_kurang", "anak_usia_0_17_tahun"]
    recs = []
    for tr in page.css("#table-2 tbody tr"):
        td = tr.css("td")
        if len(td) < 23:
            continue
        c = [cell_text(x) for x in td]
        recs.append({
            "no": parse_int(c[0]), "id_kecamatan": c[1], "nama_kecamatan": c[2],
            "nama_puskesmas": c[3], "id_desa_bps": c[4], "id_desa_kemendagri": c[5],
            "nama_desa": c[6], "jumlah_penduduk": parse_int(c[7]),
            "jumlah_keluarga_rt": parse_int(c[8]), "jumlah_remaja_putri": parse_int(c[9]),
            "jumlah_ibu_hamil": parse_int(c[10]), "jumlah_ibu_nifas": parse_int(c[11]),
            "jumlah_calon_pengantin": parse_int(c[12]), "jumlah_ibu_hamil_kek": parse_int(c[13]),
            "jumlah_anak_0_5_bulan": parse_int(c[14]), "jumlah_anak_6_23_bulan": parse_int(c[15]),
            "jumlah_anak_24_59_bulan": parse_int(c[16]),
            "jumlah_kasus_diare_0_59_bulan": parse_int(c[17]),
            "jumlah_anak_0_23_gizi_buruk": parse_int(c[18]),
            "jumlah_anak_0_23_gizi_kurang": parse_int(c[19]),
            "jumlah_anak_24_59_gizi_buruk": parse_int(c[20]),
            "jumlah_anak_24_59_gizi_kurang": parse_int(c[21]),
            "anak_usia_0_17_tahun": parse_int(c[22]),
        })
    return "data_sasaran", cols, recs


def parse_skor(page):
    """Skor page: number of tables varies by period (2026 has 3, 2025 has 2).
    All have id='table2'. Classify each table by header text."""
    tables = [t for t in page.css("table") if t.css("tbody tr")]

    def headers_of(t):
        return [clean(h.text) for h in t.css("thead th")]

    def rows_of(t, n):
        out = []
        for tr in t.css("tbody tr"):
            td = tr.css("td")
            if len(td) < n:
                continue
            out.append([cell_text(x) for x in td])
        return out

    p_cols = ["no", "parameter_penilaian", "bobot_parameter",
              "nilai_kelengkapan_maksimal", "nilai_kelengkapan_nilai",
              "nilai_ketepatan_waktu_maksimal", "nilai_ketepatan_waktu_nilai",
              "nilai_kualitas_maksimal", "nilai_kualitas_nilai",
              "total_nilai", "nilai_parameter"]
    b_cols = ["no", "indikator", "parameter", "bobot_parameter", "skor", "nilai"]
    a_cols = ["no", "komponen_penilaian_aksi", "bobot", "nilai"]
    combined = {"parameter_penilaian": [], "pembinaan_pengawasan": [], "komponen_aksi": []}
    for t in tables:
        joined = " | ".join(headers_of(t)).lower()
        if "parameter penilaian" in joined:
            combined["parameter_penilaian"] = [dict(zip(p_cols, r)) for r in rows_of(t, 11)]
        elif "indikator" in joined and "skor" in joined:
            combined["pembinaan_pengawasan"] = [dict(zip(b_cols, r)) for r in rows_of(t, 6)]
        elif "komponen penilaian aksi" in joined:
            combined["komponen_aksi"] = [dict(zip(a_cols, r)) for r in rows_of(t, 4)]
    if not any(combined.values()):
        raise RuntimeError(f"[Skor] no recognized tables; headers seen: {[headers_of(t) for t in tables]}")
    return "skor_konvergensi", combined


MENUS = [
    ("demografi", "demografi", parse_demografi),
    ("target", "target_rpjmd", parse_target_rpjmd),
    ("targetrkpd", "target_rkpd", parse_target_rkpd),
    ("sasaran", "data_sasaran", parse_data_sasaran),
    ("kinerja", "skor_konvergensi", parse_skor),
]


def main() -> int:
    cookie_value = COOKIE_FILE.read_text(encoding="utf-8").strip()
    cookies = {"ci_session": cookie_value}
    summary = []
    with FetcherSession(impersonate="chrome", stealthy_headers=True, timeout=60) as session:
        for pid, year in PERIODS:
            out_dir = DATA_DIR / year
            out_dir.mkdir(parents=True, exist_ok=True)
            set_period(session, pid, cookies)
            print(f"\n########## PERIODE {year} (setperiode/{pid}) -> data/{year}/ ##########")
            for path, name, parser in MENUS:
                set_period(session, pid, cookies)  # re-assert period before every fetch
                page = fetch(session, path, cookies, year)
                if name == "skor_konvergensi":
                    base, combined = parser(page)
                    for suffix, key in [("parameter", "parameter_penilaian"),
                                        ("pembinaan", "pembinaan_pengawasan"),
                                        ("aksi", "komponen_aksi")]:
                        recs = combined[key]
                        if recs:  # skip tables absent in this period (2025 has no parameter table)
                            write_csv(out_dir / f"{base}_{suffix}.csv", list(recs[0].keys()), recs)
                    write_json(out_dir / f"{base}.json", combined)
                    cnt = {k: len(v) for k, v in combined.items()}
                    print(f"  [Skor {year}] {cnt}  (periode={period_of(page)})")
                    summary.append((year, name, cnt))
                else:
                    base, cols, recs = parser(page)
                    write_csv(out_dir / f"{base}.csv", cols, recs)
                    write_json(out_dir / f"{base}.json", recs)
                    print(f"  [{name} {year}] {len(recs)} rows  (periode={period_of(page)})")
                    summary.append((year, name, len(recs)))
    print("\n=== DONE ===")
    for year, name, cnt in summary:
        print(f"  {year} {name}: {cnt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
