"""Database: SQLAlchemy. Default SQLite (file spk.db) supaya langsung jalan tanpa instal MySQL.
Untuk MySQL, isi DATABASE_URL di .env, contoh:
  DATABASE_URL=mysql+pymysql://root:password@localhost:3306/spk_ketahanan_pangan
  (tambahkan pymysql ke requirements / pip install pymysql)
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./spk.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
