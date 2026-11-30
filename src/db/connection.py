import sqlite3
from pathlib import Path
from src.paths import DB_PATH

def get_connection(db_path: Path = DB_PATH, somente_leitura: bool = False) -> sqlite3.Connection:

    db_path = Path(db_path)
    if somente_leitura:
        if not db_path.exists():
            raise FileNotFoundError(f"Banco não encontrado: {db_path}. Rode o pipeline primeiro.")
        conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    else:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn