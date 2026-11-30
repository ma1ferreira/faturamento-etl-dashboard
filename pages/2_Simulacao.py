import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from dashboard.main import carregar_vendas, css, garantir_banco
from src.utils.formatting import formatar_moeda_br

st.set_page_config(page_title="Simulacoes", layout="wide")
css()
garantir_banco()

st.title("Simulação de Cenários de Receita")

df = carregar_vendas().copy()
df["data_venda"] = pd.to_datetime(df["data_venda"])
df["ano"] = df["data_venda"].dt.year
df["mes"] = df["data_venda"].dt.month

# --------------------------------------------------------------------------
# correlação entre variáveis numéricas
# --------------------------------------------------------------------------
st.subheader("Correlação Entre Variáveis")
st.caption(
    "Aponta como as variáveis se relacionam entre si, e como cada uma impacta a receita. "
    "Valores próximos de 1 ou -1 indicam forte correlação, enquanto valores próximos de 0 indicam fraca correlação."
)

COLUNAS_CORR = [
    "quantidade", "preco_unitario", "desconto_pct", "valor_bruto",
    "valor_desconto", "valor_total", "custo_total", "lucro", "avaliacao",
]
corr = df[COLUNAS_CORR].corr()

st.selectbox(options=["Tabela de correlação", "Mapa de calor"], key="tipo_corr", label="Tipo de visualização")

if st.session_state.tipo_corr == "Tabela de correlação":
    st.dataframe(corr.round(2), width="stretch")
else:
    fig, ax = plt.subplots(figsize=(3, 3))
    imagem = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    fig.colorbar(imagem, ax=ax, shrink=0.8)
    ax.set_xticks(range(len(corr.columns)))
    ax.set_yticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=90, color="white", fontsize=4)
    ax.set_yticklabels(corr.columns, color="white", fontsize=4)
    fig.patch.set_alpha(0)
    st.pyplot(fig)

# --------------------------------------------------------------------------
# regressão linear: quantidade -> receita
# --------------------------------------------------------------------------

st.divider()
st.subheader("Regressão Linear entre Quantidade e Receita")
st.caption(
    "A regressão linear estima a receita com base na quantidade vendida, "
    "permitindo prever a receita futura com base em diferentes cenários de vendas. "
    "Formúla geral: receita = β₀ + β₁ × quantidade, onde β₀ é o intercepto e β₁ é o coeficiente da quantidade.")

x = df["quantidade"].to_numpy(dtype=float)
y = df["valor_total"].to_numpy(dtype=float)

beta1 = float(np.sum((x - x.mean()) * (y - y.mean())) / np.sum((x - x.mean()) ** 2))
beta0 = float(y.mean() - beta1 * x.mean())
y_pred = beta0 + beta1 * x
r2 = float(1 - np.sum((y - y_pred) ** 2) / np.sum((y - y.mean()) ** 2))
# latex(rf"\text{{receita}} = {beta0:,.2f} + {beta1:,.2f} \times \text{{quantidade}}")

c1, c2, c3, c4 = st.columns([1, 1, 1, 1])

c1.metric("Intercepto (β₀)", f"{beta0:,.2f}".replace(",", "."))
c2.metric("Coeficiente (β₁)", f"{beta1:,.2f}".replace(",", "."))
c3.metric("Quantidade", f"{len(df):,}".replace(",", "."))
c4.metric("R² do modelo", f"{r2:.3f}".replace(".", ","))


# --------------------------------------------------------------------------
# simulação de previsão de receita
# --------------------------------------------------------------------------

st.divider()
st.subheader("Simulação de Previsão de Receita")

col1, col2, col3 = st.columns(3)
with col1:
    nova_quantidade = st.number_input("Previsão de produtos vendidos", 1, 10000, 20)
with col2:
    variacao = st.number_input("Variação aleatória (%)", 0, 100, 10)
with col3:
    n_simulacoes = st.number_input("Número de simulações", 10, 1000, 10)

rng = np.random.default_rng(42)
ruido = rng.uniform(-variacao / 100, variacao / 100, size=int(n_simulacoes))
resultados = beta0 + beta1 * (nova_quantidade * (1 + ruido))

c1, c2, c3 = st.columns(3)
c1.metric("Receita média prevista", formatar_moeda_br(resultados.mean()))
c2.metric("Melhor cenário", formatar_moeda_br(resultados.max()))
c3.metric("Pior cenário", formatar_moeda_br(resultados.min()))

# --------------------------------------------------------------------------
# previsão da receita dos próximos meses
# --------------------------------------------------------------------------
st.divider()
st.subheader("Previsão da Receita Mensal")

receita_mensal = (
    df[df["faturado"] == 1]
    .groupby(["ano", "mes"])["valor_total"]
    .sum()
    .reset_index()
    .rename(columns={"valor_total": "receita"})
)
receita_mensal["t"] = range(len(receita_mensal))

x_t = receita_mensal["t"].to_numpy(dtype=float)
y_t = receita_mensal["receita"].to_numpy(dtype=float)
b1 = float(np.sum((x_t - x_t.mean()) * (y_t - y_t.mean())) / np.sum((x_t - x_t.mean()) ** 2))
b0 = float(y_t.mean() - b1 * x_t.mean())

meses_prever = st.slider("Meses futuros para prever", 1, 12, 3)
ultimo_t = int(x_t.max())
futuros = [b0 + b1 * (ultimo_t + i) for i in range(1, meses_prever + 1)]

df_prev = pd.DataFrame(
    {"Mês futuro": [f"+{i}" for i in range(1, meses_prever + 1)],
     "Receita prevista": [round(v, 2) for v in futuros]}
)
st.dataframe(
    df_prev.style.format({"Receita prevista": formatar_moeda_br}),
    hide_index=True,
    width="stretch",
)

rotulos_reais = [f"{int(r.ano)}-{int(r.mes):02d}" for r in receita_mensal.itertuples()]
posicoes = list(range(len(rotulos_reais))) + list(
    range(len(rotulos_reais), len(rotulos_reais) + meses_prever)
)
rotulos = rotulos_reais + [f"+{i}" for i in range(1, meses_prever + 1)]

fig, ax = plt.subplots(figsize=(12, 3))
ax.plot(range(len(rotulos_reais)), y_t, marker="o", label="Real", color="white", linewidth=1)
ax.plot(
    list(range(ultimo_t + 1, ultimo_t + 1 + meses_prever)),
    futuros,
    marker="o",
    linestyle="--",
    label="Previsto",
    color="#4B5563",
    linewidth=2,
    
)
ax.set_title("Previsão de Receita", color="white", fontsize=8)
ax.set_xlabel("Mês", color="white", fontsize=8)
ax.set_ylabel("Receita (R$)", color="white", fontsize=7)
ax.set_xticks(posicoes)
ax.set_xticklabels(rotulos, rotation=45, ha="right", color="white", fontsize=7)
ax.tick_params(colors="white", labelsize=7)
ax.legend(facecolor="#1e2130", edgecolor="#4B5563", labelcolor="white")
ax.grid(alpha=0.2)
fig.patch.set_alpha(0.0)
st.pyplot(fig, transparent=True)