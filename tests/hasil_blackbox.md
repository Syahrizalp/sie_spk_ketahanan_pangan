# Hasil Black-Box Testing — SPK MABAC Ketahanan Pangan

Tanggal: 2026-11-30 (VM, server live http://127.0.0.1:8000). **18/18 LULUS.**

| ID | Fitur | Langkah | Hasil yang diharapkan | Hasil aktual | Status |
|----|-------|---------|----------------------|--------------|--------|
| BB-01 | Health check | GET /health | 200 {status: ok} | {'status': 'ok'} | LULUS |
| BB-02 | Dashboard | GET / | 200, memuat judul + tombol Jalankan Ranking | status 200, 17728 karakter | LULUS |
| BB-03 | Upload file mentah | POST /api/datasets/upload (ikp_kabkota_2024_2026.csv) | 200, 1542 baris, 0 missing | dataset_id 1, 1542 baris, missing 0 | LULUS |
| BB-04 | Upload file bersih snake_case | POST /api/datasets/upload (ikp_2026_clean.csv) | 200, 514 baris, tahun [2026] | dataset_id 2, 514 baris, tahun [2026] | LULUS |
| BB-05 | Upload file rusak | POST upload CSV tanpa kolom wajib | 400 ditolak | status 400: Kolom wajib tidak ditemukan: ['Kode Prov', 'Nama Provinsi', 'Nama Kabupaten', 'Kode Kab/Kota', 'Tahun', 'Indeks Ketersediaan', 'Indeks Keterjangkauan', 'Indeks Pemanfaatan', 'IKP', 'PERINGKAT KAB/KOTA'] | LULUS |
| BB-06 | Validasi bobot | POST /api/weights total 1,5 | 400 ditolak | status 400 | LULUS |
| BB-07 | Simpan skenario bobot | POST /api/weights total 1,0 | 200 tersimpan | status 200, scenario_id 1 | LULUS |
| BB-08 | Jalankan ranking 2026 | POST /api/ranking/run dataset 1 tahun 2026 | 200, 514 wilayah, Top-1 Badung S=0,2818 | run_id 1, 514 wilayah, Top-1 Badung S=0.2818 | LULUS |
| BB-09 | Ranking tahun kosong | POST /api/ranking/run tahun 2020 | 404 tidak ada data | status 404 | LULUS |
| BB-10 | Ranking bobot salah | POST /api/ranking/run total bobot 1,5 | 400 ditolak | status 400 | LULUS |
| BB-11 | Ambil ranking lengkap | GET /api/ranking/1 | 200, 514 baris, pertama Badung | 514 baris, pertama Badung | LULUS |
| BB-12 | Perbandingan ranking resmi | GET /api/ranking/1/comparison | Spearman 0,9942, Kendall 0,9403, Top-10 9/10 | Spearman 0.9942, Kendall 0.9403, Top-10 9/10 | LULUS |
| BB-13 | Analisis sensitivitas | POST /api/ranking/sensitivity | B 25,81 / C 17,84 / D 23,70 | B 25.81, C 17.84, D 23.7 | LULUS |
| BB-14 | Ekspor CSV | GET /api/ranking/1/export | 200, CSV berisi Badung | status 200, 515 baris CSV | LULUS |
| BB-15 | Daftar dataset | GET /api/datasets | 200, >= 2 dataset | 2 dataset terdaftar | LULUS |
| BB-16 | Audit dataset tersimpan | GET /api/datasets/1/audit | 200, 1542 baris | 1542 baris | LULUS |
| BB-17 | Ranking skenario B | POST /api/ranking/run bobot 0,50/0,25/0,25 | 200, Top-1 tetap Badung | Top-1 skenario B: Badung | LULUS |
| BB-18 | Ranking tahun 2024 | POST /api/ranking/run tahun 2024 | 200, 514 wilayah | 514 wilayah tahun 2024 | LULUS |

Catatan: semua angka aktual dihitung dari data asli Bapanas, bukan data dummy.
