from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_RAW = BASE_DIR / "data" / "raw"
DATA_PROCESSED = BASE_DIR / "data" / "processed"
DB_PATH = BASE_DIR / "database" / "faturamento.db"

CONFIG_PATH = BASE_DIR / "config" / "schema.yaml"
SQL_DIR = BASE_DIR / "sql"
CSV_PADRAO = DATA_RAW / "Vendas.csv"