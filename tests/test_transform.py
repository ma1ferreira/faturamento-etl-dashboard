import pandas as pd

from src.etl.transform import (
    converter_tipos, corrigir_desconto, criar_colunas, padronizar_texto,
)


def test_padronizar_texto_unifica_grafias_usando_a_mais_frequente():
    serie = pd.Series(["PIX"] * 5 + ["pix", "  Pix  "])
    assert set(padronizar_texto(serie)) == {"PIX"}


def test_padronizar_texto_recupera_acentos():
    serie = pd.Series(["Acessórios"] * 4 + ["Acessorios"] + ["Vestuário"] * 3 + ["Vestuario"])
    resultado = padronizar_texto(serie)
    assert set(resultado) == {"Acessórios", "Vestuário"}


def test_padronizar_texto_preserva_nulos():
    resultado = padronizar_texto(pd.Series(["Site", None, "site"]))
    assert resultado.isna().tolist() == [False, True, False]


def test_converter_tipos_transforma_lixo_em_nulo_sem_quebrar():
    df = pd.DataFrame({
        "data_venda": ["2024-01-05", "não é data"],
        "quantidade": ["3", "abc"],
        "avaliacao": ["4", None],
    })
    out = converter_tipos(df)
    assert out["data_venda"].isna().tolist() == [False, True]
    assert out["quantidade"].isna().tolist() == [False, True]
    assert out["avaliacao"].isna().tolist() == [False, True]


def test_converter_tipos_nao_altera_o_original():
    df = pd.DataFrame({"data_venda": ["2024-01-05"], "quantidade": ["3"]})
    converter_tipos(df)
    assert df["quantidade"].iloc[0] == "3"


def test_corrigir_desconto_recalcula_quando_fora_de_0_a_1():
    df = pd.DataFrame({
        "desconto_pct": [0.10, 1.2],
        "valor_desconto": [10.0, 243.29],
        "valor_bruto": [100.0, 1787.57],
    })
    out = corrigir_desconto(df)
    assert out["desconto_pct"].iloc[0] == 0.10
    assert abs(out["desconto_pct"].iloc[1] - 0.1361) < 1e-4


def test_criar_colunas_marca_faturado_e_deriva_datas():
    df = pd.DataFrame({
        "data_venda": pd.to_datetime(["2024-01-01", "2024-02-10"]),
        "status_venda": ["Concluída", "Cancelada"],
        "lucro": [40.0, 10.0],
        "valor_total": [100.0, 0.0],
    })
    out = criar_colunas(df, ["Concluída"])
    assert out["faturado"].tolist() == [1, 0]
    assert out["ano_mes"].tolist() == ["2024-01", "2024-02"]
    assert out["dia_semana"].iloc[0] == "Segunda-feira"
    assert out["margem_lucro"].iloc[0] == 0.4
    assert pd.isna(out["margem_lucro"].iloc[1])