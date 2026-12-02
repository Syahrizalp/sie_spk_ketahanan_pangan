"""Backend FastAPI — SPK Perankingan Ketahanan Pangan (MABAC).

Jalankan dari folder backend/:
    pip install -r requirements.txt
    uvicorn app.main:app --reload
    Buka http://127.0.0.1:8000  (dashboard)  atau  /docs  (Swagger UI)

Catatan jujur (dari audit Notebook 01–04):
- Tahun eksperimen utama 2026; jangan campur tahun dalam satu ranking.
- Identitas wilayah = Kode Prov + Nama Kabupaten + Tahun.
  Kode Kab/Kota TIDAK dipakai sebagai identitas (29 baris berkode placeholder 2).
- MABAC bobot sama hampir menduplikasi ranking resmi (Spearman 0,994 pada 2026)
  karena IKP resmi sendiri ~ rata-rata sama rata dari 3 dimensi. Endpoint
  /comparison melaporkan ini apa adanya; analisis sensitivitas adalah
  kontribusi analisisnya.
"""
import io

import pandas as pd
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from . import mabac as m
from .database import Base, engine, get_db
from .models import DataIKP, Dataset, RankingResult, RankingRun, WeightScenario

Base.metadata.create_all(bind=engine)

app = FastAPI(title="SPK Ketahanan Pangan — MABAC", version="1.0.0")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

REQUIRED_COLUMNS = {
    "Kode Prov": "kode_prov",
    "Nama Provinsi": "nama_provinsi",
    "Nama Kabupaten": "nama_kabupaten",
    "Kode Kab/Kota": "kode_kab_kota",
    "Tahun": "tahun",
    "Indeks Ketersediaan": "c1",
    "Indeks Keterjangkauan": "c2",
    "Indeks Pemanfaatan": "c3",
    "IKP": "ikp",
    "PERINGKAT KAB/KOTA": "ranking_resmi",
}

# Nama kolom versi snake_case dari Notebook 02 (ikp_2026_clean.csv) ->
# nama asli Bapanas, supaya upload file mentah maupun file bersih sama-sama diterima.
COLUMN_ALIASES = {
    "kode_prov": "Kode Prov",
    "nama_provinsi": "Nama Provinsi",
    "nama_kabupaten": "Nama Kabupaten",
    "kode_kab_kota": "Kode Kab/Kota",
    "tahun": "Tahun",
    "c1_ketersediaan": "Indeks Ketersediaan",
    "c2_keterjangkauan": "Indeks Keterjangkauan",
    "c3_pemanfaatan": "Indeks Pemanfaatan",
    "ikp_resmi": "IKP",
    "ranking_resmi": "PERINGKAT KAB/KOTA",
}


def _df_from_upload(contents: bytes, filename: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(io.BytesIO(contents)) if filename.lower().endswith(".csv") else pd.read_excel(io.BytesIO(contents))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"File tidak bisa dibaca: {e}")
    df.columns = df.columns.str.strip()
    df = df.rename(columns=COLUMN_ALIASES)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise HTTPException(400, f"Kolom wajib tidak ditemukan: {missing}")
    return df


def _audit(df: pd.DataFrame) -> dict:
    return {
        "jumlah_baris": int(len(df)),
        "jumlah_kolom": int(len(df.columns)),
        "tahun": sorted(df["Tahun"].dropna().unique().astype(int).tolist()),
        "baris_per_tahun": {str(k): int(v) for k, v in df["Tahun"].value_counts().sort_index().items()},
        "provinsi_unik": int(df["Nama Provinsi"].nunique()),
        "missing_total": int(df.isna().sum().sum()),
        "duplikat_kode_kab_tahun": int(df.duplicated(subset=["Kode Kab/Kota", "Tahun"]).sum()),
        "duplikat_identitas": int(
            df.duplicated(subset=["Kode Prov", "Nama Kabupaten", "Tahun"]).sum()
        ),
        "peringatan_kode_kab": (
            "Kode Kab/Kota TIDAK boleh jadi identitas: ada baris berkode placeholder 2."
            if (df["Kode Kab/Kota"] == 2).any()
            else None
        ),
    }


@app.get("/", response_class=HTMLResponse)
def index():
    return open("app/static/index.html", encoding="utf-8").read()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/datasets/upload")
