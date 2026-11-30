"""Regras de validação das vendas (camada de qualidade de dados).

Contrato usado pelo pipeline e pelos testes:

    validar_colunas(df, obrigatorias)      -> ValueError se faltar coluna
    separar_rejeitados(df, regras)         -> (validos, rejeitados)
        rejeitados ganha a coluna 'motivo' com os códigos separados por '; '
        (ex.: "quantidade_invalida; valor_invalido")

As regras vêm de config/schema.yaml (chave `regras`). Uma regra só é
aplicada se existir na config — remover a chave daqui desliga a regra,
sem tocar no código.

Uso no terminal:
    python -m src.etl.pipeline            # valida junto do ETL completo
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def validar_colunas(df: pd.DataFrame, obrigatorias: list[str]) -> None:
    """Falha rápido e com mensagem clara quando o CSV não tem o schema esperado."""
    faltando = [c for c in obrigatorias if c not in df.columns]
    if faltando:
        raise ValueError(
            "Colunas obrigatórias ausentes no arquivo: " + ", ".join(faltando)
        )


def _vazio(serie: pd.Series) -> pd.Series:
    """True para nulos, NaN e strings em branco."""
    texto = serie.astype("string").str.strip()
    return serie.isna() | texto.eq("").fillna(False)


def _marcar(motivos: pd.Series, mask: pd.Series, motivo: str) -> None:
    """Acumula o motivo na linha, sem duplicar se já foi marcado antes."""
    mask = mask.fillna(False).reindex(motivos.index, fill_value=False)
    if not mask.any():
        return

    def _somar(atual: str) -> str:
        if not atual:
            return motivo
        return atual if motivo in atual.split("; ") else f"{atual}; {motivo}"

    motivos.loc[mask] = motivos.loc[mask].map(_somar)


def _numerica(df: pd.DataFrame, col: str) -> pd.Series:
    return pd.to_numeric(df[col], errors="coerce")


def _regra_campo_vazio(vendas, motivos, regra) -> None:
    mask = pd.Series(False, index=vendas.index)
    for col in regra.get("colunas", []):
        if col in vendas.columns:
            mask |= _vazio(vendas[col])
    _marcar(motivos, mask, "campo_vazio_ou_invalido")


def _regra_id_duplicado(vendas, motivos, regra) -> None:
    col = regra.get("coluna", "id_venda")
    if col not in vendas.columns:
        return
    ids = vendas[col].astype("string").str.strip()
    # IDs vazios não contam como duplicados; a 1ª ocorrência fica válida.
    dup = ids.notna() & ids.ne("") & ids.duplicated(keep="first")
    _marcar(motivos, dup, "id_duplicado")


def _regra_quantidade(vendas, motivos, regra) -> None:
    if "quantidade" not in vendas.columns:
        return
    q = _numerica(vendas, "quantidade")
    mask = q.isna() | (q < regra.get("minimo", 1))
    if regra.get("maximo") is not None:
        mask |= q > regra["maximo"]
    _marcar(motivos, mask, "quantidade_invalida")


def _regra_valor(vendas, motivos, regra) -> None:
    mask = pd.Series(False, index=vendas.index)
    for col in regra.get("colunas", ["valor_total"]):
        if col in vendas.columns:
            v = _numerica(vendas, col)
            mask |= v.isna() | (v <= 0)
    _marcar(motivos, mask, "valor_invalido")


def _regra_preco_outlier(vendas, motivos, regra) -> None:
    """IQR sobre log(preço): preços têm cauda longa, então comparar em
    escala logarítmica evita rejeitar itens legítimos só por serem caros."""
    if "preco_unitario" not in vendas.columns:
        return
    preco = _numerica(vendas, "preco_unitario")
    amostra = preco[preco > 0].dropna()
    if len(amostra) < regra.get("minimo_amostras", 4):
        return

    em_log = regra.get("escala") == "log"
    referencia = np.log(amostra) if em_log else amostra
    q1, q3 = referencia.quantile([0.25, 0.75])
    iqr = q3 - q1
    k = regra.get("multiplicador", 3.0)

    if iqr > 0:
        limite_inf, limite_sup = q1 - k * iqr, q3 + k * iqr
        valor = np.log(preco) if em_log else preco
        mask = preco.notna() & ((valor < limite_inf) | (valor > limite_sup))
    else:
        # Sem dispersão (ex.: 25 vendas a R$ 100 e uma a R$ 1000):
        # qualquer desvio em relação ao valor central é suspeito.
        central = referencia.median()
        valor = np.log(preco) if em_log else preco
        mask = preco.notna() & (valor != central)
    _marcar(motivos, mask, "preco_outlier")


def _regra_calculo(vendas, motivos, regra) -> None:
    """A matemática da venda precisa fechar: bruto = qtd x preço,
    total = bruto - desconto e lucro = total - custo."""
    tol = regra.get("tolerancia", 0.01)
    mask = pd.Series(False, index=vendas.index)

    def conferir(col: str, esperado: pd.Series) -> None:
        nonlocal mask
        if col not in vendas.columns:
            return
        obtido = _numerica(vendas, col)
        # Só compara onde os dois lados existem: nulo é assunto da regra de vazio.
        divergente = ~np.isclose(obtido, esperado, rtol=0, atol=tol)
        mask |= divergente & obtido.notna() & esperado.notna()

    if all(c in vendas.columns for c in ("quantidade", "preco_unitario")):
        conferir("valor_bruto", _numerica(vendas, "quantidade") * _numerica(vendas, "preco_unitario"))

    if all(c in vendas.columns for c in ("valor_bruto", "valor_desconto")):
        conferir("valor_total", _numerica(vendas, "valor_bruto") - _numerica(vendas, "valor_desconto"))

    if all(c in vendas.columns for c in ("valor_total", "custo_total")):
        conferir("lucro", _numerica(vendas, "valor_total") - _numerica(vendas, "custo_total"))

    _marcar(motivos, mask, "calculo_inconsistente")


def _regra_data_suspeita(vendas, motivos, regra) -> None:
    """Data inválida ou deslocada em relação à mediana das vendas vizinhas
    (janela de 2 x vizinhos + 1 registros, ordenados por id_venda)."""
    if "data_venda" not in vendas.columns:
        return
    datas = pd.to_datetime(vendas["data_venda"], errors="coerce")
    mask = datas.isna()

    if "id_venda" in vendas.columns:
        janela = regra.get("janela_vizinhos", 10)
        desvio = pd.Timedelta(days=regra.get("desvio_maximo_dias", 90))
        tmp = pd.DataFrame({"data": datas}, index=vendas.index)
        tmp["ordem"] = pd.to_numeric(vendas["id_venda"], errors="coerce")
        ordenado = tmp.sort_values("ordem", kind="stable")
        valores = ordenado["data"].to_numpy()          # datetime64 com NaT
        suspeitas = pd.Series(False, index=ordenado.index)

        for pos in range(len(ordenado)):
            if pd.isna(valores[pos]):
                continue                               # nulo já é 'campo_vazio'
            inicio, fim = max(0, pos - janela), min(len(ordenado), pos + janela + 1)
            vizinhas = pd.Series(valores[inicio:fim]).dropna()
            if not vizinhas.empty and abs(valores[pos] - vizinhas.median()) > desvio:
                suspeitas.at[ordenado.index[pos]] = True

        mask = mask | suspeitas.reindex(vendas.index, fill_value=False)

    _marcar(motivos, mask.fillna(False), "data_suspeita")


def _regra_geo(vendas, motivos, regra) -> None:
    """Cidade incoerente com o estado: usa o estado majoritário da própria
    cidade no dataset (não precisa de tabela externa de geografia)."""
    cidade = regra.get("cidade", "cidade")
    estado = regra.get("estado", "estado")
    if cidade not in vendas.columns or estado not in vendas.columns:
        return
    majoritario = vendas.groupby(cidade)[estado].agg(lambda s: s.value_counts().index[0])
    esperado = vendas[cidade].map(majoritario)
    mask = esperado.notna() & (vendas[estado].astype("string") != esperado.astype("string"))
    _marcar(motivos, mask.fillna(False), "geo_coerente")


_REGRAS = {
    "campo_vazio_ou_invalido": _regra_campo_vazio,
    "id_duplicado": _regra_id_duplicado,
    "quantidade_invalida": _regra_quantidade,
    "valor_invalido": _regra_valor,
    "preco_outlier": _regra_preco_outlier,
    "calculo_inconsistente": _regra_calculo,
    "data_suspeita": _regra_data_suspeita,
    "geo_coerente": _regra_geo,
}


def separar_rejeitados(
    df: pd.DataFrame, regras: dict
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Aplica as regras da config e separa vendas válidas das rejeitadas.

    Retorna (validos, rejeitados); rejeitados tem a coluna extra 'motivo'
    com os códigos das regras que falharam, separados por '; '.
    """
    if df is None:
        raise ValueError("O DataFrame não pode ser None")

    vendas = df.copy()
    motivos = pd.Series("", index=vendas.index, dtype="object")

    for nome, funcao in _REGRAS.items():
        regra = (regras or {}).get(nome)
        if regra is not None:
            funcao(vendas, motivos, regra)

    rejeitados = vendas.loc[motivos.ne("")].copy()
    rejeitados["motivo"] = motivos.loc[rejeitados.index]
    validos = vendas.loc[motivos.eq("")].copy()
    return validos, rejeitados
