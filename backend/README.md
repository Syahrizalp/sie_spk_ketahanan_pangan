# Backend — SPK Perankingan Ketahanan Pangan (MABAC)

Milestone 5 dari rencana 7 milestone. Rumus MABAC di sini sama persis dengan
Notebook 03 (`app/mabac.py`), jadi angka web = angka notebook.

## Cara jalan (laptop Rizal)

```bat
cd spk-ketahanan-pangan\backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Buka http://127.0.0.1:8000 (dashboard) atau http://127.0.0.1:8000/docs (Swagger UI).

Alur di dashboard:
1. Upload file CSV/XLSX Bapanas (mis. `data/raw/ikp_kabkota_2024_2026.csv`) atau file bersih snake_case dari Notebook 02 (`data/processed/ikp_2026_clean.csv`) — keduanya diterima, endpoint mengaudit dan menyimpan ke database, lalu menampilkan `dataset_id`.
2. Jalankan MABAC (default tahun 2026, bobot 0,3333 / 0,3333 / 0,3334).
3. Lihat Top-10 + seluruh ranking, bandingkan dengan ranking resmi, ekspor CSV.

## Database

Default **SQLite** (`spk.db`, dibuat otomatis) supaya langsung jalan tanpa instal MySQL.
Untuk MySQL: isi `DATABASE_URL` di `.env` (lihat `.env.example`) dan `pip install pymysql`.
Tabel: `datasets`, `data_ikp`, `weight_scenarios`, `ranking_runs`, `ranking_results`.

## Milestone 6 — Frontend (dashboard)

`app/static/index.html` (Bootstrap 5 + Chart.js, tanpa build step, memanggil API di atas):
- Upload dataset (file mentah Bapanas **atau** file bersih snake_case Notebook 02) + audit ringkas.
- Slider bobot C1/C2/C3 dengan total yang harus 1,0000 + tombol preset skenario A–D.
- Kartu perbandingan Spearman / Kendall / Top-10 vs ranking resmi, grafik Top-10 (bar horizontal) dan histogram nilai MABAC.
- Tabel ranking lengkap 514 wilayah: cari nama, filter provinsi, pagination, klik baris untuk detail wilayah (C1/C2/C3, IKP, rank MABAC vs resmi).
- Analisis sensitivitas (grafik + tabel) dan tombol Ekspor CSV.

Dites 2026-11-30 di VM dengan server live: `/health` OK, dashboard termuat, upload mentah 1.542 baris + bersih 514 baris OK, ranking Top-1 Badung S=0,2818, Spearman 0,9942, sensitivitas B/C/D cocok Notebook 04, export CSV OK. Sintaks JavaScript dicek dengan `node --check`.

## Endpoint

| Method | Endpoint | Fungsi |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/health` | Cek hidup |
| POST | `/api/datasets/upload` | Upload CSV/XLSX + audit |
| GET | `/api/datasets` | Daftar dataset |
| GET | `/api/datasets/{id}/audit` | Hasil audit dataset |
| POST | `/api/weights?nama=&w1=&w2=&w3=` | Simpan skenario bobot (total harus 1) |
| POST | `/api/ranking/run?dataset_id=&tahun=2026&w1=&w2=&w3=` | Jalankan MABAC |
| GET | `/api/ranking/{run_id}` | Hasil ranking lengkap |
| GET | `/api/ranking/{run_id}/comparison` | Spearman / Kendall vs ranking resmi |
| POST | `/api/ranking/sensitivity?dataset_id=&tahun=2026` | Sensitivitas skenario A–D |
| GET | `/api/ranking/{run_id}/export` | Ekspor CSV |

## Catatan jujur (dari audit Notebook 01–04)

- Tahun eksperimen utama 2026; jangan campur tahun dalam satu ranking.
- Identitas wilayah = Kode Prov + Nama Kabupaten + Tahun. Kode Kab/Kota tidak dipakai
  sebagai identitas (29 baris berkode placeholder `2`).
- MABAC bobot sama hampir menduplikasi ranking resmi (Spearman 0,994 pada 2026)
  karena IKP resmi sendiri ≈ 0,335·C1 + 0,33·C2 + 0,335·C3. Endpoint `/comparison`
  melaporkan ini apa adanya. Analisis sensitivitas (rata-rata geser rank 17,8–25,8
  posisi saat bobot diubah) adalah bagian analisisnya — jangan disembunyikan di Bab IV.

## Tes yang sudah dijalankan (VM, 2026-11-30)

TestClient terhadap data asli 2026: upload 1.542 baris OK, ranking run OK —
Top-1 Badung (S = 0,2818), Spearman 0,9942, Kendall 0,9403, Top-10 sama 9/10.
Lihat `test_backend.py`.
