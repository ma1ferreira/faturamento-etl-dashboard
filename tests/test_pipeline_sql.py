import sqlite3

import pytest

from src.db.connection import get_connection
from src.db.repository import run_query, run_view
from src.etl.pipeline import pipeline
from src.paths import CSV_PADRAO


@pytest.fixture(scope="module")
def banco(tmp_path_factory):
    caminho = tmp_path_factory.mktemp("db") / "teste.db"
    resultado = pipeline(CSV_PADRAO, salvar=False)
    from src.etl.load import carregar_sqlite
    carregar_sqlite(resultado.df, caminho)
    return caminho, resultado


def test_etl_conta_linhas_e_rejeitados(banco):
    _, r = banco
    assert r.relatorio["linhas_lidas"] == 1500
    assert r.relatorio["linhas_validas"] + r.relatorio["linhas_rejeitadas"] == 1500
    assert r.relatorio["linhas_rejeitadas"] == 4


def test_textos_ficaram_padronizados(banco):
    _, r = banco
    assert set(r.df["forma_pagamento"]) == {"Cartão de Crédito", "PIX", "Cartão de Débito", "Dinheiro", "Boleto"}
    assert r.df["categoria"].nunique() == 7
    assert r.df["canal_venda"].nunique() == 5


def test_kpis_do_sql_batem_com_pandas(banco):
    caminho, r = banco
    fat = r.df[r.df["faturado"] == 1]
    kpis = run_view("vw_kpis_gerais", db_path=caminho).iloc[0]
    assert kpis["receita"] == pytest.approx(round(fat["valor_total"].sum(), 2))
    assert kpis["lucro"] == pytest.approx(round(fat["lucro"].sum(), 2))
    assert kpis["pedidos_faturados"] == len(fat)
    assert kpis["ticket_medio"] == pytest.approx(round(fat["valor_total"].sum() / len(fat), 2))


def test_somente_faturado_entra_na_receita(banco):
    caminho, r = banco
    total_todos = r.df["valor_total"].sum()
    receita = run_view("vw_kpis_gerais", db_path=caminho).iloc[0]["receita"]
    assert receita < total_todos


def test_receita_mensal_soma_a_receita_total(banco):
    caminho, _ = banco
    mensal = run_query("receita_mensal", db_path=caminho)
    receita = run_view("vw_kpis_gerais", db_path=caminho).iloc[0]["receita"]
    assert mensal["receita"].sum() == pytest.approx(receita, abs=0.1)
    assert mensal["receita_acumulada"].iloc[-1] == pytest.approx(receita, abs=0.1)
    assert mensal["crescimento_pct"].isna().iloc[0]


def test_filtros_opcionais_da_query(banco):
    caminho, _ = banco
    todos = run_query("receita_mensal", db_path=caminho)["receita"].sum()
    sul = run_query("receita_mensal", {"regiao": "Sul"}, db_path=caminho)["receita"].sum()
    assert 0 < sul < todos


def test_curva_abc_fecha_em_100_e_tem_as_tres_classes(banco):
    caminho, _ = banco
    abc = run_query("curva_abc", db_path=caminho)
    assert abc["participacao_pct"].sum() == pytest.approx(100, abs=0.2)
    assert abc["acumulado_pct"].iloc[-1] == pytest.approx(100, abs=0.1)
    assert set(abc["classe"]) == {"A", "B", "C"}
    assert abc["classe"].is_monotonic_increasing


def test_top_vendedores_respeita_limite_e_ordem(banco):
    caminho, _ = banco
    top = run_query("top_vendedores", {"limite": 3}, db_path=caminho)
    assert len(top) == 3
    assert top["receita"].is_monotonic_decreasing
    assert top["ranking"].tolist() == [1, 2, 3]


def test_carga_e_idempotente(banco, tmp_path):
    from src.etl.load import carregar_sqlite
    _, r = banco
    destino = tmp_path / "idem.db"
    primeira = carregar_sqlite(r.df, destino)
    segunda = carregar_sqlite(r.df, destino)
    assert primeira == segunda == len(r.df)


def test_banco_somente_leitura_bloqueia_escrita(banco):
    caminho, _ = banco
    conn = get_connection(caminho, somente_leitura=True)
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("DELETE FROM fact_vendas")
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("DROP TABLE fact_vendas")
    conn.close()


def test_constraint_do_banco_barra_quantidade_invalida(banco):
    caminho, _ = banco
    conn = get_connection(caminho)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE fact_vendas SET quantidade = 0 WHERE id_venda = 'VND-000001'")
    conn.close()


def test_view_com_nome_invalido_e_recusada():
    with pytest.raises(ValueError):
        run_view("fact_vendas; DROP TABLE fact_vendas")