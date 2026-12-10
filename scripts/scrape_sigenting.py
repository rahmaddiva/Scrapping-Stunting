#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper data SIGENTING - Kabupaten Tanah Laut (regency_id=343)
Sumber: dashboard admin/regency (API backend BKKBN UAT).

Mengambil:
  1) data sasaran individual (targets) seluruh kabupaten -> CSV + JSON
  2) ringkasan dashboard kabupaten (regency)         -> JSON
  3) ringkasan per kecamatan (comparison district)   -> CSV
  4) ringkasan per desa (comparison village)         -> CSV

Autentikasi: Bearer token dari localStorage 'authToken' (diambil dr tab browser).
"""
import json, time, csv, sys, urllib.request, urllib.error, os

TOKEN = os.environ.get("SIGENTING_TOKEN", "").strip()
BASE = "https://sigenting-git-be-sigenting.apps.ocp-uat.bkkbn.go.id"
REGENCY_ID = 343
OUTDIR = "data/sigenting"
os.makedirs(OUTDIR, exist_ok=True)

if not TOKEN:
    sys.exit("SIGENTING_TOKEN belum diset")

def api(path):
    url = BASE + path
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + TOKEN,
        "Accept": "application/json",
    })
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if attempt == 4:
                raise
            time.sleep(1.5 * (attempt + 1))

def liststr(x):
    if x is None:
        return ""
    if isinstance(x, (list, tuple)):
        out = []
        for i in x:
            if isinstance(i, dict):
                out.append(str(i.get("name", i.get("nama", i))))
            else:
                out.append(str(i))
        return "; ".join(out)
    return str(x)

# ---------- 1) TARGETS (data sasaran individual) ----------
PER = 500
first = api(f"/api/targets?regency_id={REGENCY_ID}&page=1&per_page={PER}")
meta = first["data"]
total = meta["total"]
last_page = meta["last_page"]
all_rows = list(meta["data"])
print(f"[targets] page 1/{last_page} rows={len(meta['data'])} total={total}")

for p in range(2, last_page + 1):
    d = api(f"/api/targets?regency_id={REGENCY_ID}&page={p}&per_page={PER}")["data"]
    all_rows.extend(d["data"])
    print(f"[targets] page {p}/{last_page} rows={len(d['data'])} (accum={len(all_rows)})")
    time.sleep(0.2)

# simpan JSON mentah
with open(os.path.join(OUTDIR, "targets_raw.json"), "w", encoding="utf-8") as f:
    json.dump(all_rows, f, ensure_ascii=False)

# flatten ke kolom utama
def flatten(r):
    v = r.get("village") or {}
    dist = v.get("district") or {}
    reg = dist.get("regency") or {}
    prov = reg.get("province") or {}
    needs = r.get("assistance_needs") or []
    needs_terbantu = []
    needs_belum = []
    for n in needs:
        piv = n.get("pivot") or {}
        dibantu = piv.get("is_dibantu")
        nm = n.get("name")
        if dibantu in (1, "1", True):
            needs_terbantu.append(nm)
        else:
            needs_belum.append(nm)
    return {
        "id": r.get("id"),
        "kode_keluarga": r.get("kode_keluarga"),
        "kepala_keluarga": r.get("kepala_keluarga"),
        "nama": r.get("nama"),
        "nik": r.get("nik"),
        "jenis_kelamin": r.get("jenis_kelamin"),
        "tanggal_lahir": (r.get("tanggal_lahir") or "")[:10],
        "status": r.get("status"),
        "status_individu": r.get("status_individu"),
        "usia_bulan": r.get("usia_bulan"),
        "usia_kehamilan_minggu": r.get("usia_kehamilan_minggu"),
        "alamat": r.get("alamat"),
        "rt": r.get("rt"),
        "rw": r.get("rw"),
        "provinsi": prov.get("nama_provinsi"),
        "kabupaten": reg.get("nama_kabupaten"),
        "kecamatan": dist.get("nama_kecamatan"),
        "kode_kecamatan": dist.get("kode_kecamatan"),
        "desa": v.get("nama_desa"),
        "kode_desa": v.get("kode_desa"),
        "tanggal_registrasi": (r.get("tanggal_registrasi") or "")[:10],
        "is_edukasi_diberikan": r.get("is_edukasi_diberikan"),
        "materi_edukasi": liststr(r.get("materi_edukasi")),
        "nama_pemberi_edukasi": r.get("nama_pemberi_edukasi"),
        "jabatan_pemberi_edukasi": r.get("jabatan_pemberi_edukasi"),
        "identifikasi_bantuan_pg": liststr(r.get("identifikasi_bantuan_pg")),
        "sudah_dibantu": r.get("sudah_dibantu"),
        "nominal": r.get("nominal"),
        "nama_mitra": r.get("nama_mitra"),
        "kebutuhan_terbantu": liststr(needs_terbantu),
        "kebutuhan_belum_terbantu": liststr(needs_belum),
        "jumlah_kebutuhan": len(needs),
        "jml_riwayat_bantuan": len(r.get("assistance_histories") or []),
        "jml_measurement": len(r.get("child_measurements") or []),
        "user_id": r.get("user_id"),
        "village_id": r.get("village_id"),
        "district_id": r.get("district_id"),
        "created_at": r.get("created_at"),
        "updated_at": r.get("updated_at"),
    }

flat = [flatten(r) for r in all_rows]
cols = list(flat[0].keys())
targets_csv = os.path.join(OUTDIR, "targets_tanah_laut.csv")
with open(targets_csv, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for row in flat:
        w.writerow(row)
print(f"[targets] saved {len(flat)} rows -> {targets_csv}")

# ---------- 2) RINGKASAN DASHBOARD KABUPATEN ----------
regency = api(f"/api/dashboard/regency?regency_id={REGENCY_ID}")
with open(os.path.join(OUTDIR, "dashboard_regency.json"), "w", encoding="utf-8") as f:
    json.dump(regency, f, ensure_ascii=False, indent=2)
print("[regency] saved dashboard_regency.json")

# ---------- 3) RINGKASAN PER KECAMATAN ----------
districts = api(f"/api/dashboard/comparison?level=district&limit=100&search=&regency_id={REGENCY_ID}")["data"]
with open(os.path.join(OUTDIR, "ringkasan_kecamatan.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["wilayah_id","nama_wilayah","total_sasaran","terbantu","belum_terbantu","persentase_capaian",
                "bantuan_nutrisi_total","bantuan_nutrisi_terbantu","bantuan_jamban_total","bantuan_jamban_terbantu",
                "bantuan_air_total","bantuan_air_terbantu","rutilahu_total","rutilahu_terbantu",
                "edukasi_total","edukasi_terbantu","pelatihan_ekonomi_total","pelatihan_ekonomi_terbantu"])
    for d in districts:
        bd = {b["name"]: b for b in d.get("breakdown", [])}
        def bt(name, key):
            b = bd.get(name, {})
            return b.get(key, "")
        w.writerow([d.get("wilayah_id"), d.get("nama_wilayah"), d.get("total_targets"),
                    d.get("targets_terbantu"), d.get("targets_belum_terbantu"), d.get("persentase_capaian"),
                    bt("Bantuan Nutrisi","total"), bt("Bantuan Nutrisi","terbantu"),
                    bt("Bantuan Jamban Sehat","total"), bt("Bantuan Jamban Sehat","terbantu"),
                    bt("Bantuan Air Bersih","total"), bt("Bantuan Air Bersih","terbantu"),
                    bt("Bantuan Rumah Layak Huni","total"), bt("Bantuan Rumah Layak Huni","terbantu"),
                    bt("Edukasi","total"), bt("Edukasi","terbantu"),
                    bt("Bantuan Pelatihan Pemberdayaan Ekonomi","total"), bt("Bantuan Pelatihan Pemberdayaan Ekonomi","terbantu")])
print(f"[kecamatan] saved {len(districts)} rows -> ringkasan_kecamatan.csv")

# ---------- 4) RINGKASAN PER DESA ----------
villages = api(f"/api/dashboard/comparison?level=village&limit=1000&search=&regency_id={REGENCY_ID}")["data"]
with open(os.path.join(OUTDIR, "ringkasan_desa.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["village_id","nama_wilayah","total_sasaran","terbantu","belum_terbantu","persentase_capaian"])
    for d in villages:
        w.writerow([d.get("village_id"), d.get("nama_wilayah"), d.get("total_targets"),
                    d.get("targets_terbantu"), d.get("targets_belum_terbantu"), d.get("persentase_capaian")])
print(f"[desa] saved {len(villages)} rows -> ringkasan_desa.csv")

print("DONE")
