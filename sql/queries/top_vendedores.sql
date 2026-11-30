-- top vendedores por receita faturada
-- parâmetro de limite (NULL = 10)
WITH vendas AS (
  SELECT
    vendedor,
    SUM(valor_total) AS receita,
    SUM(lucro)       AS lucro,
    COUNT(*)         AS pedidos
  FROM fact_vendas
  WHERE faturado = 1
    AND vendedor IS NOT NULL
  GROUP BY vendedor
)
SELECT
  ROW_NUMBER() OVER (ORDER BY receita DESC) AS ranking,
  vendedor,
  receita,
  lucro,
  pedidos
FROM vendas
ORDER BY receita DESC
LIMIT COALESCE(:limite, 10);
