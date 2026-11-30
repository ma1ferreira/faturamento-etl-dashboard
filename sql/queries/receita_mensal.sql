-- receita faturada por mês, com acumulado e crescimento mês a mês
-- parâmetro regiao (NULL = todas as regiões)
WITH mensal AS (
  SELECT f.ano_mes,
         SUM(f.valor_total) AS receita,
         SUM(f.lucro)       AS lucro,
         COUNT(*)           AS pedidos
  FROM fact_vendas f
  WHERE f.faturado = 1
    AND (:regiao IS NULL OR f.regiao = :regiao)
  GROUP BY f.ano_mes
)
SELECT
  ano_mes,
  receita,
  lucro,
  pedidos,
  SUM(receita) OVER (ORDER BY ano_mes) AS receita_acumulada,
  ROUND(100.0 * (receita - LAG(receita) OVER (ORDER BY ano_mes))
        / LAG(receita) OVER (ORDER BY ano_mes), 2) AS crescimento_pct
FROM mensal
ORDER BY ano_mes;
