"""Tes end-to-end backend dengan data asli Bapanas 2026 (bukan data dummy).

Jalankan dari folder backend/:  python test_backend.py
Menghapus spk_test.db setiap run supaya hasilnya bersih.
"""
import os

os.environ["DATABASE_URL"] = "sqlite:///./spk_test.db"
if os.path.exists("spk_test.db"):
    os.remove("spk_test.db")

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# 1. health
r = client.get("/health")
assert r.status_code == 200, r.text
print("health:", r.json())

# 2. upload dataset asli
with open("../data/raw/ikp_kabkota_2024_2026.csv", "rb") as f:
    r = client.post("/api/datasets/upload", files={"file": ("ikp.csv", f, "text/csv")})
assert r.status_code == 200, r.text
up = r.json()
print("upload audit:", up["audit"])
assert up["audit"]["jumlah_baris"] == 1542
assert up["audit"]["missing_total"] == 0
assert up["audit"]["duplikat_kode_kab_tahun"] == 26
ds_id = up["dataset_id"]

# 3. bobot salah harus ditolak
r = client.post("/api/weights", params={"nama": "salah", "w1": 0.5, "w2": 0.5, "w3": 0.5})
assert r.status_code == 400
print("bobot salah ditolak OK")

# 4. ranking 2026 bobot sama rata
r = client.post("/api/ranking/run", params={"dataset_id": ds_id, "tahun": 2026})
assert r.status_code == 200, r.text
run = r.json()
print("comparison:", run["comparison"])
assert run["jumlah_alternatif"] == 514
assert run["top10"][0]["Nama Kabupaten"] == "Badung"
assert abs(run["top10"][0]["NILAI_MABAC"] - 0.2818) < 0.001
assert abs(run["comparison"]["spearman"] - 0.9942) < 0.001
assert abs(run["comparison"]["kendall_tau"] - 0.9403) < 0.001
assert run["comparison"]["top10_overlap"] == 9
run_id = run["run_id"]

# 5. ambil ranking lengkap + export
r = client.get(f"/api/ranking/{run_id}")
assert r.status_code == 200 and len(r.json()) == 514
r = client.get(f"/api/ranking/{run_id}/export")
assert r.status_code == 200 and "Badung" in r.text
print("ranking lengkap 514 baris + export CSV OK")

# 6. sensitivitas
r = client.post("/api/ranking/sensitivity", params={"dataset_id": ds_id, "tahun": 2026})
assert r.status_code == 200, r.text
print("sensitivitas:", r.json())
assert abs(r.json()["B-ketersediaan"]["mean_abs_shift"] - 25.81) < 0.01

# 7. upload file bersih snake_case dari Notebook 02 (harus diterima juga)
with open("../data/processed/ikp_2026_clean.csv", "rb") as f:
    r = client.post("/api/datasets/upload", files={"file": ("ikp_2026_clean.csv", f, "text/csv")})
assert r.status_code == 200, r.text
up2 = r.json()
print("upload clean snake_case audit:", up2["audit"])
assert up2["audit"]["jumlah_baris"] == 514
assert up2["audit"]["tahun"] == [2026]
ds2 = up2["dataset_id"]
r = client.post("/api/ranking/run", params={"dataset_id": ds2, "tahun": 2026})
assert r.status_code == 200, r.text
run2 = r.json()
assert run2["jumlah_alternatif"] == 514
assert run2["top10"][0]["Nama Kabupaten"] == "Badung"
assert abs(run2["comparison"]["spearman"] - 0.9942) < 0.001
print("upload file bersih snake_case + ranking OK")

print("\nSEMUA TES LULUS — backend MABAC cocok dengan Notebook 03/04.")
