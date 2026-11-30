-- DROP + CREATE (e não IF NOT EXISTS) para a definição nunca ficar desatualizada
-- caso o banco já exista de uma versão anterior do projeto.

DROP VIEW IF EXISTS vw_kpis_gerais;
CREATE VIEW vw_kpis_gerais AS
SELECT
  ROUND(SUM(valor_total), 2)          AS receita,
  ROUND(SUM(lucro), 2)                AS lucro,
  COUNT(*)                            AS pedidos_faturados,
  ROUND(SUM(valor_total) / COUNT(*), 2) AS ticket_medio
FROM fact_vendas
WHERE faturado = 1;

DROP VIEW IF EXISTS vw_receita_mensal;
CREATE VIEW vw_receita_mensal AS
SELECT
  ano_mes,
  ROUND(SUM(valor_total), 2) AS receita,
  ROUND(SUM(lucro), 2)       AS lucro,
  COUNT(*)                   AS pedidos
FROM fact_vendas
WHERE faturado = 1
GROUP BY ano_mes;

DROP VIEW IF EXISTS vw_vendas_por_status;
CREATE VIEW vw_vendas_por_status AS
SELECT
  status_venda,
  COUNT(*)                   AS pedidos,
  ROUND(SUM(valor_total), 2) AS valor_total
FROM fact_vendas
GROUP BY status_venda
ORDER BY pedidos DESC;
