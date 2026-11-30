import pandas as pd
import unicodedata

COLUNAS_NUMERICAS = [
    "quantidade", "preco_unitario", "desconto_pct", "valor_bruto", "valor_desconto",
    "valor_total", "custo_total", "lucro", "margem_lucro",
]

DIAS_SEMANA = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
               "Sexta-feira", "Sábado", "Domingo"]

def _chave(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )
    return " ".join(sem_acento.lower().split())


def padronizar_texto(serie: pd.Series) -> pd.Series:
    s = serie.astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    chaves = s.map(_chave, na_action="ignore")
    oficial = s.groupby(chaves).agg(lambda grupo: grupo.value_counts().idxmax())
    return chaves.map(oficial)

def padronizar_textos(df: pd.DataFrame, colunas: list[str]) -> pd.DataFrame:
    df = df.copy()
    for col in colunas:
        if col in df.columns:
            df[col] = padronizar_texto(df[col])
    return df

def converter_tipos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["data_venda"] = pd.to_datetime(df["data_venda"], errors="coerce")
    for col in COLUNAS_NUMERICAS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "avaliacao" in df.columns:
        df["avaliacao"] = pd.to_numeric(df["avaliacao"], errors="coerce").astype("Int64")
    return df

def corrigir_desconto(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    fora = ~df["desconto_pct"].between(0, 1) & (df["valor_bruto"] > 0)
    df.loc[fora, "desconto_pct"] = (
        df.loc[fora, "valor_desconto"] / df.loc[fora, "valor_bruto"]
    ).round(4)
    return df

def criar_colunas(df: pd.DataFrame, status_faturamento: list[str]) -> pd.DataFrame:
    df = df.copy()
    df["ano"] = df["data_venda"].dt.year
    df["mes"] = df["data_venda"].dt.month
    df["ano_mes"] = df["data_venda"].dt.strftime("%Y-%m")
    df["dia_semana"] = df["data_venda"].dt.dayofweek.map(dict(enumerate(DIAS_SEMANA)))
    df["faturado"] = df["status_venda"].isin(status_faturamento).astype(int)
    df["margem_lucro"] = (df["lucro"] / df["valor_total"].where(df["valor_total"] > 0)).round(4)
    return df