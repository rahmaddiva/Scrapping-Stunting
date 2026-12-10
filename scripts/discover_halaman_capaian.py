"""
Uji asal-usul berkas Excel: bandingkan struktur & nilai tabel dari beberapa
halaman menu eMonev dengan berkas 'Data Capaian Layanan - Bina Bangda(1).xlsx'.
Tujuan: memastikan halaman & periode mana yang paling cocok (agar tidak salah
cap bahwa Excel tidak sesuai data asli padahal mungkin berasal dari page lain).

Output: data/verifikasi/discovery_halaman.json
Dijalankan dengan .venv python (perlu scrapling).
"""
import re, json
from pathlib import Path
from scrapling.fetchers import FetcherSession

ROOT = Path(__file__).resolve().parent.parent
COOKIE = ROOT / ".session_cookie"
BASE = "https://konvergensi.bangda.kemendagri.go.id/emonev"
VDIR = ROOT / "data" / "verifikasi"

CANDIDATES = ["master1", "master2", "pendukung", "pendukung2/1", "pendukung2/0",
              "sasaran", "sasaran2/1", "monrkpd", "pantauaksi", "monitoringkecamatan"]
PERIODS = [("7", "2025"), ("8", "2026")]

def clean(s): return re.sub(r"\s+", " ", (s or "")).strip()

def main():
    VDIR.mkdir(parents=True, exist_ok=True)
    cookies = {"ci_session": COOKIE.read_text(encoding="utf-8").strip()}
    out = []
    with FetcherSession(impersonate="chrome", stealthy_headers=True, timeout=90) as s:
        for pid, yr in PERIODS:
            s.get(f"{BASE}/setperiode/{pid}", cookies=cookies, follow_redirects=True)
            for path in CANDIDATES:
                try:
                    p = s.get(f"{BASE}/{path}", cookies=cookies, follow_redirects=True)
                except Exception as e:
                    out.append({"year": yr, "path": path, "error": str(e)}); continue
                txt = p.html_content or ""
                per = re.search(r"Periode\s*(\d{4})", txt)
                per = per.group(1) if per else None
                title = ""
                mt = re.search(r"<title>(.*?)</title>", txt, re.S)
                if mt: title = clean(mt.group(1))
                tables = p.css("table")
                info = {"year": yr, "path": path, "status": p.status, "periode": per,
                        "title": title[:80], "n_tables": len(tables), "tables": []}
                for t in tables:
                    heads = [clean(h.text) for h in t.css("thead th")]
                    nrows = len(t.css("tbody tr"))
                    # does first indicator col start with '01Persentase'?
                    first_ind = next((h[:20] for h in heads if re.match(r"^01Persentase", h)), None)
                    has_balita_stunt = any("Jumlah Balita Stunting" in h for h in heads)
                    info["tables"].append({"ncols": len(heads), "nrows": nrows,
                                           "first_indicator": first_ind,
                                           "has_JumlahBalitaStunting": has_balita_stunt,
                                           "heads_head": [h[:28] for h in heads[:8]]})
                out.append(info)
                print(f"{yr} /{path}: status={p.status} periode={per} tables={len(tables)} "
                      f"{[ (t['ncols'],t['nrows'],t['has_JumlahBalitaStunting']) for t in info['tables'] ]}")
    (VDIR / "discovery_halaman.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Wrote", VDIR / "discovery_halaman.json")

if __name__ == "__main__":
    main()
