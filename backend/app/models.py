"""Tabel — sesuai rancangan audit (disederhanakan: tanpa tabel users/auth)."""
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from .database import Base


class Dataset(Base):
    __tablename__ = "datasets"
    id = Column(Integer, primary_key=True)
    nama_file = Column(String(255), nullable=False)
    tahun = Column(String(20))  # mis. "2024-2026"
    jumlah_baris = Column(Integer)
    uploaded_at = Column(DateTime, server_default=func.now())
    rows = relationship("DataIKP", back_populates="dataset", cascade="all, delete-orphan")


class DataIKP(Base):
    __tablename__ = "data_ikp"
    id = Column(Integer, primary_key=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    kode_prov = Column(Integer, nullable=False)
    nama_provinsi = Column(String(100), nullable=False)
    nama_kabupaten = Column(String(100), nullable=False)
    # Kode Kab/Kota TIDAK dipakai sebagai identitas (29 baris berkode placeholder 2).
    # Disimpan hanya sebagai info tambahan.
    kode_kab_kota = Column(Integer)
    tahun = Column(Integer, nullable=False)
    c1 = Column(Float, nullable=False)
    c2 = Column(Float, nullable=False)
    c3 = Column(Float, nullable=False)
    ikp = Column(Float)
    ranking_resmi = Column(Integer)
    dataset = relationship("Dataset", back_populates="rows")


class WeightScenario(Base):
    __tablename__ = "weight_scenarios"
    id = Column(Integer, primary_key=True)
    nama = Column(String(100), nullable=False)
    w1 = Column(Float, nullable=False)
    w2 = Column(Float, nullable=False)
    w3 = Column(Float, nullable=False)


class RankingRun(Base):
    __tablename__ = "ranking_runs"
    id = Column(Integer, primary_key=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    scenario_id = Column(Integer, ForeignKey("weight_scenarios.id"))
    tahun = Column(Integer, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    results = relationship("RankingResult", back_populates="run", cascade="all, delete-orphan")


class RankingResult(Base):
    __tablename__ = "ranking_results"
    id = Column(Integer, primary_key=True)
    run_id = Column(Integer, ForeignKey("ranking_runs.id"), nullable=False)
    kode_prov = Column(Integer, nullable=False)
    nama_provinsi = Column(String(100), nullable=False)
    nama_kabupaten = Column(String(100), nullable=False)
    c1 = Column(Float)
    c2 = Column(Float)
    c3 = Column(Float)
    ikp = Column(Float)
    ranking_resmi = Column(Integer)
    nilai_mabac = Column(Float, nullable=False)
    ranking_mabac = Column(Integer, nullable=False)
    run = relationship("RankingRun", back_populates="results")
