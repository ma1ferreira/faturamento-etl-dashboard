import pandas as pd
import streamlit as st

from dashboard.main import (
    aplicar_filtros,
    carregar_vendas,
    css,
    executar_etl,
    garantir_banco,
    relatorio_atual,
)
from src.db.repository import run_query, run_view
from src.utils.formatting import formatar_moeda_br

st.set_page_config(page_title="Análises", layout="wide")
css()
garantir_banco()

st.title("Análises de Vendas")

# --------------------------------------------------------------------------
# barra lateral: subir planilha csv, filtros e botão limpar filtros
# dropna() para não mostrar valores nulos na lista de filtros
# unique() para não mostrar valores repetidos na lista de filtros
# key para cada filtro para manter o estado do filtro mesmo após atualizar a página
# --------------------------------------------------------------------------

with st.sidebar:
    arquivo = st.file_uploader(
        "Carregar CSV",
        type=["csv"],
    )

    # o ETL só roda quando chega um arquivo NOVO (chave = nome + tamanho em bytes).
    # sem essa guarda o pipeline inteiro executaria a cada clique da página,
    # porque o Streamlit reexecuta o script de cima a baixo em todo rerun

    if arquivo is not None:
        chave = f"{arquivo.name}:{len(arquivo.getvalue())}"
        if st.session_state.get("etl_arquivo") != chave:
            with st.spinner("Extraindo, transformando e carregando…"):
                relatorio = executar_etl(arquivo)
            st.session_state["etl_arquivo"] = chave
            st.success(
                f"{relatorio['linhas_validas']} vendas válidas · "
                f"{relatorio['linhas_rejeitadas']} rejeitadas"
            )

    df = carregar_vendas()

    st.header("Filtros")
    filtros = {
        "regiao": st.multiselect("Região", sorted(df["regiao"].dropna().unique()), key="f_regiao"),
        "estado": st.multiselect("Estado", sorted(df["estado"].dropna().unique()), key="f_estado"),
        "categoria": st.multiselect("Categoria", sorted(df["categoria"].dropna().unique()), key="f_categoria"),
        "canal_venda": st.multiselect("Canal", sorted(df["canal_venda"].dropna().unique()), key="f_canal"),
        "vendedor": st.multiselect("Vendedor", sorted(df["vendedor"].dropna().unique()), key="f_vendedor"),
        "ano_mes": st.multiselect("Mês", sorted(df["ano_mes"].unique()), key="f_mes"),
    }

    def _limpar_filtros():
        for chave in list(st.session_state):
            if chave.startswith("f_"):
                del st.session_state[chave]

    st.button("Limpar filtros", width="stretch", on_click=_limpar_filtros)

df_f = aplicar_filtros(df, filtros)
st.caption(f"**{len(df_f):,}** de {len(df):,} vendas selecionadas".replace(",", "."))

if df_f.empty:
    st.warning("Nenhuma venda corresponde aos filtros escolhidos.")
    st.stop()

# --------------------------------------------------------------------------
# KPIs gerais (receita, lucro, pedidos faturados e ticket médio)
# --------------------------------------------------------------------------

fat = df_f[df_f["faturado"] == 1]
receita = fat["valor_total"].sum()
lucro = fat["lucro"].sum()
ticket = receita / len(fat) if len(fat) else 0.0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Receita", formatar_moeda_br(receita))
c2.metric("Lucro", formatar_moeda_br(lucro))
c3.metric("Pedidos faturados", f"{len(fat):,}".replace(",", "."))
c4.metric("Ticket médio", formatar_moeda_br(ticket))

st.divider()

# --------------------------------------------------------------------------
# gráficos do resumo
# --------------------------------------------------------------------------

st.subheader("Faturamento Mensal")
mensal = run_query("receita_mensal")
st.bar_chart(mensal.set_index("ano_mes")["receita"], height=280, color="#e3e2e2")


st.subheader("Evolução de Receita")
mensal = (
    df_f[df_f["faturado"] == 1]
    .groupby("ano_mes")["valor_total"]
    .sum()
    .reset_index()
    .rename(columns={"valor_total": "receita"})
    )
