"""
Build per-kecamatan datasets from the live dashboard chart capture
(data/dashboard_charts.json) :

  - data/dashboard/prevalensi_per_kecamatan.csv
      kecamatan, kode, prevalensi_stunting
  - data/dashboard/indikator_per_kecamatan.csv   (long / tidy)
      kelompok_sasaran, indikator_no, indikator_nama, kecamatan, nilai
  - data/dashboard/dashboard_kecamatan.json      (structured)

Indicator names are parsed from each page's body text in DOM order and aligned
to the chart's local "Ind k" datasets by order.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "dashboard_charts.json"
OUTDIR = ROOT / "data" / "dashboard"


def parse_names(body):
    # take from first 'Indikator' to 'Sebaran Prevalensi' (map section)
    txt = body.replace("\n", " ")
    start = txt.find("Indikator")
    end = txt.find("Sebaran Prevalensi")
    seg = txt[start:end] if start >= 0 and end > start else txt[max(start, 0):]
    names = []
    for m in re.finditer(r"Indikator\s+(\d+)\s+(.*?)(?=Indikator\s+\d+|SASARAN|$)", seg):
        name = re.sub(r"[\d.,\s]+$", "", m.group(2)).strip()
        names.append((int(m.group(1)), name))
    return names


def num(v):
    try:
        return float(str(v).replace(",", "."))
    except Exception:
        return None


def main():
    data = json.load(open(SRC, encoding="utf-8"))
    OUTDIR.mkdir(parents=True, exist_ok=True)

    # ---- prevalence map ----
    prev = data.get("prevalence_map") or []
    with (OUTDIR / "prevalensi_per_kecamatan.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["kecamatan", "kode", "prevalensi_stunting"])
        for p in sorted(prev, key=lambda x: -(x.get("value") or 0)):
            w.writerow([p.get("name"), p.get("key"), p.get("value")])

    # ---- indicators (long) ----
    long_rows = []
    structured = {"prevalence_map": prev, "groups": {}}
    for gid, g in data["groups"].items():
        label = g.get("groupLabel") or f"Kelompok {gid}"
        labels = g["labels"]
        datasets = g["datasets"]
        # names may not align 1:1 if some indicators lack one; zip by order (skip Prevalensi)
        ind_datasets = [ds for ds in datasets if ds["label"] != "Prevalensi Stunting"]
        names = parse_names(g["bodyText"])
        ind_names = [n for _, n in names]
        structured["groups"][gid] = {"label": label, "indicators": [], "data": {}}
        for k, ds in enumerate(ind_datasets, 1):
            name = ind_names[k - 1] if k - 1 < len(ind_names) else f"(indikator {k})"
            structured["groups"][gid]["indicators"].append({"no": k, "nama": name})
            vals = ds["data"]
            for kec, val in zip(labels, vals):
                long_rows.append({
                    "kelompok_sasaran": label,
                    "indikator_no": k,
                    "indikator_nama": name,
                    "kecamatan": kec,
                    "nilai": val,
                })
        # structured data: kecamatan -> {ind_no: value}
        for idx, kec in enumerate(labels):
            structured["groups"][gid]["data"].setdefault(kec, {})
            for k, ds in enumerate(ind_datasets, 1):
                structured["groups"][gid]["data"][kec][f"Ind{k}"] = ds["data"][idx] if idx < len(ds["data"]) else None

    with (OUTDIR / "indikator_per_kecamatan.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["kelompok_sasaran", "indikator_no", "indikator_nama", "kecamatan", "nilai"])
        w.writeheader()
        w.writerows(long_rows)

    (OUTDIR / "dashboard_kecamatan.json").write_text(json.dumps(structured, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- combined per kecamatan: prevalence (map) + ALL indicators ----
    prev_by_name = {p["name"]: p for p in prev}
    kecs = []
    for g in structured["groups"].values():
        for k in g["data"]:
            if k not in kecs:
                kecs.append(k)
    order = sorted([k for k in kecs if k != "KABUPATEN"],
                   key=lambda k: -(prev_by_name.get(k, {}).get("value") or 0))
    if "KABUPATEN" in kecs:
        order.append("KABUPATEN")
    gid_sorted = sorted(structured["groups"].keys(), key=lambda x: int(x))

    def short(s):
        return "".join(ch for ch in s.lower() if ch.isalnum())

    cols = ["kecamatan", "kode", "prevalensi_stunting"]
    for gid in gid_sorted:
        g = structured["groups"][gid]
        for it in g["indicators"]:
            cols.append(f"{short(g['label'])}_I{it['no']}")
    with (OUTDIR / "kecamatan_gabungan.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for kec in order:
            p = prev_by_name.get(kec, {})
            row = [kec, p.get("key", ""), p.get("value", "")]
            for gid in gid_sorted:
                g = structured["groups"][gid]
                for it in g["indicators"]:
                    row.append(g["data"].get(kec, {}).get(f"Ind{it['no']}", ""))
            w.writerow(row)

    # ---- summary ----
    print("== PREVALENSI STUNTING per KECAMATAN (map chart) ==")
    for p in sorted(prev, key=lambda x: -(x.get("value") or 0)):
        print(f"  {p.get('name'):<16} {p.get('key')}  {p.get('value')}")
    print()
    for gid, g in data["groups"].items():
        ind = [ds['label'] for ds in g['datasets'] if ds['label'] != 'Prevalensi Stunting']
        names = parse_names(g["bodyText"])
        print(f"== {g.get('groupLabel')} : {len(ind)} indikator, {len(names)} nama terurai ==")
        for k, nm in enumerate(names[:len(ind)], 1):
            print(f"   Ind{k}: {nm[1][:90]}")
    print()
    print("Wrote:", OUTDIR / "prevalensi_per_kecamatan.csv")
    print("Wrote:", OUTDIR / "indikator_per_kecamatan.csv")
    print("Wrote:", OUTDIR / "dashboard_kecamatan.json")
    print("Wrote:", OUTDIR / "kecamatan_gabungan.csv")


if __name__ == "__main__":
    main()
