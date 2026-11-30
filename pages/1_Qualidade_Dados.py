import pandas as pd
import streamlit as st

from dashboard.main import (
    MOTIVOS,
    carregar_vendas,
    css,
    garantir_banco,
    ler_rejeitados,
    relatorio_atual,
)
from src.etl.extract import carregar_config

st.set_page_config(page_title="Qualidade", layout="wide")
css()
garantir_banco()

st.title("Qualidade de Dados")
st.caption(
    "Vendas rejeitadas, checagens de divergências no relatório e auditoria de registros."
)

df = carregar_vendas()
rejeitados = ler_rejeitados()
total = len(df) + len(rejeitados)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Vendas aprovadas", f"{len(df):,}".replace(",", "."))
c2.metric("Rejeitadas", f"{len(rejeitados):,}".replace(",", "."))
c3.metric("Aproveitamento", f"{100 * len(df) / total:.1f}%".replace(".", ",") if total else "—")
c4.metric("Colunas por venda", len(df.columns))

st.divider()

# --------------------------------------------------------------------------
# rejeições
# --------------------------------------------------------------------------
st.subheader("Registros Rejeitados")

if rejeitados.empty:
    st.success("Nenhuma rejeição — todos os registros passaram nas regras de validação.")
else:
    motivos = (
        rejeitados["motivo"]
        .str.split("; ")
        .explode()
        .map(lambda m: MOTIVOS.get(m, m))
        .value_counts()
        .rename_axis("Motivo")
        .reset_index(name="Registros")
    )

    tabela = rejeitados.copy()
    tabela["motivo"] = tabela["motivo"].str.replace(
        r"\b(\w+)\b",
        lambda m: MOTIVOS.get(m.group(0), m.group(0)),
        regex=True,
    )
    st.dataframe(tabela, hide_index=True, width="stretch", height=240)

st.divider()

# --------------------------------------------------------------------------
# conferência sobre os dados aprovados
# --------------------------------------------------------------------------
st.subheader("Conferência dos Dados Aprovados")

nulos = df.isna().sum()
nulos = nulos[nulos > 0]

checagens = pd.DataFrame(
    {
        "Checagem": [
            "ID de venda duplicado",
            "Linhas com algum campo nulo",
            "Vendas fora do status faturado",
            "Vendas com quantidade acima do limite",
            "Período dos dados",
        ],
        "Resultado": [
            f"{df['id_venda'].duplicated().sum()} duplicado(s)",
            f"{int(nulos.sum())} valor(es) nulo(s) em {len(nulos)} coluna(s)",
            f"{int((df['faturado'] == 0).sum())} vendas (canceladas/devolvidas/em processamento)",
            f"{int((df['quantidade'] > 50).sum())} venda(s)",
            f"{df['data_venda'].min()} a {df['data_venda'].max()}",
        ],
    }
)
st.dataframe(checagens, hide_index=True, width="stretch")