"""Perhitungan MABAC — sama persis dengan Notebook 03.

Kriteria (semua Benefit):
  C1 Indeks Ketersediaan, C2 Indeks Keterjangkauan, C3 Indeks Pemanfaatan.

Langkah:
  1. Normalisasi benefit:  n = (x - min) / (max - min)
  2. Matriks terbobot:     v = w * (n + 1)
  3. Border Approximation Area: g = (prod v)^(1/m)  (rata-rata geometrik per kriteria)
  4. Jarak:                q = v - g
  5. Skor akhir:           S = sum(q) per alternatif
"""
import numpy as np
import pandas as pd

CRITERIA = ["Indeks Ketersediaan", "Indeks Keterjangkauan", "Indeks Pemanfaatan"]
EQUAL_WEIGHTS = [0.3333, 0.3333, 0.3334]

SCENARIOS = {
    "A-seimbang": [0.333, 0.333, 0.334],
    "B-ketersediaan": [0.5, 0.25, 0.25],
    "C-keterjangkauan": [0.25, 0.5, 0.25],
    "D-pemanfaatan": [0.25, 0.25, 0.5],
}


def compute_mabac(data: pd.DataFrame, weights) -> pd.DataFrame:
    """Hitung MABAC untuk satu tahun. Mengembalikan DataFrame + kolom NILAI_MABAC dan RANKING_MABAC."""
    weights = np.asarray(weights, dtype=float)
    if not np.isclose(weights.sum(), 1.0):
        raise ValueError("Total bobot harus 1.")
    if len(weights) != 3:
        raise ValueError("Harus ada 3 bobot (C1, C2, C3).")
    X = data[CRITERIA].to_numpy(float)
    minimum, maximum = X.min(axis=0), X.max(axis=0)
    denom = maximum - minimum
    if np.any(denom == 0):
        raise ValueError("Ada kriteria yang nilainya konstan.")
    N = (X - minimum) / denom
    V = weights * (N + 1)
    G = np.prod(V, axis=0) ** (1 / len(V))
    Q = V - G
    out = data.copy()
    out["NILAI_MABAC"] = Q.sum(axis=1)
    out["RANKING_MABAC"] = out["NILAI_MABAC"].rank(method="min", ascending=False).astype(int)
    return out.sort_values("RANKING_MABAC"), G


def compare_with_official(hasil: pd.DataFrame) -> dict:
    """Bandingkan ranking MABAC dengan ranking resmi Bapanas."""
    from scipy.stats import kendalltau, spearmanr

    rho, p_rho = spearmanr(hasil["NILAI_MABAC"], -hasil["PERINGKAT KAB/KOTA"])
    tau, p_tau = kendalltau(hasil["RANKING_MABAC"], hasil["PERINGKAT KAB/KOTA"])
    top_m = set(hasil.head(10)["Nama Kabupaten"])
    top_o = set(hasil.nsmallest(10, "PERINGKAT KAB/KOTA")["Nama Kabupaten"])
    bot_m = set(hasil.tail(10)["Nama Kabupaten"])
    bot_o = set(hasil.nlargest(10, "PERINGKAT KAB/KOTA")["Nama Kabupaten"])
    return {
        "spearman": round(float(rho), 4),
        "spearman_p": float(p_rho),
        "kendall_tau": round(float(tau), 4),
        "kendall_p": float(p_tau),
        "corr_ikp_mabac": round(float(np.corrcoef(hasil["IKP"], hasil["NILAI_MABAC"])[0, 1]), 4),
        "top10_overlap": len(top_m & top_o),
        "bottom10_overlap": len(bot_m & bot_o),
    }


def sensitivity(data: pd.DataFrame) -> dict:
    """Jalankan ulang MABAC untuk skenario A–D, laporkan pergeseran ranking vs A."""
    base = None
    out = {}
    for name, w in SCENARIOS.items():
        hasil, _ = compute_mabac(data, w)
        ranks = hasil.set_index(["Kode Prov", "Nama Kabupaten"])["RANKING_MABAC"]
        if base is None:
            base = ranks
            out[name] = {"mean_abs_shift": 0.0, "max_shift": 0, "top10_overlap": 10}
        else:
            shift = (ranks - base).abs()
            top_base = set(base.nsmallest(10).index.get_level_values("Nama Kabupaten"))
            top_now = set(ranks.nsmallest(10).index.get_level_values("Nama Kabupaten"))
            out[name] = {
                "mean_abs_shift": round(float(shift.mean()), 2),
                "max_shift": int(shift.max()),
                "top10_overlap": len(top_base & top_now),
            }
    return out
