"""Uso pelo terminal (na raiz do projeto):
    python -m src.etl.pipeline                    # usa data/raw/Vendas.csv
    python -m src.etl.pipeline caminho/outro.csv
"""
import logging
import sys
from collections import Counter
from dataclasses import dataclass

import pandas as pd

from src.etl.extract import carregar_config, extrair_dados
from src.etl.load import carregar_sqlite, salvar_processado, salvar_rejeitados
from src.etl.transform import (
    converter_tipos, corrigir_desconto, criar_colunas, padronizar_textos,
)
from src.paths import CSV_PADRAO, DB_PATH
from src.utils.validate import separar_rejeitados, validar_colunas

log = logging.getLogger(__name__)

@dataclass
class ResultadoPipeline:
    df: pd.DataFrame           # linhas válidas, prontas para análise
    rejeitados: pd.DataFrame   # linhas descartadas + coluna 'motivo'
    relatorio: dict            # números do processamento (para mostrar no dashboard/README)


def pipeline(arquivo, salvar: bool = True, db_path=DB_PATH, config: dict | None = None) -> ResultadoPipeline:
    config = config or carregar_config()

    bruto = extrair_dados(arquivo, config)
    validar_colunas(bruto, config["obrigatorias"])

    df = padronizar_textos(bruto, config["padronizar_texto"])
    textos_corrigidos = int(
        sum((df[c].astype("string") != bruto[c].astype("string")).sum()
            for c in config["padronizar_texto"] if c in df.columns)
    )
    df = converter_tipos(df)
    antes = df["desconto_pct"].copy()
    df = corrigir_desconto(df)
    descontos_corrigidos = int((antes != df["desconto_pct"]).sum())

    validos, rejeitados = separar_rejeitados(df, config["regras"])

    validos = criar_colunas(validos, config["status_faturamento"]).reset_index(drop=True)

    relatorio = {
        "linhas_lidas": len(bruto),
        "linhas_validas": len(validos),
        "linhas_rejeitadas": len(rejeitados),
        "motivos_rejeicao": dict(Counter(m for txt in rejeitados.get("motivo", []) for m in txt.split("; "))),
        "textos_padronizados": textos_corrigidos,
        "descontos_corrigidos": descontos_corrigidos,
        "periodo": (validos["data_venda"].min().date().isoformat(),
                    validos["data_venda"].max().date().isoformat()),
    }

    # 5) LOAD
    if salvar:
        relatorio["arquivo_processado"] = str(salvar_processado(validos))
        caminho_rej = salvar_rejeitados(rejeitados)
        relatorio["arquivo_rejeitados"] = str(caminho_rej) if caminho_rej else None
        relatorio["linhas_no_banco"] = carregar_sqlite(validos, db_path)

    log.info("ETL concluído: %s", relatorio)
    return ResultadoPipeline(df=validos, rejeitados=rejeitados, relatorio=relatorio)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    arquivo = sys.argv[1] if len(sys.argv) > 1 else CSV_PADRAO
    resultado = pipeline(arquivo)

    print("\n=== Relatório do ETL ===")
    for chave, valor in resultado.relatorio.items():
        print(f"  {chave}: {valor}")
    if not resultado.rejeitados.empty:
        print("\nRegistros rejeitados (auditados em data/processed/rejeitados.csv):")
        print(resultado.rejeitados[["id_venda", "motivo"]].to_string(index=False))
    print()