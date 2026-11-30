import re
from pathlib import Path

import pandas as pd

from src.db.connection import get_connection
from src.paths import DB_PATH, SQL_DIR

_PARAMETROS = re.compile(r":([a-zA-Z_]\w*)")

def listar_queries() -> list[str]:
    return sorted(p.stem for p in (SQL_DIR / "queries").glob("*.sql"))


def run_query(nome: str, params: dict | None = None, db_path: Path = DB_PATH) -> pd.DataFrame:
    arquivo = SQL_DIR / "queries" / f"{nome}.sql"
    if not arquivo.exists():
        raise FileNotFoundError(f"Query '{nome}' não existe. Disponíveis: {listar_queries()}")

    sql = arquivo.read_text(encoding="utf-8")
    usados = set(_PARAMETROS.findall(re.sub(r"--[^\n]*", "", sql)))  # ignora o que está em comentário
    valores = {nome_param: (params or {}).get(nome_param) for nome_param in usados}

    conn = get_connection(db_path, somente_leitura=True)
    try:
        return pd.read_sql_query(sql, conn, params=valores)
    finally:
        conn.close()

def run_view(nome_view: str, db_path: Path = DB_PATH) -> pd.DataFrame:
    if not re.fullmatch(r"vw_\w+", nome_view):
        raise ValueError("Nome de view inválido.")
    conn = get_connection(db_path, somente_leitura=True)
    try:
        return pd.read_sql_query(f"SELECT * FROM {nome_view}", conn)
    finally:
        conn.close()