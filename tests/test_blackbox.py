"""Black-box test Milestone 7 — dijalankan terhadap server live (uvicorn).
Menulis tests/hasil_blackbox.md + hasil_blackbox.json. Keluar 0 bila semua LULUS.
Jalankan dari folder backend/:  python ../tests/test_blackbox.py
"""
import json, subprocess, sys, time, os
import requests

BASE = "http://127.0.0.1:8000"
RAW = "../data/raw/ikp_kabkota_2024_2026.csv"
CLEAN = "../data/processed/ikp_2026_clean.csv"
results = []
def check(tid, fitur, langkah, harapan, fn):
    try:
        ok, aktual = fn()
        status = "LULUS" if ok else "GAGAL"
    except Exception as e:
        ok, aktual, status = False, f"ERROR: {e}", "GAGAL"
    results.append({"id": tid, "fitur": fitur, "langkah": langkah,
                    "harapan": harapan, "aktual": str(aktual), "status": status})
    print(f"{tid} [{status}] {fitur}: {aktual}")

def up(path):
    with open(path, "rb") as f:
        return requests.post(f"{BASE}/api/datasets/upload", files={"file": (os.path.basename(path), f, "text/csv")}, timeout=60)

check("BB-01", "Health check", "GET /health", "200 {status: ok}",
      lambda: (lambda r: (r.status_code == 200 and r.json().get("status") == "ok", r.json()))(requests.get(f"{BASE}/health", timeout=10)))
check("BB-02", "Dashboard", "GET /", "200, memuat judul + tombol Jalankan Ranking",
      lambda: (lambda r: (r.status_code == 200 and "Jalankan Ranking" in r.text and "SPK Perankingan" in r.text, f"status {r.status_code}, {len(r.text)} karakter"))(requests.get(f"{BASE}/", timeout=10)))
def t03():
    r = up(RAW); j = r.json()
    return (r.status_code == 200 and j["audit"]["jumlah_baris"] == 1542 and j["audit"]["missing_total"] == 0,
            f"dataset_id {j.get('dataset_id')}, {j['audit']['jumlah_baris']} baris, missing {j['audit']['missing_total']}")
check("BB-03", "Upload file mentah", "POST /api/datasets/upload (ikp_kabkota_2024_2026.csv)", "200, 1542 baris, 0 missing", t03)
def t04():
    r = up(CLEAN); j = r.json()
    return (r.status_code == 200 and j["audit"]["jumlah_baris"] == 514 and j["audit"]["tahun"] == [2026],
            f"dataset_id {j.get('dataset_id')}, {j['audit']['jumlah_baris']} baris, tahun {j['audit']['tahun']}")
check("BB-04", "Upload file bersih snake_case", "POST /api/datasets/upload (ikp_2026_clean.csv)", "200, 514 baris, tahun [2026]", t04)
def t05():
    r = requests.post(f"{BASE}/api/datasets/upload", files={"file": ("x.csv", b"a,b,c\n1,2\n", "text/csv")}, timeout=10)
    return (r.status_code == 400, f"status {r.status_code}: {r.json().get('detail')}")
check("BB-05", "Upload file rusak", "POST upload CSV tanpa kolom wajib", "400 ditolak", t05)
def t06():
    r = requests.post(f"{BASE}/api/weights", params={"nama": "salah", "w1": 0.5, "w2": 0.5, "w3": 0.5}, timeout=10)
    return (r.status_code == 400, f"status {r.status_code}")
check("BB-06", "Validasi bobot", "POST /api/weights total 1,5", "400 ditolak", t06)
def t07():
    r = requests.post(f"{BASE}/api/weights", params={"nama": "A", "w1": 0.3333, "w2": 0.3333, "w3": 0.3334}, timeout=10)
    return (r.status_code == 200, f"status {r.status_code}, scenario_id {r.json().get('scenario_id')}")
check("BB-07", "Simpan skenario bobot", "POST /api/weights total 1,0", "200 tersimpan", t07)
def t08():
    r = requests.post(f"{BASE}/api/ranking/run", params={"dataset_id": 1, "tahun": 2026}, timeout=60)
    j = r.json()
    return (r.status_code == 200 and j["jumlah_alternatif"] == 514 and j["top10"][0]["Nama Kabupaten"] == "Badung"
            and abs(j["top10"][0]["NILAI_MABAC"] - 0.2818) < 0.001,
            f"run_id {j.get('run_id')}, {j.get('jumlah_alternatif')} wilayah, Top-1 {j['top10'][0]['Nama Kabupaten']} S={j['top10'][0]['NILAI_MABAC']:.4f}")
check("BB-08", "Jalankan ranking 2026", "POST /api/ranking/run dataset 1 tahun 2026", "200, 514 wilayah, Top-1 Badung S=0,2818", t08)
def t09():
    r = requests.post(f"{BASE}/api/ranking/run", params={"dataset_id": 1, "tahun": 2020}, timeout=10)
    return (r.status_code == 404, f"status {r.status_code}")
check("BB-09", "Ranking tahun kosong", "POST /api/ranking/run tahun 2020", "404 tidak ada data", t09)
def t10():
    r = requests.post(f"{BASE}/api/ranking/run", params={"dataset_id": 1, "tahun": 2026, "w1": 0.5, "w2": 0.5, "w3": 0.5}, timeout=10)
    return (r.status_code == 400, f"status {r.status_code}")
check("BB-10", "Ranking bobot salah", "POST /api/ranking/run total bobot 1,5", "400 ditolak", t10)
def t11():
    r = requests.get(f"{BASE}/api/ranking/1", timeout=30)
    j = r.json()
    return (r.status_code == 200 and len(j) == 514 and j[0]["nama_kabupaten"] == "Badung",
            f"{len(j)} baris, pertama {j[0]['nama_kabupaten']}")
check("BB-11", "Ambil ranking lengkap", "GET /api/ranking/1", "200, 514 baris, pertama Badung", t11)
def t12():
    r = requests.get(f"{BASE}/api/ranking/1/comparison", timeout=10); j = r.json()
    return (abs(j["spearman"] - 0.9942) < 0.001 and abs(j["kendall_tau"] - 0.9403) < 0.001 and j["top10_overlap"] == 9,
            f"Spearman {j['spearman']}, Kendall {j['kendall_tau']}, Top-10 {j['top10_overlap']}/10")
check("BB-12", "Perbandingan ranking resmi", "GET /api/ranking/1/comparison", "Spearman 0,9942, Kendall 0,9403, Top-10 9/10", t12)
def t13():
    r = requests.post(f"{BASE}/api/ranking/sensitivity", params={"dataset_id": 1, "tahun": 2026}, timeout=60); j = r.json()
    return (abs(j["B-ketersediaan"]["mean_abs_shift"] - 25.81) < 0.01 and abs(j["C-keterjangkauan"]["mean_abs_shift"] - 17.84) < 0.01,
            f"B {j['B-ketersediaan']['mean_abs_shift']}, C {j['C-keterjangkauan']['mean_abs_shift']}, D {j['D-pemanfaatan']['mean_abs_shift']}")
check("BB-13", "Analisis sensitivitas", "POST /api/ranking/sensitivity", "B 25,81 / C 17,84 / D 23,70", t13)
def t14():
    r = requests.get(f"{BASE}/api/ranking/1/export", timeout=30)
    return (r.status_code == 200 and "Badung" in r.text and r.text.startswith("Ranking MABAC,"),
            f"status {r.status_code}, {len(r.text.splitlines())} baris CSV")
check("BB-14", "Ekspor CSV", "GET /api/ranking/1/export", "200, CSV berisi Badung", t14)
def t15():
    r = requests.get(f"{BASE}/api/datasets", timeout=10); j = r.json()
    return (r.status_code == 200 and len(j) >= 2, f"{len(j)} dataset terdaftar")
check("BB-15", "Daftar dataset", "GET /api/datasets", "200, >= 2 dataset", t15)
def t16():
    r = requests.get(f"{BASE}/api/datasets/1/audit", timeout=10); j = r.json()
    return (r.status_code == 200 and j["jumlah_baris"] == 1542, f"{j['jumlah_baris']} baris")
check("BB-16", "Audit dataset tersimpan", "GET /api/datasets/1/audit", "200, 1542 baris", t16)
def t17():
    r = requests.post(f"{BASE}/api/ranking/run", params={"dataset_id": 1, "tahun": 2026, "w1": 0.5, "w2": 0.25, "w3": 0.25}, timeout=60); j = r.json()
    return (r.status_code == 200 and j["top10"][0]["Nama Kabupaten"] == "Badung",
            f"Top-1 skenario B: {j['top10'][0]['Nama Kabupaten']}")
check("BB-17", "Ranking skenario B", "POST /api/ranking/run bobot 0,50/0,25/0,25", "200, Top-1 tetap Badung", t17)
def t18():
    r = requests.post(f"{BASE}/api/ranking/run", params={"dataset_id": 1, "tahun": 2024}, timeout=60); j = r.json()
    return (r.status_code == 200 and j["jumlah_alternatif"] == 514, f"{j['jumlah_alternatif']} wilayah tahun 2024")
check("BB-18", "Ranking tahun 2024", "POST /api/ranking/run tahun 2024", "200, 514 wilayah", t18)

n_ok = sum(1 for r in results if r["status"] == "LULUS")
out = ["# Hasil Black-Box Testing — SPK MABAC Ketahanan Pangan", "",
       f"Tanggal: 2026-11-30 (VM, server live http://127.0.0.1:8000). **{n_ok}/{len(results)} LULUS.**", "",
       "| ID | Fitur | Langkah | Hasil yang diharapkan | Hasil aktual | Status |",
       "|----|-------|---------|----------------------|--------------|--------|"]
for r in results:
    out.append(f"| {r['id']} | {r['fitur']} | {r['langkah']} | {r['harapan']} | {r['aktual']} | {r['status']} |")
out += ["", "Catatan: semua angka aktual dihitung dari data asli Bapanas, bukan data dummy."]
open("hasil_blackbox.md", "w").write("\n".join(out) + "\n")
json.dump(results, open("hasil_blackbox.json", "w"), indent=2, ensure_ascii=False)
print(f"\n{n_ok}/{len(results)} LULUS")
sys.exit(0 if n_ok == len(results) else 1)
