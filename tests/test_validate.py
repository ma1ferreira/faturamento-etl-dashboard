import pandas as pd
import pytest

from src.etl.extract import carregar_config
from src.utils.validate import separar_rejeitados, validar_colunas

REGRAS = carregar_config()["regras"]

def _venda(i, **mudancas):
    base = {
        "id_venda": f"VND-{i:06d}", "data_venda": pd.Timestamp("2024-03-01") + pd.Timedelta(days=i % 5),
        "regiao": "Sul", "estado": "Paraná", "cidade": "Curitiba", "categoria": "Casa",
        "produto": "Air Fryer", "quantidade": 2, "preco_unitario": 100.0, "valor_bruto": 200.0,
        "valor_desconto": 20.0, "valor_total": 180.0, "custo_total": 100.0, "lucro": 80.0,
        "vendedor": "Ana", "canal_venda": "Site", "forma_pagamento": "PIX", "status_venda": "Concluída",
    }
    base.update(mudancas)
    return base


def _df(*extras, n_validas=25):
    return pd.DataFrame([_venda(i) for i in range(n_validas)] + list(extras))


def test_validar_colunas_levanta_erro_claro():
    with pytest.raises(ValueError, match="valor_total"):
        validar_colunas(pd.DataFrame({"id_venda": [1]}), ["id_venda", "valor_total"])


def test_dados_limpos_nao_geram_rejeicao():
    validos, rejeitados = separar_rejeitados(_df(), REGRAS)
    assert len(validos) == 25 and rejeitados.empty


@pytest.mark.parametrize("mudanca, motivo", [
    ({"quantidade": 0, "valor_bruto": 0.0, "valor_desconto": 0.0,
      "valor_total": 0.0, "custo_total": 0.0, "lucro": 0.0}, "quantidade_invalida"),
    ({"quantidade": -1}, "quantidade_invalida"),
    ({"preco_unitario": 1000.0, "valor_bruto": 2000.0, "valor_desconto": 200.0,
      "valor_total": 1800.0, "lucro": 1700.0}, "preco_outlier"),
    ({"valor_total": 999.0}, "calculo_inconsistente"),
    ({"data_venda": pd.Timestamp("2025-03-01")}, "data_suspeita"),
    ({"vendedor": None}, "campo_vazio_ou_invalido"),
    ({"data_venda": pd.NaT}, "campo_vazio_ou_invalido"),
])
def test_cada_regra_rejeita_com_o_motivo_certo(mudanca, motivo):
    validos, rejeitados = separar_rejeitados(_df(_venda(99, **mudanca)), REGRAS)
    assert len(rejeitados) == 1
    assert rejeitados["id_venda"].iloc[0] == "VND-000099"
    assert motivo in rejeitados["motivo"].iloc[0]
    assert len(validos) == 25


def test_id_duplicado_rejeita_so_a_segunda_ocorrencia():
    validos, rejeitados = separar_rejeitados(_df(_venda(3)), REGRAS)
    assert len(rejeitados) == 1 and "id_duplicado" in rejeitados["motivo"].iloc[0]
    assert len(validos) == 25


def test_varios_motivos_na_mesma_linha_sao_listados():
    ruim = _venda(98, quantidade=0, valor_total=0.0)
    _, rejeitados = separar_rejeitados(_df(ruim), REGRAS)
    assert "quantidade_invalida" in rejeitados["motivo"].iloc[0]
    assert "valor_invalido" in rejeitados["motivo"].iloc[0]