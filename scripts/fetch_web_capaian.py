"""
Tarik data LIVE menu 'Capaian Layanan' (Bina Bangda /master1) untuk periode
2025 & 2026, lalu simpan ke JSON + CSV. Dijalankan dengan .venv python
(memerlukan scrapling; TIDAK memerlukan pandas).

Output:
  data/verifikasi/web_capaian_2025.json / .csv
  data/verifikasi/web_capaian_2026.json / .csv

Run:  .venv/Scripts/python.exe scripts/fetch_web_capaian.py
"""
import re
import csv
import json
from pathlib import Path

from scrapling.fetchers import FetcherSession

ROOT = Path(__file__).resolve().parent.parent
COOKIE = ROOT / ".session_cookie"
BASE = "https://konvergensi.bangda.kemendagri.go.id/emonev"
VDIR = ROOT / "data" / "verifikasi"
PERIODS = [("7", "2025"), ("8", "2026")]


def clean(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


def num(s):
    s = clean(s)
    if s == "":
        return None
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return s


def main():
    VDIR.mkdir(parents=True, exist_ok=True)
    cookies = {"ci_session": COOKIE.read_text(encoding="utf-8").strip()}
    with FetcherSession(impersonate="chrome", stealthy_headers=True, timeout=90) as s:
        for pid, yr in PERIODS:
            s.get(f"{BASE}/setperiode/{pid}", cookies=cookies, follow_redirects=True)
            p = s.get(f"{BASE}/master1", cookies=cookies, follow_redirects=True)
            if p.status != 200:
                raise RuntimeError(f"{yr}: status {p.status}")
            per = re.search(r"Periode\s*(\d{4})", p.html_content or "")
            per = per.group(1) if per else None
            if per != yr:
                raise RuntimeError(f"{yr}: halaman menunjukkan periode {per} (sesi mungkin kedaluwarsa)")
            t = p.css("#table-2")[0]
            heads = [clean(h.text) for h in t.css("thead th")]
            ind_col = {int(re.match(r"^(\d{2})", h).group(1)): i
                       for i, h in enumerate(heads) if re.match(r"^(\d{2})", h)}
            rows = []
            for tr in t.css("tbody tr"):
                td = tr.css("td")
                if len(td) < 35:
                    continue
                c = [clean(x.text) for x in td]
                rec = {"kec": c[1], "desa": c[5]}
                for k, ci in ind_col.items():
                    rec[f"V{k}"] = num(c[ci])
                rows.append(rec)
            with (VDIR / f"web_capaian_{yr}.json").open("w", encoding="utf-8") as f:
                json.dump(rows, f, ensure_ascii=False, indent=1)
            with (VDIR / f"web_capaian_{yr}.csv").open("w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow(["kecamatan", "desa"] + [f"Ind{k}" for k in range(1, 32)])
                for r in rows:
                    w.writerow([r["kec"], r["desa"]] + [r[f"V{k}"] for k in range(1, 32)])
            print(f"[live] {yr}: {len(rows)} desa, periode={per} -> data/verifikasi/web_capaian_{yr}.json")


if __name__ == "__main__":
    main()
