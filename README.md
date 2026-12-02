# SPK Perankingan Ketahanan Pangan — MABAC

**Judul:** Implementasi Metode MABAC untuk Sistem Pendukung Keputusan
Perankingan Ketahanan Pangan Kabupaten/Kota di Indonesia Berbasis Web.

**Sumber data:** Open Data Badan Pangan Nasional (Bapanas) — IKP Tingkat
Kabupaten/Kota Tahun 2024–2026.

## Struktur folder

```
ikp-mabac/
  README.md
  data/
    raw/
      ikp_kabkota_2024_2026.csv        # file mentah Bapanas (1.542 baris, 13 kolom)
    processed/
      ikp_2026_clean.csv               # data bersih 2026 (514 baris, 14 kolom)
      hasil_ranking_mabac_2026.csv     # hasil ranking MABAC 2026
      sensitivitas_bobot_2026.csv      # ranking skenario bobot A-D
  notebooks/
    01_audit_dataset.ipynb             # Milestone 1 — audit dataset
    02_preprocessing.ipynb             # Milestone 2 — preprocessing 2026
    03_perhitungan_mabac.ipynb         # Milestone 3 — perhitungan MABAC
    04_evaluasi_hasil.ipynb            # Milestone 4 — evaluasi + sensitivitas
  backend/
    app/                               # FastAPI (mabac.py, main.py, models.py, ...)
    app/static/index.html              # Milestone 6 — frontend dashboard
    requirements.txt
    test_backend.py
    README.md
```

## Cara menjalankan notebook

Jalankan berurutan dari folder `notebooks/` (Jupyter). Semua notebook memakai
path relatif `../data/...`, jadi tidak perlu mengubah apa pun.

## Cara menjalankan web (Milestone 5 + 6)

```bat
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Buka http://127.0.0.1:8000 (dashboard) atau http://127.0.0.1:8000/docs
(Swagger UI). Database default SQLite (`spk.db`, dibuat otomatis); untuk MySQL
isi `DATABASE_URL` di `.env` (lihat `backend/.env.example`).

## Hasil utama (2026, bobot sama rata)

- 514 wilayah, 38 provinsi; 0 missing; 0 baris di-drop.
- Outlier IQR (dilaporkan, tidak dihapus): C1 9, C2 39, C3 20 wilayah.
- Top-1: **Badung** (S = 0,2818); Top-10: Badung, Tabalong, Tapin, Sleman, ...
- vs ranking resmi: Spearman **0,9942**, Kendall **0,9403**, Top-10 sama 9/10.
- Sensitivitas (rata-rata geser rank vs skenario A): B 25,81 / C 17,84 / D 23,70.

## Catatan jujur

- Identitas wilayah = Kode Prov + Nama Kabupaten + Tahun. Kode Kab/Kota
  **tidak** dipakai sebagai identitas: 29 baris berkode placeholder `2`.
- IKP resmi ≈ 0,335·C1 + 0,33·C2 + 0,335·C3 — jadi MABAC bobot sama hampir
  menduplikasi ranking resmi. Kontribusi penelitian ini: sistem perankingan
  alternatif yang transparan dan dapat dihitung ulang + analisis sensitivitas
  bobot. Tulis ini di Bab IV, jangan klaim MABAC menemukan ranking baru.
- Tahun eksperimen utama 2026; jangan campur tahun dalam satu ranking.
"# sie_spk_ketahanan_pangan" 
