-- carga: stg_vendas -> fact_vendas roda dentro de uma transação em load.py
-- recarga completa: apaga tudo e reinsere. O ETL sempre processa o CSV inteiro,
-- então nada do que existia antes tem direito de continuar no banco — inclusive
-- linhas que deixaram de ser válidas após uma mudança de regra (com o DELETE
-- condicional elas ficariam órfãs e inflariam os totais do dashboard).
-- rodar o ETL duas vezes não duplica vendas.

DELETE FROM fact_vendas;

INSERT INTO fact_vendas (
  id_venda, data_venda, ano_mes, produto, categoria, regiao, estado, cidade,
  vendedor, quantidade, preco_unitario, desconto_pct, valor_bruto, valor_desconto,
  valor_total, custo_total, lucro, canal_venda, forma_pagamento, status_venda,
  avaliacao, faturado
)
SELECT
  id_venda, data_venda, ano_mes, produto, categoria, regiao, estado, cidade,
  vendedor, quantidade, preco_unitario, desconto_pct, valor_bruto, valor_desconto,
  valor_total, custo_total, lucro, canal_venda, forma_pagamento, status_venda,
  avaliacao, faturado
FROM stg_vendas;

DROP TABLE IF EXISTS stg_vendas;