st.line_chart(mensal.set_index("ano_mes")["receita"], height=260, color="#e3e2e2")

st.divider()

# --------------------------------------------------------------------------
# vendas por status + top 5 produtos
# --------------------------------------------------------------------------
esq, meio, dir_ = st.columns([1, 0.2, 2])

with esq:
    st.subheader("Status")
    status = run_view("vw_vendas_por_status")

    # colcar uma tabela aqui

    df_status = pd.DataFrame(
        {
            "Status": status["status_venda"],
            "Pedidos": status["pedidos"],
        }
    )

    st.dataframe(df_status, use_container_width=True, hide_index=True)

with meio:
    print()

with dir_:
    st.subheader("Top 5 Produtos")
    top_produtos = (
        df_f.groupby("produto")["valor_total"]
        .sum()
        .sort_values(ascending=False)
        .head(5)
        .reset_index()
        .rename(columns={"valor_total": "receita"})
    )
    st.bar_chart(top_produtos.set_index("produto")["receita"], width=800, height=310, color="#e3e2e2")

st.divider()

# --------------------------------------------------------------------------
# as consultas SQL ficam em sql/queries/*.sql e as views em sql/views.sql
# (o views.sql é executado na carga — src/etl/load.py — junto com o schema)
# repository.py lê esses arquivos .sql e roda no SQLite, então podemos
# comparar os resultados do SQL com os do pandas
# --------------------------------------------------------------------------

st.subheader("Vendedores em Destaque")
top = run_query("top_vendedores", {"limite": 10}).round(2)
st.dataframe(
    top.style.format({"receita": formatar_moeda_br, "lucro": formatar_moeda_br}),
    hide_index=True,
    width="stretch",
    )

st.divider()

# --------------------------------------------------------------------------
# estatísticas descritivas
# describe() retorna count, mean, std, min, 25%, 50%, 75% e max
# que são respectivamente: quantidade de registros, média, desvio padrão, mínimo, 1º quartil, mediana, 3º quartil e máximo
# é uma função padrão do pandas para estatísticas descritivas
# --------------------------------------------------------------------------
st.subheader("Estatísticas Descritivas")

estatisticas = (
    pd.DataFrame(
        {
            "Receita": df_f["valor_total"].describe(),
            "Quantidade": df_f["quantidade"].describe(),
            "Lucro": df_f["lucro"].describe(),
        }
    )
    .drop(index="count")
    .round(2)
)

st.dataframe(
    estatisticas.style.format(
        {"Receita (valor_total)": formatar_moeda_br, "Lucro": formatar_moeda_br,
         "Quantidade": "{:.2f}"}
    ),
    width="stretch",
)

st.divider()

# --------------------------------------------------------------------------
# gráfico customizado (eixo X, eixo Y e tipo escolhidos pelo usuário)
# bar_chart() e line_chart() são funções do streamlit para gráficos de barras e linhas
# --------------------------------------------------------------------------
st.subheader("Visualização Customizada")

col_x, col_y, col_tipo = st.columns(3)
eixo_x = col_x.selectbox(
    "Eixo X",
    ["ano_mes", "regiao", "categoria", "canal_venda", "forma_pagamento", "vendedor", "produto"],
)
eixo_y = col_y.selectbox("Eixo Y", ["valor_total", "lucro", "quantidade", "preco_unitario"])
tipo = col_tipo.selectbox("Tipo de gráfico", ["Barras", "Linha"])

agrupado = df_f.groupby(eixo_x)[eixo_y].sum().reset_index()
rotulo_y = {"valor_total": "Receita", "lucro": "Lucro", "quantidade": "Quantidade",
            "preco_unitario": "Preço unitário (soma)"}[eixo_y]

if tipo == "Barras":
    st.bar_chart(agrupado.set_index(eixo_x)[eixo_y], height=320, color="#e3e2e2")
else:
    st.line_chart(agrupado.set_index(eixo_x)[eixo_y], height=320, color="#e3e2e2")