def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)):
    contents = file.file.read()
    df = _df_from_upload(contents, file.filename)
    audit = _audit(df)
    ds = Dataset(nama_file=file.filename, tahun="-".join(map(str, audit["tahun"])), jumlah_baris=len(df))
    db.add(ds)
    db.flush()
    for _, r in df.iterrows():
        db.add(DataIKP(
            dataset_id=ds.id, kode_prov=int(r["Kode Prov"]), nama_provinsi=str(r["Nama Provinsi"]),
            nama_kabupaten=str(r["Nama Kabupaten"]),
            kode_kab_kota=int(r["Kode Kab/Kota"]) if pd.notna(r["Kode Kab/Kota"]) else None,
            tahun=int(r["Tahun"]), c1=float(r["Indeks Ketersediaan"]),
            c2=float(r["Indeks Keterjangkauan"]), c3=float(r["Indeks Pemanfaatan"]),
            ikp=float(r["IKP"]) if pd.notna(r["IKP"]) else None,
            ranking_resmi=int(r["PERINGKAT KAB/KOTA"]) if pd.notna(r["PERINGKAT KAB/KOTA"]) else None,
        ))
    db.commit()
    return {"dataset_id": ds.id, "nama_file": file.filename, "audit": audit}


@app.get("/api/datasets")
def list_datasets(db: Session = Depends(get_db)):
    return [
        {"id": d.id, "nama_file": d.nama_file, "tahun": d.tahun,
         "jumlah_baris": d.jumlah_baris, "uploaded_at": str(d.uploaded_at)}
        for d in db.query(Dataset).order_by(Dataset.id.desc()).all()
    ]


@app.get("/api/datasets/{dataset_id}/audit")
def dataset_audit(dataset_id: int, db: Session = Depends(get_db)):
    rows = db.query(DataIKP).filter(DataIKP.dataset_id == dataset_id).all()
    if not rows:
        raise HTTPException(404, "Dataset tidak ditemukan atau kosong.")
    df = pd.DataFrame([{
        "Kode Prov": r.kode_prov, "Nama Provinsi": r.nama_provinsi, "Nama Kabupaten": r.nama_kabupaten,
        "Kode Kab/Kota": r.kode_kab_kota, "Tahun": r.tahun,
        "Indeks Ketersediaan": r.c1, "Indeks Keterjangkauan": r.c2, "Indeks Pemanfaatan": r.c3,
        "IKP": r.ikp, "PERINGKAT KAB/KOTA": r.ranking_resmi,
    } for r in rows])
    return _audit(df)


@app.post("/api/weights")
def save_weights(nama: str, w1: float, w2: float, w3: float, db: Session = Depends(get_db)):
    if abs(w1 + w2 + w3 - 1.0) > 1e-6:
        raise HTTPException(400, "Total bobot harus 1.")
    s = WeightScenario(nama=nama, w1=w1, w2=w2, w3=w3)
    db.add(s)
    db.commit()
    return {"scenario_id": s.id, "nama": nama, "weights": [w1, w2, w3]}


@app.post("/api/ranking/run")
def run_ranking(dataset_id: int, tahun: int = 2026, w1: float = 0.3333, w2: float = 0.3333,
                w3: float = 0.3334, db: Session = Depends(get_db)):
    if abs(w1 + w2 + w3 - 1.0) > 1e-6:
        raise HTTPException(400, "Total bobot harus 1.")
    rows = db.query(DataIKP).filter(
        DataIKP.dataset_id == dataset_id, DataIKP.tahun == tahun).all()
    if not rows:
        raise HTTPException(404, f"Tidak ada data tahun {tahun} pada dataset ini.")
    df = pd.DataFrame([{
        "Kode Prov": r.kode_prov, "Nama Provinsi": r.nama_provinsi, "Nama Kabupaten": r.nama_kabupaten,
        "Indeks Ketersediaan": r.c1, "Indeks Keterjangkauan": r.c2, "Indeks Pemanfaatan": r.c3,
        "IKP": r.ikp, "PERINGKAT KAB/KOTA": r.ranking_resmi,
    } for r in rows])
    df = df.dropna(subset=m.CRITERIA)
    hasil, G = m.compute_mabac(df, [w1, w2, w3])
    run = RankingRun(dataset_id=dataset_id, tahun=tahun)
    db.add(run)
    db.flush()
    for _, r in hasil.iterrows():
        db.add(RankingResult(
            run_id=run.id, kode_prov=int(r["Kode Prov"]), nama_provinsi=str(r["Nama Provinsi"]),
            nama_kabupaten=str(r["Nama Kabupaten"]), c1=float(r["Indeks Ketersediaan"]),
            c2=float(r["Indeks Keterjangkauan"]), c3=float(r["Indeks Pemanfaatan"]),
            ikp=float(r["IKP"]) if pd.notna(r["IKP"]) else None,
            ranking_resmi=int(r["PERINGKAT KAB/KOTA"]) if pd.notna(r["PERINGKAT KAB/KOTA"]) else None,
            nilai_mabac=float(r["NILAI_MABAC"]), ranking_mabac=int(r["RANKING_MABAC"]),
        ))
    db.commit()
    top = hasil.head(10)
    return {
        "run_id": run.id, "tahun": tahun, "jumlah_alternatif": int(len(hasil)),
        "weights": [w1, w2, w3], "border_approximation_area": [round(float(g), 4) for g in G],
        "comparison": m.compare_with_official(hasil),
        "top10": top[["Nama Provinsi", "Nama Kabupaten", "IKP", "PERINGKAT KAB/KOTA",
                      "NILAI_MABAC", "RANKING_MABAC"]].to_dict("records"),
    }


