from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.paths import BASE_DIR, CSV_PADRAO, DB_PATH


# legenda alterada na interface para mostrar em português)
MOTIVOS: dict[str, str] = {
    "campo_vazio_ou_invalido": "Campo vazio ou inválido",
    "id_duplicado": "ID duplicado",
    "quantidade_invalida": "Quantidade inválida",
    "valor_invalido": "Valor monetário inválido",
    "preco_outlier": "Preço fora do padrão",
    "calculo_inconsistente": "Cálculo inconsistente",
    "data_suspeita": "Data suspeita",
    "geo_coerente": "Cidade/estado incoerentes",
}


def css() -> None:
    arquivo_css = BASE_DIR / ".streamlit" / "styles.css"
    if arquivo_css.exists():
        st.markdown(
            f"<style>{arquivo_css.read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True,
        )


# a função recebe o arquivo CSV e roda o ETL completo, grava o banco e limpa os caches do streamlit
# se o arquivo for None, mostra a mensagem "aguardando upload do arquivo"
# st.session_state["relatorio"] = relatorio do último ETL rodado nesta sessão (se houver)
# resultado.relatorio = dicionário com as métricas do ETL

# o relatório aparece no dashboard, então os caminhos de arquivo viram relativos
# ao projeto: caminho absoluto carrega o usuário da máquina e não agrega nada

def _caminhos_relativos(relatorio: dict) -> dict:
    copia = dict(relatorio)
    for chave in ("arquivo_processado", "arquivo_rejeitados"):
        valor = copia.get(chave)
        if valor:
            try:
                copia[chave] = str(Path(valor).relative_to(BASE_DIR))
            except ValueError:
                pass  # arquivo fora do projeto: mantém o caminho como está
    return copia

def executar_etl(arquivo=None) -> dict:
    from src.etl.pipeline import pipeline

    resultado = pipeline(arquivo if arquivo is not None else CSV_PADRAO, salvar=True)
    st.session_state["relatorio"] = _caminhos_relativos(resultado.relatorio)
    st.cache_data.clear()
    return st.session_state["relatorio"]

# garante que o banco exista. se não existir, executa o ETL padrão

def garantir_banco() -> None:
    if not DB_PATH.exists():
        executar_etl()

# retorna o relatório do último ETL rodado sessão (se houver)

def relatorio_atual() -> dict | None:
    return st.session_state.get("relatorio")

# carrega os dados de vendas do banco de dados para o dataframe
# src.db.repository.run_query() executa a query SQL e retorna um dataframe
# com o titulo "vendas_completas"

def carregar_vendas() -> pd.DataFrame:
    from src.db.repository import run_query
    return run_query("vendas_completas")

# retorna um dataframe com as vendas rejeitadas (se houver) gravadas em data/processed/rejeitados.csv
# se o arquivo não existir, retorna um dataframe vazio
# enconding utf-8-sig para evitar problemas com acentos e caracteres especiais

def ler_rejeitados() -> pd.DataFrame:
    caminho = BASE_DIR / "data" / "processed" / "rejeitados.csv"
    if not caminho.exists():
        return pd.DataFrame()
    return pd.read_csv(caminho, encoding="utf-8-sig")

# aplica os filtros escolhidos na barra lateral e retorna o dataframe filtrado
# dict[str, list] é um dicionário com as colunas e os valores escolhidos nos filtros
# df_filtrado = df é o dataframe filtrado, que começa igual ao df original e vai sendo filtrado coluna por coluna
# for coluna, valores in filtros.items(): percorre o dicionário de filtros e aplica o filtro na coluna correspondente
# se valores for vazio ou a coluna não existir no dataframe, o filtro não é aplicado
# .isin() retorna um booleano indicando se o valor da coluna está na lista de valores escolhidos


def aplicar_filtros(df: pd.DataFrame, filtros: dict[str, list]) -> pd.DataFrame:
    df_filtrado = df
    for coluna, valores in filtros.items():
        if valores and coluna in df_filtrado.columns:
            df_filtrado = df_filtrado[df_filtrado[coluna].isin(valores)]
    return df_filtrado