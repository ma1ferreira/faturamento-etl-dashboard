import logging
from pathlib import Path

import pandas as pd

from src.db.connection import get_connection
from src.paths import DATA_PROCESSED, DB_PATH, SQL_DIR

log = logging.getLogger(__name__)


def salvar_processado(df: pd.DataFrame, nome_base: str = "vendas_processadas") -> Path:
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    try:
        caminho = DATA_PROCESSED / f"{nome_base}.parquet"
        df.to_parquet(caminho, index=False)
    except ImportError:
        log.warning("pyarrow não instalado: salvando em CSV no lugar do Parquet.")
        caminho = DATA_PROCESSED / f"{nome_base}.csv"
        df.to_csv(caminho, index=False)
    return caminho


def salvar_rejeitados(rejeitados: pd.DataFrame, nome: str = "rejeitados.csv") -> Path | None:
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    caminho = DATA_PROCESSED / nome
    if rejeitados.empty:
        caminho.unlink(missing_ok=True)
        return None
    rejeitados.to_csv(caminho, index=False, encoding="utf-8-sig")
    return caminho


def _preparar_staging(df: pd.DataFrame) -> pd.DataFrame:
    stg = df.copy()
    stg["data_venda"] = stg["data_venda"].dt.strftime("%Y-%m-%d")  # SQLite não tem tipo date: usa texto ISO
    stg["avaliacao"] = stg["avaliacao"].astype("object").where(stg["avaliacao"].notna(), None)
    colunas = [
        "id_venda", "data_venda", "ano_mes", "produto", "categoria", "regiao", "estado", "cidade",
        "vendedor", "quantidade", "preco_unitario", "desconto_pct", "valor_bruto", "valor_desconto",
        "valor_total", "custo_total", "lucro", "canal_venda", "forma_pagamento", "status_venda",
        "avaliacao", "faturado",
    ]
    return stg[colunas]


def carregar_sqlite(df: pd.DataFrame, db_path: Path = DB_PATH) -> int:
    schema = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    carga = (SQL_DIR / "carga.sql").read_text(encoding="utf-8")
    views = (SQL_DIR / "views.sql").read_text(encoding="utf-8")

    conn = get_connection(db_path)
    try:
        conn.executescript(schema)
        _preparar_staging(df).to_sql("stg_vendas", conn, if_exists="replace", index=False)
        try:
            conn.executescript(f"BEGIN;\n{carga}\nCOMMIT;")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")  # desfaz tudo: o banco nunca fica pela metade
            conn.execute("DROP TABLE IF EXISTS stg_vendas")
            raise
        conn.executescript(views)
        total = conn.execute("SELECT COUNT(*) FROM fact_vendas").fetchone()[0]
    finally:
        conn.close()
    log.info("Banco atualizado: %s linhas em fact_vendas (%s)", total, db_path)
    return total