@app.get("/api/ranking/{run_id}")
def get_ranking(run_id: int, db: Session = Depends(get_db)):
    results = db.query(RankingResult).filter(
        RankingResult.run_id == run_id).order_by(RankingResult.ranking_mabac).all()
    if not results:
        raise HTTPException(404, "Ranking run tidak ditemukan.")
    return [{"ranking_mabac": r.ranking_mabac, "nama_provinsi": r.nama_provinsi,
             "nama_kabupaten": r.nama_kabupaten, "c1": r.c1, "c2": r.c2, "c3": r.c3,
             "ikp": r.ikp, "ranking_resmi": r.ranking_resmi, "nilai_mabac": r.nilai_mabac}
            for r in results]


@app.get("/api/ranking/{run_id}/comparison")
def get_comparison(run_id: int, db: Session = Depends(get_db)):
    results = db.query(RankingResult).filter(
        RankingResult.run_id == run_id).order_by(RankingResult.ranking_mabac).all()
    if not results:
        raise HTTPException(404, "Ranking run tidak ditemukan.")
    df = pd.DataFrame([{"Nama Kabupaten": r.nama_kabupaten, "IKP": r.ikp,
                        "PERINGKAT KAB/KOTA": r.ranking_resmi,
                        "NILAI_MABAC": r.nilai_mabac, "RANKING_MABAC": r.ranking_mabac}
                       for r in results])
    return m.compare_with_official(df)


@app.get("/api/ranking/{run_id}/export")
def export_ranking(run_id: int, db: Session = Depends(get_db)):
    results = db.query(RankingResult).filter(
        RankingResult.run_id == run_id).order_by(RankingResult.ranking_mabac).all()
    if not results:
        raise HTTPException(404, "Ranking run tidak ditemukan.")
    df = pd.DataFrame([{
        "Ranking MABAC": r.ranking_mabac, "Provinsi": r.nama_provinsi, "Kabupaten/Kota": r.nama_kabupaten,
        "C1 Ketersediaan": r.c1, "C2 Keterjangkauan": r.c2, "C3 Pemanfaatan": r.c3,
        "IKP": r.ikp, "Peringkat Resmi": r.ranking_resmi, "Nilai MABAC": r.nilai_mabac,
    } for r in results])
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return StreamingResponse(
        iter([buf.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=hasil_ranking_mabac_run{run_id}.csv"},
    )


@app.post("/api/ranking/sensitivity")
def run_sensitivity(dataset_id: int, tahun: int = 2026, db: Session = Depends(get_db)):
    rows = db.query(DataIKP).filter(
        DataIKP.dataset_id == dataset_id, DataIKP.tahun == tahun).all()
    if not rows:
        raise HTTPException(404, f"Tidak ada data tahun {tahun} pada dataset ini.")
    df = pd.DataFrame([{
        "Kode Prov": r.kode_prov, "Nama Kabupaten": r.nama_kabupaten,
        "Indeks Ketersediaan": r.c1, "Indeks Keterjangkauan": r.c2, "Indeks Pemanfaatan": r.c3,
    } for r in rows]).dropna(subset=m.CRITERIA)
    return m.sensitivity(df)
